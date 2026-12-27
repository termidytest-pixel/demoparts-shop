"""The build page (R-06 to R-09, R-16): one PC, put together from six kinds of parts.

The build lives only in the address: one parameter for each place, with the
part number as its value. Every choice is a link to a new address.
"""
from decimal import Decimal

from django.views.generic import TemplateView

from demoparts.apps.basket.fit import check_choice, check_products
from demoparts.build.parts import PLACES, build_address, get_open_kind, get_parts


class BuildView(TemplateView):
    template_name = 'oscar/build/build_page.html'

    def get_context_data(self, **kwargs):
        parts = get_parts(self.request.strategy)
        # A part number that is unknown, or in the wrong place, is ignored.
        chosen = {
            kind: parts[kind][self.request.GET[kind]]
            for kind in PLACES if self.request.GET.get(kind) in parts[kind]}
        open_kind = get_open_kind(self.request.GET)

        def address(kind, build):
            return build_address(kind, {k: part.sku for k, part in build.items()})

        places = {
            kind: {
                'kind': kind,
                'name': name,
                'part': chosen.get(kind),
                'is_open': kind == open_kind,
                'open_url': address(kind, chosen),
                'remove_url': address(
                    open_kind, {k: p for k, p in chosen.items() if k != kind}),
            }
            for kind, name in PLACES.items()}

        # A part in the list is compared with the parts in the other places (R-07).
        others = [part.product for kind, part in chosen.items() if kind != open_kind]

        return super().get_context_data(
            places=places.values(),
            has_parts=bool(chosen),
            fit_problems=check_products(part.product for part in chosen.values()),
            # The names that the drawing uses; a template cannot read 'power-supply'.
            drawing={kind.replace('-', '_'): place for kind, place in places.items()},
            open_place=places[open_kind],
            choices=[
                {
                    'part': part,
                    'is_chosen': part is chosen.get(open_kind),
                    'url': address(open_kind, {**chosen, open_kind: part}),
                    'problems': check_choice(part.product, others),
                }
                for part in parts[open_kind].values()],
            missing=[name for kind, name in PLACES.items() if kind not in chosen],
            total=sum((part.price for part in chosen.values()), Decimal('0.00')),
            **kwargs)
