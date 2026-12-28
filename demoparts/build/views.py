"""The build page (R-06 to R-09, R-15 to R-17, R-31, R-40): one PC, put together from six kinds of parts.

The build lives only in the address: one parameter for each place, with the
part number as its value. Every choice is a link to a new address.
"""
from django.views.generic import TemplateView

from demoparts.apps.basket.fit import check_choice, check_products, is_broken
from demoparts.build.parts import (
    PLACES, build_address, get_open_kind, get_parts, get_total)
from demoparts.compat import (
    CASE, GRAPHICS_CARD, MEMORY, MOTHERBOARD, POWER_SUPPLY, PROCESSOR)
from demoparts.discount.full_set import get_full_set_price

# Where a text stands in the drawing (R-15). The template places the spots.
SPOT_OF_RULE = {
    'R-01': 'at_processor',
    'R-02': 'at_memory',
    'R-03': 'at_graphics_card',
    'R-04': 'at_power_supply',
    'R-27': 'at_motherboard',
}
# An R-05 text stands at the part with the missing value.
SPOT_OF_KIND = {
    PROCESSOR: 'at_processor',
    MOTHERBOARD: 'at_processor',
    MEMORY: 'at_memory',
    GRAPHICS_CARD: 'at_graphics_card',
    CASE: 'at_graphics_card',
    POWER_SUPPLY: 'at_power_supply',
}


def get_notes(problems):
    """Return {spot: [problem, ...]} for the texts that stand in the drawing.

    The text of a broken check (R-17) is about no part, so it has no spot.
    """
    notes = {spot: [] for spot in SPOT_OF_RULE.values()}
    for problem in problems:
        if problem.rule == 'R-05':
            notes[SPOT_OF_KIND[problem.parts[0].kind]].append(problem)
        elif problem.rule in SPOT_OF_RULE:
            notes[SPOT_OF_RULE[problem.rule]].append(problem)
    return notes


class BuildView(TemplateView):
    template_name = 'oscar/build/build_page.html'

    def get_context_data(self, **kwargs):
        parts = get_parts(self.request.strategy)
        # A part number that is unknown, or in the wrong place, is not chosen.
        chosen = {
            kind: parts[kind][self.request.GET[kind]]
            for kind in PLACES if self.request.GET.get(kind) in parts[kind]}
        # A part in the wrong place is one that we sell, so it is not named as unknown.
        sold = {sku for parts_of_kind in parts.values() for sku in parts_of_kind}
        unknown = [
            self.request.GET[kind] for kind in PLACES
            if self.request.GET.get(kind) and self.request.GET[kind] not in sold]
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
        fit_problems = check_products(part.product for part in chosen.values())
        reasons = {}
        for sku, part in parts[open_kind].items():
            if not is_broken(fit_problems):
                reasons[sku] = check_choice(part.product, others)
                if is_broken(reasons[sku]):
                    fit_problems = reasons[sku]
        if is_broken(fit_problems):
            reasons = {}  # its text shows once, in place of all the others (R-17)

        # None means no line: nothing to compare with, or a broken check (R-40).
        fit_count = None
        if others and not is_broken(fit_problems):
            fit_count = sum(not problems for problems in reasons.values())

        # Missing data (R-05) does not mark a part as wrong.
        wrong_kinds = {
            part.kind for problem in fit_problems if problem.stops_order
            for part in problem.parts}
        for kind, place in places.items():
            place['is_wrong'] = kind in wrong_kinds

        return super().get_context_data(
            places=places.values(),
            has_parts=bool(chosen),
            unknown=unknown,
            fit_problems=fit_problems,
            broken_rules={problem.rule for problem in fit_problems},
            notes=get_notes(fit_problems),
            # The names that the drawing uses; a template cannot read 'power-supply'.
            drawing={kind.replace('-', '_'): place for kind, place in places.items()},
            open_place=places[open_kind],
            fit_count=fit_count,
            choices=[
                {
                    'part': part,
                    'is_chosen': part is chosen.get(open_kind),
                    'url': address(open_kind, {**chosen, open_kind: part}),
                    'problems': reasons.get(sku, []),
                }
                for sku, part in parts[open_kind].items()],
            missing=[name for kind, name in PLACES.items() if kind not in chosen],
            total=get_total(part.price for part in chosen.values()),
            # The fit answer is already here, so the discount does not ask again (R-31).
            full_set_price=get_full_set_price(chosen, fit_problems),
            **kwargs)
