"""Asks the fit module, for the cart, the checkout and the build page.

Nothing else in the shop calls check_build(): here a broken check becomes a
problem that stops the order, so it never looks like "nothing wrong" (R-17).
"""
import logging
import traceback
from contextlib import contextmanager
from dataclasses import replace
from functools import wraps
from pathlib import Path

from demoparts.alerts import check_broke
from demoparts.compat import Part, Problem, check_build

logger = logging.getLogger(__name__)

# The product attributes that the fit module compares.
FIT_ATTRIBUTES = (
    'socket', 'memory_type', 'length_mm', 'max_gpu_length_mm', 'power_w',
    'form_factor', 'fits_boards')

# The whole answer when the check itself is broken (R-17). never_breaks() adds the
# cause to the reason, so find it with is_broken(), not by comparing.
CHECK_IS_BROKEN = Problem(
    rule='R-17',
    text=(
        'We cannot check right now if your parts fit together, so you cannot '
        'check out. Please try again later.'),
    parts=(),
    stops_order=True,
    reason='the check is broken',
)


def never_breaks(check):
    """Log any error of this check, tell the developers, and answer R-17 instead."""
    @wraps(check)
    def wrapper(*args):
        try:
            return check(*args)
        except Exception as error:
            logger.exception('The fit check is broken, so nobody can check out.')
            check_broke(error)
            return [replace(
                CHECK_IS_BROKEN,
                reason=f'{CHECK_IS_BROKEN.reason}: {get_cause(error)}')]
    return wrapper


def is_broken(problems):
    return any(problem.rule == CHECK_IS_BROKEN.rule for problem in problems)


def get_cause(error):
    """Return the error and its place in the code, in short, for the shop log."""
    place = traceback.extract_tb(error.__traceback__)[-1]
    # Only the name of the file: a full path can have the name of a person in it.
    return (
        f'{type(error).__name__}: {str(error)[:300]} '
        f'({Path(place.filename).name}:{place.lineno}, {place.name})')


@contextmanager
def parts_in_error(*skus):
    """Add the part numbers to an error, for the alert to the developers."""
    try:
        yield
    except Exception as error:
        error.add_note(f'Parts: {", ".join(skus)}')
        raise


def ask(parts):
    """Return the fit module's answer; one that we cannot read is an error."""
    with parts_in_error(*(part.sku for part in parts)):
        problems = check_build(parts)
        if not isinstance(problems, list) or not all(
                isinstance(problem, Problem) for problem in problems):
            raise TypeError(f'Not a list of problems: {problems!r}')
    return problems


@never_breaks
def check_basket(basket):
    """Return the fit module's list of problems for everything in the cart."""
    # select_related() makes a new query, so lines deleted during this request
    # are not counted. all_lines() alone can return its cached lines.
    lines = basket.all_lines().select_related('product__product_class')
    return ask([to_part(line.product, line.quantity) for line in lines])


@never_breaks
def check_products(products):
    """Return the fit module's list of problems for one of each product."""
    return ask([to_part(product) for product in products])


@never_breaks
def check_choice(product, others):
    """Return the problems of this product next to the others.

    Problems between the others only are left out.
    """
    part = to_part(product)
    problems = ask([part, *(to_part(other) for other in others)])
    return [problem for problem in problems if part in problem.parts]


def to_part(product, quantity=1):
    with parts_in_error(product.upc or f'product-{product.pk}'):
        return Part(
            kind=product.get_product_class().slug,
            name=product.get_title(),
            quantity=quantity,
            sku=product.upc or '',
            # Oscar raises an error for a value that a product does not have; the
            # module expects None.
            data={
                code: getattr(product.attr, code, None) for code in FIT_ATTRIBUTES},
        )
