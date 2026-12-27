"""The discount for a full set (R-31): how much it is, and if staff have it on.

The build page and the offer in the cart (models.py) both count it here.
"""
from decimal import ROUND_HALF_UP, Decimal

from oscar.core.loading import get_model

from demoparts.build.parts import get_total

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
