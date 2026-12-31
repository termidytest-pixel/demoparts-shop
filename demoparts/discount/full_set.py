"""The discount for a full set (R-31): how much it is, and if staff have it on.

The build page, the list of saved builds, "Help me choose" and the offer in the
cart (models.py) all count it here.
"""
from decimal import ROUND_HALF_UP, Decimal

from oscar.core.loading import get_model

from demoparts.apps.basket.fit import check_products
from demoparts.build.parts import PLACES, get_total

ConditionalOffer = get_model('offer', 'ConditionalOffer')

PERCENT = Decimal('5')


def get_discount(prices):
    """Return the discount for a full set with these prices, in whole cents."""
    return (get_total(prices) * PERCENT / 100).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP)


def is_offer_on():
    """Return whether customers get the discount now; staff can switch it off."""
    return ConditionalOffer.active.filter(
        offer_type=ConditionalOffer.SITE,
        condition__proxy_class='demoparts.discount.models.FullSetCondition',
        benefit__proxy_class='demoparts.discount.models.FullSetBenefit').exists()


def get_full_set_price(chosen, fit_problems=None):
    """Return the lower price of the build {kind: part}, or None if it has none.

    The build page, the list of saved builds and "Help me choose" all ask here,
    so they always agree (R-33). A caller that knows the fit problems passes
    them; without them the fit is checked here, and only for a build with all
    six kinds.
    """
    if len(chosen) != len(PLACES):
        return None
    if fit_problems is None:
        fit_problems = check_products(part.product for part in chosen.values())
    if fit_problems or not is_offer_on():
        return None
    prices = [part.price for part in chosen.values()]
    return get_total(prices) - get_discount(prices)
