from oscar.apps.basket.views import BasketView as CoreBasketView

from demoparts.apps.basket.fit import check_basket


class BasketView(CoreBasketView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["fit_problems"] = check_basket(self.request.basket)
        return context
