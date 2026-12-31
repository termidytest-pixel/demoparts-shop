"""The fit module: do these parts fit each other?

The shop asks check_build(parts) and decides what to do with the answer. This
module knows nothing about carts, pages or orders, and imports nothing from the
shop. See docs/decisions/0001-where-the-fit-check-runs.md.
"""
from dataclasses import dataclass, field

# The kinds are the slugs of the Oscar product classes: staff can change the
# name of a class, but its slug stays.
PROCESSOR = 'processor'
MOTHERBOARD = 'motherboard'
MEMORY = 'memory'
GRAPHICS_CARD = 'graphics-card'
CASE = 'case'
POWER_SUPPLY = 'power-supply'

# The customer's words for more than one part of a kind (R-12).
PLURALS = {
    PROCESSOR: 'processors',
    MOTHERBOARD: 'motherboards',
    MEMORY: 'memory kits',
    GRAPHICS_CARD: 'graphics cards',
    CASE: 'cases',
    POWER_SUPPLY: 'power supplies',
}

# What each check compares: (kind, value, the customer's words for the value).
COMPARED_VALUES = (
    # R-01
    ((PROCESSOR, 'socket', 'socket'),
     (MOTHERBOARD, 'socket', 'socket')),
    # R-02
    ((MEMORY, 'memory_type', 'memory type'),
     (MOTHERBOARD, 'memory_type', 'memory type')),
    # R-03
    ((GRAPHICS_CARD, 'length_mm', 'length'),
     (CASE, 'max_gpu_length_mm', 'maximum graphics card length')),
    # R-04
    ((PROCESSOR, 'power_w', 'power draw'),
     (GRAPHICS_CARD, 'power_w', 'power draw'),
     (POWER_SUPPLY, 'power_w', 'power output')),
    # R-27
    ((MOTHERBOARD, 'form_factor', 'size'),
     (CASE, 'fits_boards', 'motherboard sizes')),
)


@dataclass(frozen=True)
class Part:
    kind: str
    name: str
    quantity: int = 1
    # What we know about the part, such as {'socket': 'AM5'}. A value that is
    # missing or None means "we do not know".
    data: dict = field(default_factory=dict)
    sku: str = ''  # not used here: the shop finds its part again by it


@dataclass(frozen=True)
class Problem:
    rule: str
    text: str  # exactly what the customer reads
    parts: tuple
    stops_order: bool
    reason: str = ''  # what was compared, in short, for the log of the shop


def check_build(parts):
    """Return a list of Problems. An empty list means: nothing wrong found."""
    parts = list(parts)
    return [
        # First, because removing the extra part often solves the rest too.
        *check_one_of_each_kind(parts),
        *check_processor_fits_motherboard(parts),
        *check_memory_fits_motherboard(parts),
        *check_graphics_card_fits_case(parts),
        *check_power_supply_is_strong_enough(parts),
        *check_motherboard_fits_case(parts),
        *check_missing_data(parts),
    ]


def check_one_of_each_kind(parts):
    """R-12: one cart is one PC. Two of the same part count as two."""
    problems = []
    for kind, plural in PLURALS.items():
        same_kind = of_kind(parts, kind)
        count = sum(part.quantity for part in same_kind)
        if count <= 1:
            continue
        problems.append(Problem(
            rule='R-12',
            text=(
                f'One cart is one PC, and you have {count} {plural}. '
                'Please keep one and order the rest separately.'),
            parts=tuple(same_kind),
            stops_order=True,
            reason=f'{count} {plural} > 1',
        ))
    return problems


def check_processor_fits_motherboard(parts):
    """R-01: both have the same socket."""
    problems = []
    for processor in of_kind(parts, PROCESSOR):
        for motherboard in of_kind(parts, MOTHERBOARD):
            needs = processor.data.get('socket')
            has = motherboard.data.get('socket')
            if not needs or not has or needs == has:
                continue
            problems.append(Problem(
                rule='R-01',
                text=(
                    'The processor does not fit the motherboard: '
                    f'{processor.name} needs socket {needs}, '
                    f'{motherboard.name} has socket {has}.'),
                parts=(processor, motherboard),
                stops_order=True,
                reason=f'processor {needs} != motherboard {has}',
            ))
    return problems


def check_memory_fits_motherboard(parts):
    """R-02: both have the same memory type."""
    problems = []
    for memory in of_kind(parts, MEMORY):
        for motherboard in of_kind(parts, MOTHERBOARD):
            is_type = memory.data.get('memory_type')
            takes = motherboard.data.get('memory_type')
            if not is_type or not takes or is_type == takes:
                continue
            problems.append(Problem(
                rule='R-02',
                text=(
                    'The memory does not fit the motherboard: '
                    f'{memory.name} is {is_type}, '
                    f'{motherboard.name} takes {takes}.'),
                parts=(memory, motherboard),
                stops_order=True,
                reason=f'memory {is_type} != motherboard {takes}',
            ))
    return problems


def check_graphics_card_fits_case(parts):
    """R-03: the card is not longer than the case allows; the same length fits."""
    problems = []
    for card in of_kind(parts, GRAPHICS_CARD):
        for case in of_kind(parts, CASE):
            length = card.data.get('length_mm')
            limit = case.data.get('max_gpu_length_mm')
            if length is None or limit is None or length <= limit:
                continue
            problems.append(Problem(
                rule='R-03',
                text=(
                    'The graphics card does not fit the case: '
                    f'{card.name} is {length} mm long, '
                    f'{case.name} takes up to {limit} mm.'),
                parts=(card, case),
                stops_order=True,
                reason=f'card {length} mm > case {limit} mm',
            ))
    return problems


def check_power_supply_is_strong_enough(parts):
    """R-04: it gives at least 1.3 times what the processor and the card need.

    Two parts of one kind are checked one by one: power is not added up (R-12).
    """
    problems = []
    for processor in of_kind(parts, PROCESSOR):
        for card in of_kind(parts, GRAPHICS_CARD):
            for supply in of_kind(parts, POWER_SUPPLY):
                processor_w = processor.data.get('power_w')
                card_w = card.data.get('power_w')
                gives = supply.data.get('power_w')
                if processor_w is None or card_w is None or gives is None:
                    continue
                together = processor_w + card_w
                # Whole numbers only: 1.3 as a float is not exact at the limit.
                if gives * 10 >= together * 13:
                    continue
                with_reserve = (together * 13 + 9) // 10  # rounded up
                problems.append(Problem(
                    rule='R-04',
                    text=(
                        'The power supply is too weak: '
                        f'{processor.name} ({processor_w} W) and '
                        f'{card.name} ({card_w} W) need {together} W together, '
                        f'{with_reserve} W with the 30% reserve. '
                        f'{supply.name} gives {gives} W.'),
                    parts=(processor, card, supply),
                    stops_order=True,
                    reason=(
                        f'power supply {gives} W < {with_reserve} W '
                        f'({processor_w} W + {card_w} W, with the 30% reserve)'),
                ))
    return problems


def check_motherboard_fits_case(parts):
    """R-27: the size of the motherboard is one of the sizes that the case takes.

    A case names its sizes in one text, such as 'mini-ITX; micro-ATX'.
    """
    problems = []
    for motherboard in of_kind(parts, MOTHERBOARD):
        for case in of_kind(parts, CASE):
            size = motherboard.data.get('form_factor')
            takes = case.data.get('fits_boards')
            if not size or not takes:
                continue
            sizes = [name.strip() for name in takes.split(';')]
            if size in sizes:
                continue
            *first, last = sizes
            words = f"{', '.join(first)} and {last}" if first else last
            problems.append(Problem(
                rule='R-27',
                text=(
                    'The motherboard does not fit the case: '
                    f'{motherboard.name} is {size}, '
                    f'{case.name} takes {words}.'),
                parts=(motherboard, case),
                stops_order=True,
                reason=f'motherboard {size} not in case {takes}',
            ))
    return problems


def check_missing_data(parts):
    """R-05: name each value that a check needs and we do not know.

    A check says nothing until all the parts it compares are there. The order
    is not stopped.
    """
    problems = []
    for compared in COMPARED_VALUES:
        if not all(of_kind(parts, kind) for kind, _, _ in compared):
            continue
        for kind, code, words in compared:
            for part in of_kind(parts, kind):
                if part.data.get(code) not in (None, ''):
                    continue
                problems.append(Problem(
                    rule='R-05',
                    text=(
                        'We cannot check this: we do not know the '
                        f'{words} of {part.name}.'),
                    parts=(part,),
                    stops_order=False,
                    reason=f'{words} is not known',
                ))
    return problems


def of_kind(parts, kind):
    return [part for part in parts if part.kind == kind]
