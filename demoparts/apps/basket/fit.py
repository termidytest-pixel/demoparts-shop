"""Asks the fit module, for the cart, the checkout and the build page."""
from demoparts.compat import Part, check_build

# The product attributes that the fit module compares.
FIT_ATTRIBUTES = (
    'socket', 'memory_type', 'length_mm', 'max_gpu_length_mm', 'power_w')


def check_basket(basket):
    """Return the fit module's list of problems for everything in the cart."""
    # select_related() makes a new query, so lines deleted during this request
    # are not counted. all_lines() alone can return its cached lines.
    lines = basket.all_lines().select_related('product__product_class')
    return check_build([to_part(line.product, line.quantity) for line in lines])


def check_products(products):
    """Return the fit module's list of problems for one of each product."""
    return check_build([to_part(product) for product in products])


def check_choice(product, others):
    """Return the problems of this product next to the others.

    Problems between the others only are left out.
    """
    part = to_part(product)
    problems = check_build([part, *(to_part(other) for other in others)])
    return [problem for problem in problems if part in problem.parts]


def to_part(product, quantity=1):
    return Part(
        kind=product.get_product_class().slug,
        name=product.get_title(),
        quantity=quantity,
        # Oscar raises an error for a value that a product does not have; the
        # module expects None.
        data={code: getattr(product.attr, code, None) for code in FIT_ATTRIBUTES},
    )
