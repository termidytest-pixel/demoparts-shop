"""What the model may ask the shop. Today: find parts, suggest a build.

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
SUGGEST_BUILD = {
    'name': 'suggest_build',
    'description': (
        'Suggest a full PC: one part of each of the six kinds. This is the only '
        'way to show a build to the customer. The shop checks that the parts fit '
        'together, are in stock and are within the limit. If the build passes, the '
        'shop shows it with names, prices and the total; if not, you get the '
        'reasons and can try again. You have three tries for one message.'),
    'strict': True,
    'input_schema': {
        'type': 'object',
        'properties': {
            **{
                kind: {
                    'type': 'string',
                    'description': f'The part number of the {name}.',
                } for kind, name in PLACES.items()},
            'limit': {
                'anyOf': [{'type': 'number'}, {'type': 'null'}],
                'description': (
                    'The most that the customer wants to spend, in dollars, or '
                    'null if they named no limit.'),
            },
            'reason': {
                'type': 'string',
                'description': (
                    'One sentence for the customer that says why this build suits '
                    'their wish, without dollar amounts.'),
            },
        },
        'required': [*PLACES, 'limit', 'reason'],
        'additionalProperties': False,
    },
}
QUESTIONS = [FIND_PARTS, SUGGEST_BUILD]


def answer_question(question):
    """Answer find_parts, or say that we cannot read the question.

    A suggested build goes to builds.py instead: its answer can be for the customer.
    """
    kind, words = question.values.get('kind'), question.values.get('words', '')
    is_readable = (
        question.name == FIND_PARTS['name']
        and (kind is None or kind in list(PLACES)) and isinstance(words, str))
    answer = (
        {'parts': find_parts(kind, words)} if is_readable
        else {'error': 'The shop cannot read this question.'})
    return to_result(question, answer, is_error=not is_readable)


def to_result(question, answer, is_error):
    """Return the answer to a question as the API wants it."""
    return {
        'type': 'tool_result',
        'tool_use_id': question.id,
        'content': json.dumps(answer),
        'is_error': is_error,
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
