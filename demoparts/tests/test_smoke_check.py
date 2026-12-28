"""tools/smoke_check.py against a real server: a good shop, then each sign of
docs/release.md made on purpose."""
import importlib.util
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.test import LiveServerTestCase, override_settings
from oscar.core.loading import get_class

from demoparts.tests.base import Country, Order, OwnIndexMixin, ShopTestCase, StockRecord

spec = importlib.util.spec_from_file_location(
    'smoke_check', settings.BASE_DIR / 'tools' / 'smoke_check.py')
smoke_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke_check)

CheckoutSessionMixin = get_class('checkout.session', 'CheckoutSessionMixin')


class SmokeCheckTests(OwnIndexMixin, LiveServerTestCase):
    def setUp(self):
        # The database is emptied after every test here, the index is not.
        call_command('clear_index', interactive=False, verbosity=0)
        ShopTestCase.import_parts()
        # Two, so that the address form asks for the country, as in the real shop.
        for code, name in (('US', 'United States'), ('AT', 'Austria')):
            Country.objects.create(
                iso_3166_1_a2=code, name=name, printable_name=name, is_shipping_country=True)

    def run_check(self, *arguments):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            status = smoke_check.main([self.live_server_url, '--wait', '0', *arguments])
        return status, output.getvalue()

    def assert_bad(self, sign, *texts):
        status, output = self.run_check()
        self.assertEqual(status, 1, output)
        for text in (f'Sign {sign},', 'BAD', *texts):
            self.assertIn(text, output)
        return output

    def without(self, template):
        """Shadow a template of the shop with an empty one."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / template
        path.parent.mkdir(parents=True)
        path.write_text('')
        templates = deepcopy(settings.TEMPLATES)
        templates[0]['DIRS'] = [folder.name]
        return override_settings(TEMPLATES=templates)

    def test_good_shop(self):
        status, output = self.run_check()
        self.assertEqual(status, 0, output)
        self.assertIn('GOOD', output)
        self.assertEqual(Order.objects.count(), 2)
        self.assertEqual(Order.objects.filter(user=None).count(), 1)

    def test_sign_1_page_with_an_error(self):
        with mock.patch(
                'demoparts.apps.basket.views.check_basket', side_effect=RuntimeError):
            with self.assertLogs('django.request', 'ERROR'):
                self.assert_bad(1, '/basket/ answers 500')

    def test_sign_2_other_price(self):
        StockRecord.objects.filter(partner_sku='PSU-0601').update(price='80.00')
        self.assert_bad(2, '(guest)', '(signed in)')

    def test_sign_2_sold_out(self):
        StockRecord.objects.filter(partner_sku='PSU-0601').update(num_in_stock=0)
        self.assert_bad(2, '(guest)', '(signed in)')

    def test_sign_3_checkout_opens(self):
        with mock.patch('demoparts.apps.checkout.session.check_basket', return_value=[]):
            self.assert_bad(3, '"Proceed to checkout"', '(guest)', '(signed in)')

    def test_sign_3_only_place_order_does_not_check(self):
        original = CheckoutSessionMixin.check_basket_is_valid

        def check(view, request):
            if request.method != 'POST':
                original(view, request)

        with mock.patch.object(CheckoutSessionMixin, 'check_basket_is_valid', check):
            output = self.assert_bad(3, '"Place order" ends at', '(guest)', '(signed in)')
        self.assertNotIn('"Proceed to checkout"', output)

    def test_sign_4_no_notice_on_the_not_found_page(self):
        with self.without('oscar/error.html'):
            self.assert_bad(4, '/no-such-page/')

    def test_sign_5_debug_page(self):
        with override_settings(DEBUG=True):
            self.assert_bad(5, '/no-such-page/')

    def test_shop_that_wakes_up_is_not_bad(self):
        asleep = self.without('oscar/partials/demo_notice.html')
        asleep.enable()
        with mock.patch.object(
                smoke_check.time, 'sleep', side_effect=lambda _: asleep.disable()) as sleep:
            status, output = self.run_check('--wait', '60')
        self.assertEqual(status, 0, output)
        sleep.assert_called_once()

    def test_no_answer_is_neither_good_nor_bad(self):
        with redirect_stderr(StringIO()) as output:
            status = smoke_check.main(['http://127.0.0.1:1', '--wait', '0'])
        self.assertEqual(status, 2)
        self.assertIn('CANNOT CHECK', output.getvalue())
