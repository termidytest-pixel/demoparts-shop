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


@dataclass(frozen=True)
class Part:
    kind: str
    name: str
    quantity: int = 1
    # What we know about the part, such as {'socket': 'AM5'}. A value that is
    # missing or None means "we do not know".
    data: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Problem:
    rule: str
    text: str  # exactly what the customer reads
    parts: tuple
    stops_order: bool


def check_build(parts):
    """Return a list of Problems. An empty list means: nothing wrong found."""
    parts = list(parts)
    return check_processor_fits_motherboard(parts)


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
            ))
    return problems


def of_kind(parts, kind):
    return [part for part in parts if part.kind == kind]
