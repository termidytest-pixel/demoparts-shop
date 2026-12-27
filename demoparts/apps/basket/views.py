from oscar.apps.basket.views import BasketView as CoreBasketView


class BasketView(CoreBasketView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Count products, not lines or quantities: two of the same part are
        # still one part. values_list() runs a new query, so lines deleted
        # during this request are not counted.
        product_ids = self.request.basket.all_lines().values_list("product_id", flat=True)
        context["show_fit_notice"] = len(set(product_ids)) >= 2
        return context
