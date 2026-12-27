import oscar.apps.checkout.apps as apps
from django.db import transaction


class CheckoutConfig(apps.CheckoutConfig):
    name = 'demoparts.apps.checkout'

    def ready(self):
        super().ready()
        from oscar.apps.order.signals import order_placed
        order_placed.connect(log_saved_order, dispatch_uid='shop_log')


def log_saved_order(sender, order, **kwargs):
    """Write the line only when the order is really in the database."""
    from demoparts.shop_log import log_order
    transaction.on_commit(lambda: log_order(order), robust=True)
