"""Shared setup: the real catalogue, and a customer who uses the shop's pages."""
import logging
import tempfile
from contextlib import contextmanager
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from haystack import connections
from oscar.core.loading import get_model

Category = get_model('catalogue', 'Category')
Country = get_model('address', 'Country')
Order = get_model('order', 'Order')
Partner = get_model('partner', 'Partner')
Product = get_model('catalogue', 'Product')
ProductClass = get_model('catalogue', 'ProductClass')
StockRecord = get_model('partner', 'StockRecord')

GOOD_BUILD = ('CPU-0101', 'MB-0201', 'RAM-0301', 'GPU-0402', 'CASE-0502', 'PSU-0601')
CABLE = 'CABLE-0001'
SUPPLIER_LIST = settings.BASE_DIR / 'data' / 'supplier-update.csv'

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
R13_TEXT = 'You pay in cash when the parcel arrives.'
R17_TEXT = (
    'We cannot check right now if your parts fit together, so you cannot check out. '
    'Please try again later.')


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
        # And out of the real shop log.
        cls.log_path = Path(folder.name) / 'shop.log'
        shop_log = logging.getLogger('demoparts.shop_log')
        [real] = shop_log.handlers
        handler = logging.FileHandler(cls.log_path, encoding='utf-8', delay=True)
        handler.setFormatter(real.formatter)
        patcher = mock.patch.object(shop_log, 'handlers', [handler])
        patcher.start()
        cls.addClassCleanup(handler.close)
        cls.addClassCleanup(patcher.stop)
        # And do not start or read the real silence of the alert.
        alert_file = override_settings(
            FIT_ALERT_FILE=Path(folder.name) / 'fit_alert_sent')
        alert_file.enable()
        cls.addClassCleanup(alert_file.disable)
        super().setUpClass()

    def setUp(self):
        super().setUp()
        settings.FIT_ALERT_FILE.unlink(missing_ok=True)

    @classmethod
    def setUpTestData(cls):
        cls.import_parts()
        Country.objects.create(
            iso_3166_1_a2='US', iso_3166_1_a3='USA', iso_3166_1_numeric='840',
            name='United States of America', printable_name='United States',
            is_shipping_country=True)

    @staticmethod
    def import_parts(*path):
        """Import the real parts, or another file, and return what the command prints."""
        output = StringIO()
        call_command('import_parts', *path, verbosity=0, stdout=output)
        return output.getvalue()

    @contextmanager
    def new_log_lines(self):
        """Yield a list; at the end it has the shop log lines written meanwhile.

        The time and the level are checked and left out: only a broken check is an ERROR.
        """
        def read():
            if not self.log_path.exists():
                return []
            return self.log_path.read_text(encoding='utf-8').splitlines()
        before = len(read())
        lines = []
        yield lines
        for line in read()[before:]:
            level = 'ERROR' if ' rule=R-17 ' in line else 'INFO'
            self.assertRegex(
                line, rf'^\d{{4}}-\d\d-\d\dT\d\d:\d\d:\d\dZ {level} ')
            lines.append(line.split(f' {level} ', 1)[1])

    def create_cable(self):
        """Sell a product that is not one of the six kinds."""
        cable = Product.objects.create(
            upc=CABLE, title='SATA cable',
            product_class=ProductClass.objects.create(name='Cable'))
        StockRecord.objects.create(
            product=cable, partner=Partner.objects.get(code='demoparts'),
            partner_sku=CABLE, price_currency='USD', price=Decimal('5.00'),
            num_in_stock=50)

    @staticmethod
    def staff_browser():
        """A browser of its own, signed in as staff."""
        staff, _ = get_user_model().objects.get_or_create(
            username='staff', defaults={
                'email': 'staff@example.com', 'is_staff': True, 'is_superuser': True})
        browser = Client()
        browser.force_login(
            staff, backend='oscar.apps.customer.auth_backends.EmailBackend')
        return browser

    @staticmethod
    def form_data(*forms):
        """What a browser sends for these forms when nothing is changed."""
        return {
            field.html_name: field.value() for form in forms for field in form
            # A browser leaves these out.
            if field.value() not in (None, False)
            and not field.field.widget.needs_multipart_form}

    def rename_category(self, old, new, **changes):
        """Change the name of a menu category on the staff pages."""
        browser = self.staff_browser()
        category = Category.objects.get(name=old)
        url = reverse(
            'dashboard:catalogue-category-update', kwargs={'pk': category.pk})
        data = self.form_data(browser.get(url).context['form'])
        self.assertEqual(
            browser.post(url, {**data, 'name': new, **changes}).status_code, 302)
        category.refresh_from_db()
        self.assertEqual(category.name, new)

    def rename_kind(self, old, new):
        """Change the name of a kind on the staff pages."""
        browser = self.staff_browser()
        kind = ProductClass.objects.get(name=old)
        url = reverse('dashboard:catalogue-class-update', kwargs={'pk': kind.pk})
        context = browser.get(url).context
        formset = context['attributes_formset']
        data = self.form_data(
            context['form'], formset.management_form, *formset.forms)
        data['name'] = new
        self.assertRedirects(
            browser.post(url, data), reverse('dashboard:catalogue-class-list'))
        kind.refresh_from_db()
        self.assertEqual(kind.name, new)

    @contextmanager
    def broken_check(self, **how):
        """Break the fit module; its errors go to the yielded log, not the screen."""
        how = how or {'side_effect': RuntimeError('broken on purpose')}
        with (mock.patch('demoparts.apps.basket.fit.check_build', **how),
              self.assertLogs('demoparts.apps.basket.fit', 'ERROR') as log):
            yield log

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

    def set_length(self, sku, length):
        product = Product.objects.get(upc=sku)
        product.attr.length_mm = length
        product.save()

    def set_power(self, sku, watts):
        product = Product.objects.get(upc=sku)
        product.attr.power_w = watts
        product.save()

    def add(self, *skus):
        """Add parts to the cart the way the product page does."""
        for sku in skus:
            product = Product.objects.get(upc=sku)
            response = self.client.post(
                reverse('basket:add', kwargs={'pk': product.pk}), {'quantity': 1})
            self.assertEqual(response.status_code, 302)
            self.assertIn(sku, self.cart_skus())

    def put_build(self, *skus):
        """Send a build to the cart, as the button on the build page does."""
        return self.client.post(reverse('basket:put-build'), {
            Product.objects.get(upc=sku).product_class.slug: sku for sku in skus})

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
