"""Checks the model's words before the customer reads them (R-20, R-22, R-24).

An answer must not have a dollar amount that is wrong, or a full PC that the
shop did not check. Every part named in it becomes a link to its page.

Like questions.py, this code never gets the page request.
"""
import re
from dataclasses import dataclass
from decimal import Decimal
from functools import cached_property

from oscar.core.loading import get_class

from demoparts.apps.basket.fit import CHECK_IS_BROKEN
from demoparts.assistant.builds import find_cheapest, get_total
from demoparts.build.parts import PLACES, get_parts

Selector = get_class('partner.strategy', 'Selector')

# One character for one, so that every position stays the same.
PLAIN = str.maketrans({
    '\u2018': "'", '\u2019': "'", '\u2010': '-', '\u2011': '-', '\u2013': '-',
    '\u00a0': ' ', '\u202f': ' '})

NUMBER = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d|[.,]\d)(?:\s?k\b)?'
AMOUNT = re.compile(
    rf'(?:\$|\bUSD)\s*(?P<after>{NUMBER})'
    rf'|(?<![\w.,])(?P<before>{NUMBER})'
    r'(?:[\s-]*(?:US[\s-]+)?(?:dollars?|bucks?)\b|\s?(?:\$|USD\b)(?!\s*\d))',
    re.IGNORECASE)
# What is left of an amount that we cannot read, such as "ninety dollars".
DOLLARS = re.compile(r'\$|\b(?:dollars?|bucks?|USD|cents)\b', re.IGNORECASE)
# A number of the customer, but not the one in "CPU-0101".
CUSTOMER_NUMBER = re.compile(rf'(?<![\w.,])(?<![a-z]-){NUMBER}', re.IGNORECASE)
LIMIT_WORDS = re.compile(r'\b(?:limits?|budgets?|spend|spending)\b', re.IGNORECASE)
DIFFERENCE_WORDS = re.compile(
    r'\b(?:over|under|above|below|within|left|more|less)\b', re.IGNORECASE)
SENTENCE_END = re.compile(r'(?<=[.!?])\s+|\n')


@dataclass(frozen=True)
class Piece:
    """A piece of an answer; with an address it is a link."""
    text: str
    url: str = ''


def read_number(text):
    text = text.replace(',', '').lower()
    if text.endswith('k'):
        return Decimal(text[:-1].strip()) * 1000
    return Decimal(text)


def read_customer_numbers(message):
    return {
        read_number(number)
        for number in CUSTOMER_NUMBER.findall(message.translate(PLAIN))}


def read_amounts(text):
    """Return the dollar amounts, or None if there is one that we cannot read."""
    if DOLLARS.search(AMOUNT.sub(' ', text)):
        return None
    return [
        read_number(match['after'] or match['before'])
        for match in AMOUNT.finditer(text)]


class Shop:
    """The parts and prices of this moment."""

    def __init__(self):
        self.kinds = get_parts(Selector().strategy())
        self.parts = {
            sku: part for parts in self.kinds.values() for sku, part in parts.items()}

    @cached_property
    def words(self):
        """{name or part number, in small letters: part}"""
        return {
            word.translate(PLAIN).lower(): part
            for part in self.parts.values() for word in (part.name, part.sku)}

    @cached_property
    def pattern(self):
        # The longest first: one name can be the start of another.
        words = sorted(self.words, key=len, reverse=True)
        return re.compile(
            rf"(?<!\w)(?:{'|'.join(map(re.escape, words))})(?!\w)", re.IGNORECASE)

    @cached_property
    def cheapest_total(self):
        """The amount of R-21, or None."""
        cheapest = find_cheapest(self.kinds)
        if cheapest is None or cheapest is CHECK_IS_BROKEN:
            return None
        return get_total(cheapest)

    def find_named(self, text):
        """Return (start, end, part) for every part named in this text."""
        if not self.parts:
            return []
        text = text.translate(PLAIN)
        found, position = [], 0
        while match := self.pattern.search(text, position):
            part = self.words[match[0].lower()]
            position = match.end()
            # "Name (part number)" is one link.
            number = re.compile(
                rf'\s?\({re.escape(part.sku)}\)', re.IGNORECASE).match(text, position)
            if number:
                position = number.end()
            found.append((match.start(), position, part))
        return found

    def get_named(self, text):
        """Return {part number: part}: a part that is named twice counts once."""
        return {part.sku: part for _, _, part in self.find_named(text)}

    def get_totals(self, builds):
        """Return the totals of these builds; one with a part that is gone has none."""
        return {
            get_total([self.parts[sku] for sku in skus])
            for skus in builds if all(sku in self.parts for sku in skus)}

    def is_correct(self, text, limits=(), shown=(), over_limit=()):
        """Can the customer read these words of the model?

        `limits` are the numbers of the customer. `shown` and `over_limit` are
        builds, as part numbers: those that the customer saw, and those that did
        not pass only because of their price.
        """
        text = text.translate(PLAIN)
        named = self.get_named(text)
        return (
            not self.has_unchecked_pc(named, shown)
            and self.has_correct_amounts(text, named, limits, [*shown, *over_limit]))

    def has_unchecked_pc(self, named, shown):
        kinds = {part.product.product_class.slug for part in named.values()}
        return kinds == set(PLACES) and not any(
            set(named) <= set(skus) for skus in shown)

    def has_correct_amounts(self, text, named, limits, builds):
        if read_amounts(text) is None:
            return False
        prices = {part.price for part in self.parts.values()}
        totals = self.get_totals(builds)
        if named:
            totals.add(get_total(named.values()))
        for sentence in SENTENCE_END.split(text):
            amounts = read_amounts(sentence)
            if amounts is None:  # an amount in two lines
                return False
            in_sentence = self.get_named(sentence).values()
            for amount in amounts:
                correct = totals | ({get_total(in_sentence)} if in_sentence else set())
                if amount in prices or self.is_explained(
                        amount, sentence, correct, limits):
                    continue
                # Last, because finding the cheapest PC is the most work.
                if self.cheapest_total is None or not self.is_explained(
                        amount, sentence, {self.cheapest_total}, limits):
                    return False
        return True

    @staticmethod
    def is_explained(amount, sentence, totals, limits):
        """Is it a total, the customer's limit, or the difference between the two?"""
        if amount in totals:
            return True
        names_limit = bool(LIMIT_WORDS.search(sentence))
        if names_limit and amount in limits:
            return True
        return (names_limit or bool(DIFFERENCE_WORDS.search(sentence))) and any(
            amount and amount == abs(total - limit)
            for total in totals for limit in limits)

    def link_parts(self, text):
        """Cut the text in pieces: every part named in it is a link (R-24)."""
        pieces, position = [], 0
        for start, end, part in self.find_named(text):
            if start > position:
                pieces.append(Piece(text[position:start]))
            pieces.append(Piece(text[start:end], part.product.get_absolute_url()))
            position = end
        if position < len(text):
            pieces.append(Piece(text[position:]))
        return tuple(pieces)
