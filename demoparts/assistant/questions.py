"""What the model may ask the shop. Today: find parts.

The code here gets only what the model wrote, never the page request, so it
cannot read a customer, a cart or an order.
"""
import json

from oscar.core.loading import get_class

from demoparts.build.parts import PLACES, get_parts

Selector = get_class('partner.strategy', 'Selector')

FIND_PARTS = {
    'name': 'find_parts',
    'description': (
        'Find parts that the shop sells, with part number, name, kind, technical '
        'data, price and stock. Use it before you name a part or a price. With '
        'no search words it returns every part of the kind.'),
    'strict': True,
    'input_schema': {
        'type': 'object',
        'properties': {
            'kind': {
                'anyOf': [
                    {'type': 'string', 'enum': list(PLACES)}, {'type': 'null'}],
                'description': 'The kind of part, or null for all kinds.',
            },
            'words': {
                'type': 'string',
                'description': (
                    'Words that the part number, the name or the technical data '
                    'must contain, for example "AM5". Can be empty.'),
            },
        },
        'required': ['kind', 'words'],
        'additionalProperties': False,
    },
}
QUESTIONS = [FIND_PARTS]


def answer_question(question):
    """Return the answer as the API wants it, also for a question we cannot read."""
    kind, words = question.values.get('kind'), question.values.get('words', '')
    is_readable = (
        question.name == FIND_PARTS['name']
        and (kind is None or kind in list(PLACES)) and isinstance(words, str))
    answer = (
        {'parts': find_parts(kind, words)} if is_readable
        else {'error': 'The shop cannot read this question.'})
    return {
        'type': 'tool_result',
        'tool_use_id': question.id,
        'content': json.dumps(answer),
        'is_error': not is_readable,
    }


def find_parts(kind, words):
    parts = get_parts(Selector().strategy())
    found = []
    for part_kind in [kind] if kind else PLACES:
        for part in parts[part_kind].values():
            text = f'{part.sku} {part.name} {PLACES[part_kind]} {part.facts}'.lower()
            if all(word in text for word in words.lower().split()):
                found.append({
                    'part_number': part.sku,
                    'name': part.name,
                    'kind': PLACES[part_kind],
                    'data': part.data,
                    'price': f'${part.price:,.2f}',
                    'stock': 'Sold out' if part.is_sold_out else 'In stock',
                })
    return found
