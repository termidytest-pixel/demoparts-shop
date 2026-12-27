from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from oscar.apps.checkout.exceptions import FailedPreCondition
from oscar.apps.checkout.session import CheckoutSessionMixin as CoreCheckoutSessionMixin

from demoparts.apps.basket.fit import check_basket


class CheckoutSessionMixin(CoreCheckoutSessionMixin):
    def check_basket_is_valid(self, request):
        """Also refuse a cart with parts that do not fit (R-11).

        The main checkout steps and "Place order" all list this method in their
        pre_conditions. The cart page itself says which parts do not fit.
        """
        super().check_basket_is_valid(request)
        if any(problem.stops_order for problem in check_basket(request.basket)):
            raise FailedPreCondition(
                url=reverse("basket:summary"),
                message=_("You cannot check out yet: some parts do not fit."),
            )
