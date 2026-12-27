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
def log_fit_answer(where, basket, problems):
    """Write what the fit check told this customer, one line for each problem."""
    # A new query, as in check_basket(): a part removed just now is not counted.
    skus = get_skus(basket.all_lines().select_related('product'))
    if not skus:
        return
    order = get_class('order.utils', 'OrderNumberGenerator')().order_number(basket)
    if not problems:
        write_line(
            order=order, where=where, rule=None, result='ok',
            parts=','.join(skus), reason='no problem found')
    for problem in problems:
        write_line(
            order=order, where=where, rule=problem.rule,
            result='blocked' if problem.stops_order else 'not_checked',
            # A broken check (R-17) is about no single part, so name them all.
            parts=','.join([part.sku for part in problem.parts] or skus),
            reason=problem.reason)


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


def write_line(**fields):
    shop_log.info('%s', ' '.join(
        f'{name}={to_text(name, value)}' for name, value in fields.items()))


def to_text(name, value):
    """Return the value as one word, or in quotes on one line."""
    if value is None:
        return '-'
    text = str(value)
    if name != 'reason' and re.fullmatch(r'[\w.,:/+-]+', text):
        return text
    return json.dumps(text, ensure_ascii=False)  # also escapes line breaks
