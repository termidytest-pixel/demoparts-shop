from oscar.apps.catalogue.reviews.apps import CatalogueReviewsConfig


class ReviewsConfig(CatalogueReviewsConfig):
    """Oscar's reviews app with our views (R-29).

    Not a fork: Oscar looks for these views through its catalogue app, so we
    would have to fork that one too. The name stays Oscar's, and with it the
    models, the migrations and the templates.
    """

    name = 'oscar.apps.catalogue.reviews'

    def ready(self):
        super().ready()
        from demoparts.reviews import views

        self.detail_view = views.ProductReviewDetail
        self.create_view = views.CreateProductReview
        self.vote_view = views.AddVoteView
