"""Checks the build that the model suggests, before the customer sees it (R-20, R-21).

It also finds the lower price of the builds that the customer saw (R-33). Like
questions.py, this code never gets the page request.
"""
from dataclasses import dataclass, replace
from decimal import Decimal
from heapq import heappop, heappush
from itertools import count

from oscar.core.loading import get_class

from demoparts.apps.basket.fit import CHECK_IS_BROKEN, check_products
from demoparts.build.parts import PLACES, build_address, get_parts
from demoparts.compat import PROCESSOR
from demoparts.discount.full_set import get_full_set_price

Selector = get_class('partner.strategy', 'Selector')

NO_BUILD_TEXT = 'We could not find a build that fits. Please change your wish.'
LIMIT_TOO_LOW_TEXT = (
    'The cheapest full PC in our shop costs {} today. '
    'Do you want to raise your limit?')


@dataclass(frozen=True)
class ShownPart:
    sku: str
    kind: str  # the slug of the kind
    kind_name: str
    name: str
    price: Decimal
    url: str  # its page in the shop (R-24)


@dataclass(frozen=True)
class Build:
    """A build that passed, with the prices of that moment."""
    parts: tuple
    reason: str  # the model's one sentence

    @property
    def total(self):
        return sum((part.price for part in self.parts), Decimal('0.00'))

    @property
    def address(self):
        """The build page with these parts, for "Change this build" (R-23)."""
        return build_address(PROCESSOR, {part.kind: part.sku for part in self.parts})

    @property
    def as_words(self):
        """What the model reads about this build in the next messages."""
        parts = '; '.join(
            f'{part.kind_name}: {part.name} ({part.sku}), {to_dollars(part.price)}'
            for part in self.parts)
        return (
            f'{self.reason}\n[The shop showed this build: {parts}. '
            f'Total: {to_dollars(self.total)}.]')


@dataclass(frozen=True)
class Result:
    """One of the first three is set."""
    build: Build | None = None
    text: str = ''  # for the customer, in place of a build
    reasons: tuple = ()  # for the model: why it must try again
    # The part numbers, if the price is the only reason: its total is correct (R-22).
    over_limit: tuple = ()


def to_dollars(amount):
    return f'${amount:,.2f}'


def check_suggestion(values):
    """Check what the model wrote: {kind: part number}, 'limit' and 'reason'."""
    parts = get_parts(Selector().strategy())
    cheapest = find_cheapest(parts)
    if cheapest is CHECK_IS_BROKEN:
        return Result(text=CHECK_IS_BROKEN.text)
    if cheapest is None:
        return Result(text=NO_BUILD_TEXT)
    lowest = get_total(cheapest)

    try:
        limit = read_limit(values.get('limit'))
    except ValueError:
        return Result(reasons=('The limit must be an amount over 0, or null.',))
    if limit is not None and limit < lowest:
        return Result(text=LIMIT_TOO_LOW_TEXT.format(to_dollars(lowest)))

    chosen, reasons = [], []
    for kind, name in PLACES.items():
        sku = values.get(kind)
        part = parts[kind].get(sku) if isinstance(sku, str) else None
        if part is None:
            reasons.append(f'We do not sell a {name} with the part number {sku}.')
        else:
            chosen.append(part)
            if part.is_sold_out:
                reasons.append(f'{part.name} is sold out.')
    problems = check_products([part.product for part in chosen])
    if CHECK_IS_BROKEN in problems:
        return Result(text=CHECK_IS_BROKEN.text)
    reasons += [problem.text for problem in problems]
    total = get_total(chosen)
    is_over_limit = limit is not None and total > limit
    if is_over_limit:
        skus = ', '.join(part.sku for part in cheapest)
        reasons.append(
            f'The total is {to_dollars(total)}, {to_dollars(total - limit)} over the '
            f'limit of {to_dollars(limit)}. The cheapest build costs {to_dollars(lowest)}: '
            f'{skus}.')
    reason = values.get('reason')
    if not isinstance(reason, str) or not reason.strip():
        reasons.append('The reason is missing.')
    if reasons:
        is_only_price = is_over_limit and len(reasons) == 1
        return Result(
            reasons=tuple(reasons),
            over_limit=tuple(part.sku for part in chosen) if is_only_price else ())
    return Result(build=Build(
        parts=tuple(
            ShownPart(
                part.sku, kind, PLACES[kind], part.name, part.price,
                part.product.get_absolute_url())
            for kind, part in zip(PLACES, chosen)),
        reason=reason.strip()))


def get_lower_prices(builds):
    """Return the price with the discount for each shown build, or None (R-33).

    It belongs to the total that the customer sees, so it is counted from the
    prices of the build. Whether there is a discount is asked now: staff can
    switch the offer off, and we can stop selling a part.
    """
    if not builds:
        return []
    parts = get_parts(Selector().strategy())
    return [
        get_full_set_price({
            shown.kind: replace(parts[shown.kind][shown.sku], price=shown.price)
            for shown in build.parts if shown.sku in parts[shown.kind]})
        for build in builds]


def read_limit(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(value)
    limit = Decimal(str(value))  # through str: 852.96 as a float is not exact
    if not limit.is_finite() or limit <= 0:
        raise ValueError(value)
    return limit


def get_total(parts):
    return sum((part.price for part in parts), Decimal('0.00'))


def find_cheapest(parts):
    """Return the parts of the cheapest build that passes the check.

    None if no build passes, CHECK_IS_BROKEN if we cannot know.
    """
    choices = [
        [part for part in parts[kind].values() if not part.is_sold_out]
        for kind in PLACES]
    if not all(choices):
        return None
    # The lowest possible price of the places from this one on.
    rest = [Decimal('0.00')]
    for places in reversed(choices):
        rest.insert(0, rest[0] + min(part.price for part in places))
    # Always continue with the start of a build that can become the cheapest, so
    # the first full one is it. More parts never solve a problem between the parts
    # that are there, so a start with a problem is dropped.
    number = count()  # keeps the heap from comparing parts
    starts = [(rest[0], next(number), ())]
    while starts:
        _, _, chosen = heappop(starts)
        problems = check_products([part.product for part in chosen])
        if CHECK_IS_BROKEN in problems:
            return CHECK_IS_BROKEN
        if problems:
            continue
        if len(chosen) == len(choices):
            return chosen
        price = get_total(chosen)
        for part in choices[len(chosen)]:
            heappush(starts, (
                price + part.price + rest[len(chosen) + 1], next(number),
                (*chosen, part)))
    return None
