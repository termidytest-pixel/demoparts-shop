from unittest import mock

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse

from demoparts.tests.base import GOOD_BUILD, Product, ShopTestCase

R14_TEXT = (
    'Demo shop: nothing is sold here. Do not enter real personal data. '
    'This shop is not connected with the makers of the parts.')


class DemoNoticeTests(ShopTestCase):
    def assert_notice(self, response, status_code=200):
        self.assertContains(response, R14_TEXT, count=1, status_code=status_code)

    def assert_notice_at(self, *names):
        for name in names:
            with self.subTest(page=name):
                self.assert_notice(self.client.get(reverse(name)))

    def sign_in_staff(self):
        user = get_user_model().objects.create_superuser(
            'staff', 'staff@example.com', 'a-long-password')
        self.client.force_login(
            user, backend='oscar.apps.customer.auth_backends.EmailBackend')

    def test_r14_product_page(self):
        product = Product.objects.get(upc='CPU-0101')
        self.assert_notice(self.client.get(product.get_absolute_url()))

    def test_r14_build_page(self):
        self.assert_notice_at('build')

    def test_r14_help_me_choose(self):
        self.assert_notice_at('assistant')

    def test_r14_cart(self):
        self.assert_notice(self.cart())
        self.add('CPU-0101')
        self.assert_notice(self.cart())

    def test_r14_checkout_pages_as_guest(self):
        self.add(*GOOD_BUILD)
        self.assert_notice_at('checkout:index')
        self.open_checkout(guest=True)
        self.assert_checkout_pages()

    def test_r14_checkout_pages_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.assert_checkout_pages()

    def assert_checkout_pages(self):
        self.assert_notice_at(
            'checkout:shipping-address', 'checkout:payment-details', 'checkout:preview')
        response = self.place_order()
        self.assertRedirects(response, reverse('checkout:thank-you'))
        self.assert_notice(response)

    def test_r14_account_pages(self):
        self.assert_notice_at('customer:login')
        self.sign_in()
        self.assert_notice_at('customer:profile-view')

    def test_r14_staff_pages(self):
        self.assert_notice_at('dashboard:login')
        self.sign_in_staff()
        self.assert_notice_at('dashboard:index', 'dashboard:order-list')

    def test_r14_staff_page_of_the_assistant(self):
        self.sign_in_staff()
        self.assert_notice_at('assistant-switch')

    def test_r14_django_admin(self):
        self.assert_notice_at('admin:login')
        self.sign_in_staff()
        self.assert_notice_at('admin:index')
        self.assert_notice(
            self.client.get(reverse('admin:auth_user_add'), {'_popup': 1}))

    def test_r14_address_that_does_not_exist(self):
        self.assert_notice(self.client.get('/no-such-page/'), status_code=404)

    def test_r14_no_permission_page(self):
        with self.broken_cart(PermissionDenied):
            self.assert_notice(self.cart(), status_code=403)

    def test_r14_server_error_page(self):
        self.client.raise_request_exception = False
        with self.broken_cart(RuntimeError), self.assertLogs('django.request', 'ERROR'):
            self.assert_notice(self.cart(), status_code=500)

    def broken_cart(self, error):
        return mock.patch(
            'demoparts.apps.basket.views.check_basket', side_effect=error)

    def test_r14_expired_form_page(self):
        self.client = Client(enforce_csrf_checks=True)
        response = self.client.post(reverse('customer:login'), {})
        self.assert_notice(response, status_code=403)
