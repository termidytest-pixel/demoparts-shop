"""The places of a build and the parts that can be chosen for them.

The build page and the view that puts a build in the cart both use this.
"""
from dataclasses import dataclass
from decimal import Decimal
from urllib.parse import urlencode

from django.urls import reverse
from oscar.core.loading import get_model

from demoparts.compat import (
    CASE, GRAPHICS_CARD, MEMORY, MOTHERBOARD, POWER_SUPPLY, PROCESSOR)

Product = get_model('catalogue', 'Product')

# The places in the order of R-06, with the customer's words for them. Staff can
# change the name of a kind, so the words do not come from the product class.
PLACES = {
    PROCESSOR: 'processor',
    MOTHERBOARD: 'motherboard',
    MEMORY: 'memory',
    GRAPHICS_CARD: 'graphics card',
    CASE: 'case',
    POWER_SUPPLY: 'power supply',
}

# The values shown under the name of a part in the lists.
FACTS = {
    PROCESSOR: (('socket', '{}'), ('power_w', '{} W')),
    MOTHERBOARD: (('socket', '{}'), ('memory_type', '{}')),
    MEMORY: (('memory_type', '{}'),),
    GRAPHICS_CARD: (('length_mm', '{} mm'), ('power_w', '{} W')),
    CASE: (('max_gpu_length_mm', 'Graphics card up to {} mm'),),
    POWER_SUPPLY: (('power_w', '{} W'),),
}

OPEN_PARAMETER = 'place'  # the place whose list is open


@dataclass
class BuildPart:
    product: Product
    price: Decimal
    is_sold_out: bool
    is_last: bool  # exactly one piece can still be bought (R-32)

    @property
    def sku(self):
        return self.product.upc

    @property
    def name(self):
        return self.product.get_title()

    @property
    def data(self):
        """The known technical values, by attribute code."""
        # Oscar raises an error for a value that a product does not have.
        values = {
            code: getattr(self.product.attr, code, None)
            for code, _ in FACTS[self.product.product_class.slug]}
        return {code: value for code, value in values.items() if value is not None}

    @property
    def facts(self):
        data = self.data
        return ', '.join(
            text.format(data[code])
            for code, text in FACTS[self.product.product_class.slug] if code in data)


def get_parts(strategy):
    """Return {kind: {part number: part}} for everything in the lists."""
    parts = {kind: {} for kind in PLACES}
    products = (
        Product.objects.browsable()
        .filter(product_class__slug__in=PLACES, upc__isnull=False)
        .select_related('product_class')
        .prefetch_related('stockrecords')
        .order_by('upc'))
    for product in products:
        info = strategy.fetch_for_product(product)
        price = info.price
        if price.exists:  # without a price there is no total
            parts[product.product_class.slug][product.upc] = BuildPart(
                product=product,
                price=price.incl_tax if price.is_tax_known else price.excl_tax,
                is_sold_out=not info.availability.is_available_to_buy,
                # The number leaves out the pieces in placed orders. Without
                # stock tracking there is no number.
                is_last=getattr(info.availability, 'num_available', None) == 1)
    return parts


def get_total(prices):
    """Return the sum of the prices, without the discount for a full set (R-31)."""
    return sum(prices, Decimal('0.00'))


def get_open_kind(parameters):
    kind = parameters.get(OPEN_PARAMETER)
    return kind if kind in PLACES else PROCESSOR


def build_address(open_kind, skus):
    """Return the address of the page with this build: {kind: part number}."""
    query = {kind: skus[kind] for kind in PLACES if kind in skus}
    return f"{reverse('build')}?{urlencode({**query, OPEN_PARAMETER: open_kind})}"
