"""Shared setup: the real catalogue, and a customer who uses the shop's pages."""
import tempfile
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from haystack import connections
from oscar.core.loading import get_model

Country = get_model('address', 'Country')
Order = get_model('order', 'Order')
Product = get_model('catalogue', 'Product')

GOOD_BUILD = ('CPU-0101', 'MB-0201', 'RAM-0301', 'GPU-0402', 'CASE-0502', 'PSU-0601')

R01_TEXT = (
    'The processor does not fit the motherboard: Intel Core i5-12400F processor '
    'needs socket LGA1700, ASUS PRIME B650M-A AX II has socket AM5.')
R01_START = 'The processor does not fit the motherboard'
R02_TEXT = (
    'The memory does not fit the motherboard: Corsair VENGEANCE LPX 16GB (2 x 8GB) '
    'DDR4 3200MHz C16 is DDR4, ASUS PRIME B760M-A AX takes DDR5.')
R02_START = 'The memory does not fit the motherboard'
R03_TEXT = (
    'The graphics card does not fit the case: ASUS TUF Gaming GeForce RTX 5080 16GB '
    'GDDR7 OC Edition is 348 mm long, ASUS Prime AP201 MicroATX Case takes up to 338 mm.')
R03_START = 'The graphics card does not fit the case'
R04_TEXT = (
    'The power supply is too weak: AMD Ryzen 9 7900X (170 W) and ASUS TUF Gaming '
    'GeForce RTX 5080 16GB GDDR7 OC Edition (360 W) need 530 W together, 689 W with '
    'the 30% reserve. Corsair CX Series CX650 gives 650 W.')
R04_START = 'The power supply is too weak'
R05_TEXT = (
    'We cannot check this: we do not know the maximum graphics card length of '
    'NZXT H5 Flow.')
R05_START = 'We cannot check this'
R11_TEXT = 'You cannot check out yet: some parts do not fit.'
R12_START = 'One cart is one PC'


def r12_text(count_and_kind):
    """The R-12 text, for example for '2 motherboards'."""
    return (
        f'One cart is one PC, and you have {count_and_kind}. Please keep one and '
        'order the rest separately.')


class ShopTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep the tests out of the development search index. Haystack reads
        # HAYSTACK_CONNECTIONS once, at start, so override_settings() is not
        # enough: change the live connection.
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.addClassCleanup(connections.reload, 'default')
        test_index = {
            **connections.connections_info['default'],
            'PATH': Path(folder.name) / 'index',
        }
        patcher = mock.patch.dict(connections.connections_info, default=test_index)
        patcher.start()
        cls.addClassCleanup(patcher.stop)
        connections.reload('default')
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        call_command('import_parts', verbosity=0, stdout=mock.Mock())
        Country.objects.create(
            iso_3166_1_a2='US', iso_3166_1_a3='USA', iso_3166_1_numeric='840',
            name='United States of America', printable_name='United States',
            is_shipping_country=True)

    def sign_in(self):
        user = get_user_model().objects.create_user(
            'customer', 'customer@example.com', 'a-long-password')
        self.client.force_login(
            user, backend='oscar.apps.customer.auth_backends.EmailBackend')

    def sign_in_with_form(self):
        """Sign the customer of sign_in() in again, on the sign-in page."""
        response = self.client.post(reverse('customer:login'), {
            'login-username': 'customer@example.com',
            'login-password': 'a-long-password',
            'login_submit': 'Log In'})
        self.assertEqual(response.status_code, 302)

    def clear_value(self, sku, code):
        """Make a value of a part unknown."""
        product = Product.objects.get(upc=sku)
        setattr(product.attr, code, None)
        product.save()
        self.assertFalse(
            product.attribute_values.filter(attribute__code=code).exists())

    def add(self, *skus):
        """Add parts to the cart the way the product page does."""
        for sku in skus:
            product = Product.objects.get(upc=sku)
            response = self.client.post(
                reverse('basket:add', kwargs={'pk': product.pk}), {'quantity': 1})
            self.assertEqual(response.status_code, 302)
            self.assertIn(sku, self.cart_skus())

    def remove(self, sku, **headers):
        """Press "Remove" next to a part in the cart."""
        response = self.change_line(sku, 'DELETE', 'on', **headers)
        self.assertNotIn(sku, self.cart_skus())
        return response

    def set_quantity(self, sku, quantity):
        """Change the quantity of a part in the cart."""
        self.change_line(sku, 'quantity', quantity)
        [line] = [
            form.instance for form in self.cart().context['formset'].forms
            if form.instance.product.upc == sku]
        self.assertEqual(line.quantity, quantity)

    def change_line(self, sku, field, value, **headers):
        formset = self.cart().context['formset']
        data = {
            f'{formset.prefix}-TOTAL_FORMS': len(formset.forms),
            f'{formset.prefix}-INITIAL_FORMS': len(formset.forms),
        }
        for form in formset.forms:
            data[f'{form.prefix}-id'] = form.instance.pk
            data[f'{form.prefix}-quantity'] = form.instance.quantity
            if form.instance.product.upc == sku:
                data[f'{form.prefix}-{field}'] = value
        return self.client.post(reverse('basket:summary'), data, **headers)

    def cart(self):
        return self.client.get(reverse('basket:summary'))

    def cart_skus(self):
        return [
            form.instance.product.upc
            for form in self.cart().context['formset'].forms]

    def open_checkout(self, guest):
        """Go through the checkout up to the page with "Place order"."""
        if guest:
            response = self.client.post(reverse('checkout:index'), {
                'username': 'guest@example.com', 'options': 'anonymous'})
        else:
            response = self.client.get(reverse('checkout:index'))
        self.assertRedirects(response, reverse('checkout:shipping-address'))
        response = self.client.post(reverse('checkout:shipping-address'), {
            'first_name': 'Test', 'last_name': 'Customer', 'line1': '1 Test Street',
            'line4': 'New York', 'postcode': '10001'}, follow=True)
        self.assertRedirects(response, reverse('checkout:payment-details'))
        response = self.client.get(reverse('checkout:preview'))
        self.assertContains(response, 'place_order')

    def place_order(self):
        return self.client.post(
            reverse('checkout:preview'), {'action': 'place_order'}, follow=True)
