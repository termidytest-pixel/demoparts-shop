"""Asks the fit module, for the cart, the checkout and the build page.

Nothing else in the shop calls check_build(): here a broken check becomes a
problem that stops the order, so it never looks like "nothing wrong" (R-17).
"""
import logging
from functools import wraps

from demoparts.compat import Part, Problem, check_build

logger = logging.getLogger(__name__)

# The product attributes that the fit module compares.
FIT_ATTRIBUTES = (
    'socket', 'memory_type', 'length_mm', 'max_gpu_length_mm', 'power_w')

# The whole answer when the check itself is broken (R-17).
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
    """Log any error of this check, and answer [CHECK_IS_BROKEN] instead."""
    @wraps(check)
    def wrapper(*args):
        try:
            return check(*args)
        except Exception:
            logger.exception('The fit check is broken, so nobody can check out.')
            return [CHECK_IS_BROKEN]
    return wrapper


def ask(parts):
    """Return the fit module's answer; one that we cannot read is an error."""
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
    return Part(
        kind=product.get_product_class().slug,
        name=product.get_title(),
        quantity=quantity,
        sku=product.upc or '',
        # Oscar raises an error for a value that a product does not have; the
        # module expects None.
        data={code: getattr(product.attr, code, None) for code in FIT_ATTRIBUTES},
    )
