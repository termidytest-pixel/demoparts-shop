"""Asks the fit module about the parts in a cart, for the cart and the checkout."""
from demoparts.compat import Part, check_build

# The product attributes that the fit module compares.
FIT_ATTRIBUTES = (
    'socket', 'memory_type', 'length_mm', 'max_gpu_length_mm', 'power_w')


def check_basket(basket):
    """Return the fit module's list of problems for everything in the cart."""
    # select_related() makes a new query, so lines deleted during this request
    # are not counted. all_lines() alone can return its cached lines.
    lines = basket.all_lines().select_related('product__product_class')
    return check_build([line_to_part(line) for line in lines])


def line_to_part(line):
    product = line.product
    return Part(
        kind=product.get_product_class().slug,
        name=product.get_title(),
        quantity=line.quantity,
        # Oscar raises an error for a value that a product does not have; the
        # module expects None.
        data={code: getattr(product.attr, code, None) for code in FIT_ATTRIBUTES},
    )
