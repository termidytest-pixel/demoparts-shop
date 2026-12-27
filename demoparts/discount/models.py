"""The full set (R-31) as an Oscar offer, for the cart, the order and the staff pages.

The offer in the database names these classes by their path, so do not move or
rename them without a migration. They have our own app label: with Oscar's,
Django would write their migration into the Oscar package.
"""
from oscar.apps.offer.benefits import apply_discount
from oscar.apps.offer.results import ZERO_DISCOUNT, BasketDiscount
from oscar.core.loading import get_model

from demoparts.apps.basket.fit import check_basket
from demoparts.build.parts import PLACES
from demoparts.discount.full_set import PERCENT, get_discount

Benefit = get_model('offer', 'Benefit')
Condition = get_model('offer', 'Condition')


def get_set_lines(offer, basket):
    """Return the lines of the six kinds that no other offer has used."""
    return [
        line for line in basket.all_lines()
        if line.product.get_product_class().slug in PLACES
        and line.is_available_for_offer_discount(offer)]


class FullSetCondition(Condition):
    name = 'One part of each of the six kinds, and they all fit'

    class Meta:
        app_label = 'discount'
        proxy = True

    def is_satisfied(self, offer, basket):
        # Offers are counted on every page that shows the cart total, so ask
        # about the fit only when all six kinds are there.
        kinds = {
            line.product.get_product_class().slug
            for line in get_set_lines(offer, basket)}
        # A second part of a kind (R-12), missing data (R-05) and a broken
        # check (R-17) are problems too.
        return kinds == set(PLACES) and check_basket(basket) == []


class FullSetBenefit(Benefit):
    name = f'{PERCENT}% off the six parts'

    class Meta:
        app_label = 'discount'
        proxy = True

    def apply(self, basket, condition, offer, **kwargs):
        lines = get_set_lines(offer, basket)
        prices = [line.unit_effective_price for line in lines]
        discount = get_discount(prices)
        if not discount:
            return ZERO_DISCOUNT
        # Each line gets the discount up to and including it, less what the lines
        # before it got. So all shares are whole cents and add up to the discount.
        given = 0
        for count, line in enumerate(lines, start=1):
            up_to_here = get_discount(prices[:count])
            apply_discount(line, up_to_here - given, 1, offer)
            given = up_to_here
        return BasketDiscount(discount)
