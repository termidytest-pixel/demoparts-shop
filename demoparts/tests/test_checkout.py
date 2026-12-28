from django.urls import reverse

from demoparts.tests.base import (
    CABLE, GOOD_BUILD, Order, R01_START, R01_TEXT, R02_TEXT, R03_START, R03_TEXT,
    R04_TEXT, R05_TEXT, R11_TEXT, R13_TEXT, R17_TEXT, R27_TEXT, R27_UNKNOWN_TEXT,
    SUPPLIER_LIST,
    ShopTestCase, r12_text)

# Everything fits. With GPU-0401 added, only R-04 fails.
AMD_BUILD = ('CPU-0102', 'MB-0202', 'RAM-0301', 'GPU-0402', 'CASE-0502', 'PSU-0601')


class CheckoutFitTests(ShopTestCase):
    def assert_back_in_cart(self, response, fit_text):
        self.assertRedirects(response, reverse('basket:summary'))
        self.assertContains(response, R11_TEXT, count=1)
        self.assertContains(response, fit_text, count=1)
        self.assertEqual(Order.objects.count(), 0)

    def assert_back_in_cart_r12(self, response, *texts):
        """Back in the cart because of R-12: never with the text of R-11."""
        self.assertRedirects(response, reverse('basket:summary'))
        self.assertNotContains(response, R11_TEXT)
        for text in texts:
            self.assertContains(response, text, count=1)
        self.assertEqual(Order.objects.count(), 0)

    def assert_ordered(self, response, skus):
        self.assertRedirects(response, reverse('checkout:thank-you'))
        order = Order.objects.get()
        self.assertCountEqual(
            order.lines.values_list('partner_sku', flat=True), skus)

    def test_r01_r02_r03_r04_r27_good_build_can_be_ordered_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.assert_ordered(self.place_order(), GOOD_BUILD)

    def test_r01_r02_r03_r04_r27_good_build_can_be_ordered_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.assert_ordered(self.place_order(), GOOD_BUILD)

    def test_r06_build_from_the_page_can_be_ordered_as_guest(self):
        self.put_build(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.assert_ordered(self.place_order(), GOOD_BUILD)

    def test_r06_build_from_the_page_can_be_ordered_signed_in(self):
        self.sign_in()
        self.put_build(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.assert_ordered(self.place_order(), GOOD_BUILD)

    def test_r08_incomplete_build_can_be_ordered_as_guest(self):
        self.assert_incomplete_build_is_ordered(guest=True)

    def test_r08_incomplete_build_can_be_ordered_signed_in(self):
        self.sign_in()
        self.assert_incomplete_build_is_ordered(guest=False)

    def assert_incomplete_build_is_ordered(self, guest):
        skus = ('CPU-0101', 'MB-0201', 'RAM-0301')
        self.add(*skus)
        self.assertNotContains(self.cart(), 'Still missing')
        self.open_checkout(guest)
        self.assertNotContains(
            self.client.get(reverse('checkout:preview')), 'Still missing')
        self.assert_ordered(self.place_order(), skus)

    def test_r11_proceed_to_checkout_goes_back_to_cart(self):
        self.add('CPU-0101', 'MB-0202')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)

    def test_r11_checkout_opens_after_replacing_motherboard(self):
        self.add('CPU-0101', 'MB-0202')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)
        self.remove('MB-0202')
        self.add('MB-0201')
        self.assertNotContains(self.cart(), R01_START)
        response = self.client.get(reverse('checkout:index'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'oscar/checkout/gateway.html')
        self.assertEqual(Order.objects.count(), 0)

    def test_r11_place_order_after_second_tab_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.add('MB-0202')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 motherboards'), R01_TEXT)

    def test_r11_place_order_after_second_tab_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.add('MB-0202')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 motherboards'), R01_TEXT)

    def test_r02_proceed_to_checkout_goes_back_to_cart(self):
        self.add('RAM-0302', 'MB-0201')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R02_TEXT)

    def test_r02_place_order_after_second_tab_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.add('RAM-0302')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 memory kits'), R02_TEXT)

    def test_r02_place_order_after_second_tab_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.add('RAM-0302')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 memory kits'), R02_TEXT)

    def test_r03_proceed_to_checkout_goes_back_to_cart(self):
        self.add('GPU-0401', 'CASE-0501')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R03_TEXT)

    # GPU-0401 fits the case of the good build, so the second tab also adds a
    # smaller case.
    def test_r03_place_order_after_second_tab_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.add('GPU-0401', 'CASE-0501')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 graphics cards'), r12_text('2 cases'), R03_TEXT)

    def test_r03_place_order_after_second_tab_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.add('GPU-0401', 'CASE-0501')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 graphics cards'), r12_text('2 cases'), R03_TEXT)

    def assert_supplier_case_can_be_ordered(self, guest):
        """The Intel Arc B580 (GPU-0402) with the NZXT H5 Flow (CASE-0503)."""
        self.import_parts(SUPPLIER_LIST)
        build = [sku for sku in GOOD_BUILD if sku != 'CASE-0502'] + ['CASE-0503']
        self.add(*build)
        self.assertNotContains(self.cart(), R03_START)
        self.open_checkout(guest)
        self.assert_ordered(self.place_order(), build)

    def test_r03_arc_b580_and_h5_flow_can_be_ordered_after_supplier_list_as_guest(self):
        self.assert_supplier_case_can_be_ordered(guest=True)

    def test_r03_arc_b580_and_h5_flow_can_be_ordered_after_supplier_list_signed_in(self):
        self.sign_in()
        self.assert_supplier_case_can_be_ordered(guest=False)

    def test_r04_proceed_to_checkout_goes_back_to_cart(self):
        self.add('CPU-0102', 'GPU-0401', 'PSU-0601')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R04_TEXT)

    def test_r04_place_order_after_second_tab_as_guest(self):
        self.add(*AMD_BUILD)
        self.open_checkout(guest=True)
        self.add('GPU-0401')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 graphics cards'), R04_TEXT)

    def test_r04_place_order_after_second_tab_signed_in(self):
        self.sign_in()
        self.add(*AMD_BUILD)
        self.open_checkout(guest=False)
        self.add('GPU-0401')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 graphics cards'), R04_TEXT)

    def test_r27_proceed_to_checkout_goes_back_to_cart_as_guest(self):
        self.assert_r27_stops_proceed_to_checkout()

    def test_r27_proceed_to_checkout_goes_back_to_cart_signed_in(self):
        self.sign_in()
        self.assert_r27_stops_proceed_to_checkout()

    def assert_r27_stops_proceed_to_checkout(self):
        self.add('MB-0204', 'CASE-0501')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R27_TEXT)

    def test_r27_place_order_after_second_tab_as_guest(self):
        self.assert_r27_stops_place_order(guest=True)

    def test_r27_place_order_after_second_tab_signed_in(self):
        self.sign_in()
        self.assert_r27_stops_place_order(guest=False)

    def assert_r27_stops_place_order(self, guest):
        self.add('CASE-0501')
        self.open_checkout(guest)
        self.add('MB-0204')
        self.assert_back_in_cart(self.place_order(), R27_TEXT)

    def test_r27_unknown_sizes_order_goes_through_as_guest(self):
        self.assert_build_with_unknown_sizes_is_ordered(guest=True)

    def test_r27_unknown_sizes_order_goes_through_signed_in(self):
        self.sign_in()
        self.assert_build_with_unknown_sizes_is_ordered(guest=False)

    def assert_build_with_unknown_sizes_is_ordered(self, guest):
        self.clear_value('CASE-0503', 'fits_boards')
        self.add('MB-0204', 'CASE-0503')
        self.assertContains(self.cart(), R27_UNKNOWN_TEXT, count=1)
        self.open_checkout(guest)
        self.assert_ordered(self.place_order(), ['MB-0204', 'CASE-0503'])

    def test_r05_order_goes_through_as_guest(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.add('GPU-0401', 'CASE-0503')
        self.assertContains(self.cart(), R05_TEXT, count=1)
        self.open_checkout(guest=True)
        self.assert_ordered(self.place_order(), ['GPU-0401', 'CASE-0503'])

    def test_r05_order_goes_through_signed_in(self):
        self.sign_in()
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.add('GPU-0401', 'CASE-0503')
        self.assertContains(self.cart(), R05_TEXT, count=1)
        self.open_checkout(guest=False)
        self.assert_ordered(self.place_order(), ['GPU-0401', 'CASE-0503'])

    def test_r05_build_from_the_page_can_be_ordered_as_guest(self):
        self.assert_build_with_unknown_limit_is_ordered(guest=True)

    def test_r05_build_from_the_page_can_be_ordered_signed_in(self):
        self.sign_in()
        self.assert_build_with_unknown_limit_is_ordered(guest=False)

    def assert_build_with_unknown_limit_is_ordered(self, guest):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.put_build('GPU-0401', 'CASE-0503')
        self.open_checkout(guest)
        self.assert_ordered(self.place_order(), ['GPU-0401', 'CASE-0503'])

    def test_r05_does_not_hide_a_problem_that_stops_the_order_as_guest(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.add('GPU-0401', 'CASE-0503')
        self.open_checkout(guest=True)
        self.add('CPU-0101', 'MB-0202')
        response = self.place_order()
        self.assert_back_in_cart(response, R01_TEXT)
        self.assertContains(response, R05_TEXT, count=1)

    def test_r05_does_not_hide_a_problem_that_stops_the_order_signed_in(self):
        self.sign_in()
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.add('GPU-0401', 'CASE-0503')
        self.open_checkout(guest=False)
        self.add('CPU-0101', 'MB-0202')
        response = self.place_order()
        self.assert_back_in_cart(response, R01_TEXT)
        self.assertContains(response, R05_TEXT, count=1)

    def test_r12_proceed_to_checkout_goes_back_to_cart_as_guest(self):
        self.add('MB-0201', 'MB-0201')
        self.assert_back_in_cart_r12(
            self.client.get(reverse('checkout:index'), follow=True),
            r12_text('2 motherboards'))

    def test_r12_proceed_to_checkout_goes_back_to_cart_signed_in(self):
        self.sign_in()
        self.add('MB-0201', 'MB-0201')
        self.assert_back_in_cart_r12(
            self.client.get(reverse('checkout:index'), follow=True),
            r12_text('2 motherboards'))

    def test_r12_place_order_after_second_tab_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.add('MB-0201')
        self.assert_back_in_cart_r12(self.place_order(), r12_text('2 motherboards'))

    def test_r12_place_order_after_second_tab_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.add('MB-0201')
        self.assert_back_in_cart_r12(self.place_order(), r12_text('2 motherboards'))

    def test_r18_good_build_with_two_cables_can_be_ordered_as_guest(self):
        self.create_cable()
        self.add(*GOOD_BUILD, CABLE, CABLE)
        self.open_checkout(guest=True)
        self.assert_ordered(self.place_order(), [*GOOD_BUILD, CABLE])
        self.assertEqual(Order.objects.get().lines.get(partner_sku=CABLE).quantity, 2)

    def test_r18_good_build_with_two_cables_can_be_ordered_signed_in(self):
        self.sign_in()
        self.create_cable()
        self.add(*GOOD_BUILD, CABLE, CABLE)
        self.open_checkout(guest=False)
        self.assert_ordered(self.place_order(), [*GOOD_BUILD, CABLE])
        self.assertEqual(Order.objects.get().lines.get(partner_sku=CABLE).quantity, 2)

    def test_r18_proceed_to_checkout_with_cable_goes_back_to_cart_as_guest(self):
        self.create_cable()
        self.add('CPU-0101', 'MB-0202', CABLE)
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)

    def test_r18_proceed_to_checkout_with_cable_goes_back_to_cart_signed_in(self):
        self.sign_in()
        self.create_cable()
        self.add('CPU-0101', 'MB-0202', CABLE)
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)

    def test_r18_renamed_kind_goes_back_to_cart_as_guest(self):
        self.rename_kind('Motherboard', 'Mainboard')
        self.add('CPU-0101', 'MB-0202')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)

    def test_r18_renamed_kind_goes_back_to_cart_signed_in(self):
        self.sign_in()
        self.rename_kind('Motherboard', 'Mainboard')
        self.add('CPU-0101', 'MB-0202')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)

    def test_r18_renamed_kind_after_import_goes_back_to_cart_as_guest(self):
        self.rename_kind('Motherboard', 'Mainboard')
        self.import_parts()
        self.add('CPU-0101', 'MB-0202')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)

    def test_r18_renamed_kind_after_import_goes_back_to_cart_signed_in(self):
        self.sign_in()
        self.rename_kind('Motherboard', 'Mainboard')
        self.import_parts()
        self.add('CPU-0101', 'MB-0202')
        self.assert_back_in_cart(
            self.client.get(reverse('checkout:index'), follow=True), R01_TEXT)

    def test_r18_place_order_after_rename_import_and_second_tab_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.rename_kind('Motherboard', 'Mainboard')
        self.import_parts()
        self.add('MB-0202')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 motherboards'), R01_TEXT)

    def test_r18_place_order_after_rename_import_and_second_tab_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.rename_kind('Motherboard', 'Mainboard')
        self.import_parts()
        self.add('MB-0202')
        self.assert_back_in_cart_r12(
            self.place_order(), r12_text('2 motherboards'), R01_TEXT)

    def test_r17_place_order_with_broken_check_as_guest(self):
        self.assert_broken_check_closes_the_checkout(guest=True)

    def test_r17_place_order_with_broken_check_signed_in(self):
        self.sign_in()
        self.assert_broken_check_closes_the_checkout(guest=False)

    def assert_broken_check_closes_the_checkout(self, guest):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest)
        with self.broken_check():
            self.assert_back_in_cart_r17(self.place_order())
            self.assertCountEqual(self.cart_skus(), GOOD_BUILD)
            self.remove('GPU-0402')
            self.assertContains(self.cart(), R17_TEXT, count=1)
            self.add('GPU-0402')
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R17_TEXT)
        self.open_checkout(guest)
        self.assert_ordered(self.place_order(), GOOD_BUILD)

    def assert_back_in_cart_r17(self, response):
        self.assertRedirects(response, reverse('basket:summary'))
        self.assertContains(response, R17_TEXT, count=1)
        self.assertNotContains(response, R11_TEXT)
        self.assertNotContains(response, R01_START)
        self.assertEqual(Order.objects.count(), 0)

    def test_r17_proceed_to_checkout_goes_back_to_cart_as_guest(self):
        self.add('CPU-0101', 'MB-0202')
        with self.broken_check():
            self.assert_back_in_cart_r17(
                self.client.get(reverse('checkout:index'), follow=True))

    def test_r17_proceed_to_checkout_goes_back_to_cart_signed_in(self):
        self.sign_in()
        self.add('CPU-0101', 'MB-0202')
        with self.broken_check():
            self.assert_back_in_cart_r17(
                self.client.get(reverse('checkout:index'), follow=True))


class CashPaymentTests(ShopTestCase):
    def assert_payment_step_says_cash(self):
        response = self.client.get(reverse('checkout:payment-details'))
        self.assertContains(response, R13_TEXT, count=1)
        self.assertNotContains(response, 'needs implementing')
        self.assertNotContains(response, 'django-oscar-')
        # Nothing to fill in or choose, so no card and no other way to pay.
        for field in ('<input', '<select', '<textarea', '<iframe'):
            self.assertNotContains(response, field)
        self.assertContains(
            response, f'id="view_preview" href="{reverse("checkout:preview")}"', count=1)

    def assert_ordered_with_cash(self):
        preview = self.client.get(reverse('checkout:preview'))
        self.assertContains(preview, R13_TEXT, count=1)
        self.assertNotContains(preview, 'Payment details to go here')
        confirmation = self.place_order()
        self.assertRedirects(confirmation, reverse('checkout:thank-you'))
        self.assertContains(confirmation, R13_TEXT, count=1)
        self.assertNotContains(confirmation, 'No payment was required')
        self.assertCountEqual(
            Order.objects.get().lines.values_list('partner_sku', flat=True), GOOD_BUILD)

    def test_r13_payment_step_says_cash_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.assert_payment_step_says_cash()

    def test_r13_payment_step_says_cash_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.assert_payment_step_says_cash()

    def test_r13_good_build_is_ordered_with_cash_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        self.assert_ordered_with_cash()

    def test_r13_good_build_is_ordered_with_cash_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        self.assert_ordered_with_cash()


class LastPageTests(ShopTestCase):
    def assert_last_page(self, response):
        """The page has the order number, no email and the rest of Oscar's page."""
        self.assertRedirects(response, reverse('checkout:thank-you'))
        order = Order.objects.get()
        self.assertContains(
            response, f'Order number: <strong>{order.number}</strong>', count=1)
        self.assertNotContains(response, 'confirmation email')
        self.assertNotContains(response, 'has been sent')
        for text in ('1 Test Street', R13_TEXT, 'Items purchased', 'Totals',
                     'Print this page', 'Continue shopping'):
            self.assertContains(response, text, count=1)
        for sku in GOOD_BUILD:
            self.assertContains(response, f'<p>{sku}</p>', count=1)

    def test_r14_last_page_says_no_emails_as_guest(self):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=True)
        response = self.place_order()
        self.assertContains(
            response, 'Your order has been placed. We do not send emails, '
            'so please write down your order number.', count=1)
        self.assertContains(response, 'View order status', count=1)
        self.assert_last_page(response)

    def test_r14_last_page_says_no_emails_signed_in(self):
        self.sign_in()
        self.add(*GOOD_BUILD)
        self.open_checkout(guest=False)
        response = self.place_order()
        order = Order.objects.get()
        link = f'/accounts/orders/{order.number}/'
        self.assertContains(
            response, 'Your order has been placed. We do not send emails. '
            f'You can find this order in <a href="{link}">your account</a>.', count=1)
        self.assertNotContains(response, 'write down your order number')
        self.assertNotContains(response, 'View order status')
        self.assert_last_page(response)
        order_page = self.client.get(link)
        self.assertEqual(order_page.status_code, 200)
        self.assertEqual(order_page.context['order'], order)


class CheckoutLogTests(ShopTestCase):
    def assert_blocked_order_is_logged(self, guest):
        self.add('CPU-0101', 'MB-0201')
        self.open_checkout(guest)
        self.remove('MB-0201')
        self.add('MB-0202')
        with self.new_log_lines() as lines:
            self.place_order()
        self.assertEqual(Order.objects.count(), 0)
        # "Place order" is stopped, and then the cart opens.
        order = lines[0].split()[0]
        self.assertRegex(order, r'^order=\d{6}$')
        self.assertEqual(lines, [
            f'{order} where={where} rule=R-01 result=blocked parts=CPU-0101,MB-0202 '
            'cart=CPU-0101,MB-0202 reason="processor LGA1700 != motherboard AM5"'
            for where in ('checkout', 'cart')])

    def test_r00_blocked_place_order_is_logged_as_guest(self):
        self.assert_blocked_order_is_logged(guest=True)

    def test_r00_blocked_place_order_is_logged_signed_in(self):
        self.sign_in()
        self.assert_blocked_order_is_logged(guest=False)

    def assert_order_is_logged(self, guest):
        self.add('CPU-0101', 'MB-0201')
        self.open_checkout(guest)
        with (self.new_log_lines() as lines,
              self.captureOnCommitCallbacks() as callbacks):
            self.place_order()
        order = Order.objects.get()
        parts = 'parts=CPU-0101,MB-0201'
        self.assertEqual(lines, [])  # open_checkout() already wrote the "ok" line
        # The order line waits until the database has saved the order.
        with self.new_log_lines() as lines:
            for callback in callbacks:
                callback()
        self.assertEqual(lines, [
            f'order={order.number} where=checkout rule=- result=ordered {parts} '
            f'reason="total {order.total_incl_tax} USD"'])

    def test_r00_order_is_logged_as_guest(self):
        self.assert_order_is_logged(guest=True)

    def test_r00_order_is_logged_signed_in(self):
        self.sign_in()
        self.assert_order_is_logged(guest=False)

    @staticmethod
    def results(lines):
        """The rule and the result of each line of the checkout."""
        return [
            ' '.join(line.split()[2:4]) for line in lines if ' where=checkout ' in line]

    def assert_ok_is_logged_once(self, guest):
        with self.new_log_lines() as lines:
            self.add(*GOOD_BUILD)
            self.open_checkout(guest)
            with self.captureOnCommitCallbacks(execute=True):
                self.place_order()
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(
            self.results(lines), ['rule=- result=ok', 'rule=- result=ordered'])

    def test_r00_checkout_logs_ok_once_for_one_order_as_guest(self):
        self.assert_ok_is_logged_once(guest=True)

    def test_r00_checkout_logs_ok_once_for_one_order_signed_in(self):
        self.sign_in()
        self.assert_ok_is_logged_once(guest=False)

    def assert_changed_cart_is_logged_again(self, guest):
        self.add('CPU-0101', 'MB-0201')
        self.open_checkout(guest)
        self.add('RAM-0301')
        with self.new_log_lines() as lines:
            self.client.get(reverse('checkout:preview'))
            self.place_order()
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(self.results(lines), ['rule=- result=ok'])
        self.assertIn(' parts=CPU-0101,MB-0201,RAM-0301 ', lines[0])

    def test_r00_changed_cart_is_logged_again_as_guest(self):
        self.assert_changed_cart_is_logged_again(guest=True)

    def test_r00_changed_cart_is_logged_again_signed_in(self):
        self.sign_in()
        self.assert_changed_cart_is_logged_again(guest=False)

    def assert_changed_answer_is_logged_again(self, guest):
        self.add('CPU-0101', 'MB-0201')
        self.open_checkout(guest)
        with self.new_log_lines() as lines:
            with self.broken_check():
                self.place_order()
                self.place_order()
            self.assertEqual(Order.objects.count(), 0)
            self.place_order()
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(
            self.results(lines), ['rule=R-17 result=blocked', 'rule=- result=ok'])

    def test_r00_changed_answer_is_logged_again_as_guest(self):
        self.assert_changed_answer_is_logged_again(guest=True)

    def test_r00_changed_answer_is_logged_again_signed_in(self):
        self.sign_in()
        self.assert_changed_answer_is_logged_again(guest=False)

    def assert_no_personal_data(self, guest):
        with self.new_log_lines() as lines:
            self.add(*GOOD_BUILD)
            self.open_checkout(guest)
            with self.captureOnCommitCallbacks(execute=True):
                self.place_order()
        text = '\n'.join(lines)
        self.assertIn('result=ordered', text)
        for private in (
                '@', 'example.com', 'Customer', 'customer', 'Test', 'Street',
                'New York', '10001 ', 'guest'):
            self.assertNotIn(private, text)

    def test_r00_log_has_no_personal_data_as_guest(self):
        self.assert_no_personal_data(guest=True)

    def test_r00_log_has_no_personal_data_signed_in(self):
        self.sign_in()
        self.assert_no_personal_data(guest=False)
