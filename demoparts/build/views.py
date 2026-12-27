"""The build page (R-06, R-08): one PC, put together from six kinds of parts.

The build lives only in the address: one parameter for each place, with the
part number as its value. Every choice is a link to a new address.
"""
from dataclasses import dataclass
from decimal import Decimal
from urllib.parse import urlencode

from django.urls import reverse
from django.views.generic import TemplateView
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


class BuildView(TemplateView):
    template_name = 'oscar/build/build_page.html'

    def get_context_data(self, **kwargs):
        parts = self.get_parts()
        # A part number that is unknown, or in the wrong place, is ignored.
        chosen = {
            kind: parts[kind][self.request.GET[kind]]
            for kind in PLACES if self.request.GET.get(kind) in parts[kind]}
        open_kind = self.request.GET.get(OPEN_PARAMETER)
        if open_kind not in PLACES:
            open_kind = PROCESSOR

        def address(kind, build):
            return self.address(kind, {k: part.sku for k, part in build.items()})

        places = {
            kind: {
                'name': name,
                'part': chosen.get(kind),
                'is_open': kind == open_kind,
                'open_url': address(kind, chosen),
                'remove_url': address(
                    open_kind, {k: p for k, p in chosen.items() if k != kind}),
            }
            for kind, name in PLACES.items()}

        return super().get_context_data(
            places=places.values(),
            # The names that the drawing uses; a template cannot read 'power-supply'.
            drawing={kind.replace('-', '_'): place for kind, place in places.items()},
            open_place=places[open_kind],
            choices=[
                {
                    'part': part,
                    'is_chosen': part is chosen.get(open_kind),
                    'url': address(open_kind, {**chosen, open_kind: part}),
                }
                for part in parts[open_kind].values()],
            missing=[name for kind, name in PLACES.items() if kind not in chosen],
            total=sum((part.price for part in chosen.values()), Decimal('0.00')),
            **kwargs)

    def get_parts(self):
        """Return {kind: {part number: part}} for everything that can be chosen."""
        parts = {kind: {} for kind in PLACES}
        products = (
            Product.objects.browsable()
            .filter(product_class__slug__in=PLACES, upc__isnull=False)
            .select_related('product_class')
            .prefetch_related('stockrecords')
            .order_by('upc'))
        for product in products:
            price = self.request.strategy.fetch_for_product(product).price
            if price.exists:  # without a price there is no total
                parts[product.product_class.slug][product.upc] = BuildPart(
                    product, price.incl_tax if price.is_tax_known else price.excl_tax)
        return parts

    @staticmethod
    def address(open_kind, skus):
        query = {kind: skus[kind] for kind in PLACES if kind in skus}
        return f"{reverse('build')}?{urlencode({**query, OPEN_PARAMETER: open_kind})}"
