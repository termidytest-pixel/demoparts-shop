"""Only a review that our staff approved can be seen (R-29).

Oscar's list of reviews already looks at the status; these views do not.
"""
from django.contrib import messages
from django.shortcuts import get_object_or_404
from oscar.apps.catalogue.reviews import views
from oscar.core.loading import get_model

ProductReview = get_model('reviews', 'ProductReview')

SENT_TEXT = 'Thank you for your review. We check every review before it goes online.'


class CreateProductReview(views.CreateProductReview):
    def get_success_url(self):
        # Oscar's method would add its own text.
        messages.success(self.request, SENT_TEXT)
        return self.product.get_absolute_url()


class ProductReviewDetail(views.ProductReviewDetail):
    def get_queryset(self):
        return super().get_queryset().approved()


class AddVoteView(views.AddVoteView):
    def post(self, request, *args, **kwargs):
        get_object_or_404(ProductReview.objects.approved(), pk=kwargs['pk'])
        return super().post(request, *args, **kwargs)
