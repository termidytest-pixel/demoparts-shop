import oscar.apps.basket.apps as apps
from django.urls import path
from oscar.core.loading import get_class


class BasketConfig(apps.BasketConfig):
    name = 'demoparts.apps.basket'

    def ready(self):
        super().ready()
        self.put_build_view = get_class('basket.views', 'PutBuildView')

    def get_urls(self):
        return [
            *super().get_urls(),
            *self.post_process_urls([
                path('put-build/', self.put_build_view.as_view(), name='put-build')]),
        ]
