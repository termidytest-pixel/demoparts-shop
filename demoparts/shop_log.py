"""Writes logs/shop.log, from which support answers complaints.

One event is one line. Never write names, emails or addresses here. A line that
cannot be written never stops the customer: the error goes to the usual log.
"""
import json
import logging
import re
import time
from functools import wraps
from pathlib import Path

from django.conf import settings
from oscar.core.loading import get_class

shop_log = logging.getLogger('demoparts.shop_log')
logger = logging.getLogger('demoparts.shop_log_errors')  # not a child of shop_log

# Where the session keeps the last answer that log_fit_answer() wrote.
LAST_ANSWER = 'shop_log_last_answer'


class UtcFormatter(logging.Formatter):
    converter = time.gmtime


def never_stops_the_shop(write):
    @wraps(write)
    def wrapper(*args, **kwargs):
        try:
            write(*args, **kwargs)
        except Exception:
            logger.exception('A line of the shop log could not be written.')
    return wrapper


@never_stops_the_shop
def log_fit_answer(where, basket, problems, session=None):
    """Write what the fit check told this customer, one line for each problem.

    With a session, an answer is written again only after it or the cart changed:
    the checkout asks many times for one order.
    """
    # A new query, as in check_basket(): a part removed just now is not counted.
    skus = get_skus(basket.all_lines().select_related('product'))
    if not skus:
        return
    order = get_class('order.utils', 'OrderNumberGenerator')().order_number(basket)
    cart = ','.join(skus)
    if session is not None:
        answer = [order, cart, *([p.rule, p.reason] for p in problems)]
        if session.get(LAST_ANSWER) == answer:
            return
    if not problems:
        write_line(
            order=order, where=where, rule=None, result='ok',
            parts=cart, reason='no problem found')
    for problem in problems:
        write_line(
            logging.ERROR if problem.rule == 'R-17' else logging.INFO,
            order=order, where=where, rule=problem.rule,
            result='blocked' if problem.stops_order else 'not_checked',
            # A broken check (R-17) is about no single part.
            parts=','.join(part.sku for part in problem.parts) or None,
            cart=cart, reason=problem.reason)
    if session is not None:
        session[LAST_ANSWER] = answer


@never_stops_the_shop
def log_order(order):
    write_line(
        order=order.number, where='checkout', rule=None, result='ordered',
        parts=','.join(get_skus(order.lines.select_related('product'))),
        reason=f'total {order.total_incl_tax} {order.currency}')


@never_stops_the_shop
def log_import(path, changes):
    """Write what an import changed: (SKU, value, old, new) for each value."""
    # A full path can have the name of a person in it.
    path = Path(path).resolve()
    inside = path.is_relative_to(settings.BASE_DIR)
    file = path.relative_to(settings.BASE_DIR) if inside else path.name
    for sku, name, old, new in changes:
        if name is None:
            write_line(part=sku, result='created', file=file)
        else:
            write_line(part=sku, value=name, old=old, new=new, file=file)


def get_skus(lines):
    return [
        line.product.upc or f'product-{line.product.pk}' for line in lines
        for _ in range(line.quantity)]


def write_line(level=logging.INFO, **fields):
    shop_log.log(level, '%s', ' '.join(
        f'{name}={to_text(name, value)}' for name, value in fields.items()))


def to_text(name, value):
    """Return the value as one word, or in quotes on one line."""
    if value is None:
        return '-'
    text = str(value)
    if name != 'reason' and re.fullmatch(r'[\w.,:/+-]+', text):
        return text
    return json.dumps(text, ensure_ascii=False)  # also escapes line breaks
