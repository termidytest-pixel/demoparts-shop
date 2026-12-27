from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect
from django.views.generic import View
from oscar.apps.basket.views import BasketView as CoreBasketView

from demoparts.apps.basket.fit import check_basket
from demoparts.build.parts import PLACES, build_address, get_open_kind, get_parts
from demoparts.shop_log import log_fit_answer


class BasketView(CoreBasketView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["fit_problems"] = check_basket(self.request.basket)
        log_fit_answer("cart", self.request.basket, context["fit_problems"])
        return context


class PutBuildView(View):
    """Puts the build in the cart, in place of what was there (R-06)."""
    http_method_names = ['post']

    def post(self, request):
        skus = {kind: request.POST[kind] for kind in PLACES if request.POST.get(kind)}
        parts = get_parts(request.strategy)
        chosen = [parts[kind].get(sku) for kind, sku in skus.items()]
        # The page can be older than the stock, so look again before the cart is emptied.
        reasons = [
            f'{part.name} is sold out' for part in chosen
            if part and part.is_sold_out]
        if None in chosen:
            reasons.append('we no longer sell one of the parts')
        for reason in reasons:
            messages.error(
                request,
                f'We cannot put this build in the cart: {reason}. '
                'Your cart has not changed.')
        if reasons or not chosen:
            return redirect(build_address(get_open_kind(request.POST), skus))

        basket = request.basket
        with transaction.atomic():
            if basket.id:  # a new customer's cart is not in the database yet
                basket.flush()
            for part in chosen:
                basket.add_product(part.product)
        return redirect('basket:summary')
