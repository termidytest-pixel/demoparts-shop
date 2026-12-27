from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from oscar.apps.checkout.exceptions import FailedPreCondition
from oscar.apps.checkout.session import CheckoutSessionMixin as CoreCheckoutSessionMixin

from demoparts.apps.basket.fit import check_basket
from demoparts.shop_log import log_fit_answer


class CheckoutSessionMixin(CoreCheckoutSessionMixin):
    def check_basket_is_valid(self, request):
        """Also refuse a cart with parts that do not fit (R-11), with more than
        one part of a kind (R-12), or that we cannot check (R-17).

        The main checkout steps and "Place order" all list this method in their
        pre_conditions. The cart page itself says what is wrong.
        """
        super().check_basket_is_valid(request)
        problems = check_basket(request.basket)
        log_fit_answer(
            "checkout", request.basket, problems, session=request.session)
        rules = {problem.rule for problem in problems if problem.stops_order}
        if rules & {"R-12", "R-17"}:
            # Never together with the text of R-11, even if parts do not fit too.
            raise FailedPreCondition(url=reverse("basket:summary"))
        if rules:
            raise FailedPreCondition(
                url=reverse("basket:summary"),
                message=_("You cannot check out yet: some parts do not fit."),
            )
