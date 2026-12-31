from unittest import mock

from oscar.core.loading import get_model

from demoparts.tests.base import (
    CABLE, GOOD_BUILD, R01_START, R01_TEXT, R02_START, R02_TEXT, R03_START, R03_TEXT,
    R04_START, R04_TEXT, R05_START, R05_TEXT, R12_START, R17_TEXT,
    R27_SMALLEST_CASE_TEXT, R27_START, R27_TEXT, R27_UNKNOWN_TEXT, ShopTestCase,
    r12_text)

Basket = get_model('basket', 'Basket')


class CartFitTests(ShopTestCase):
    def test_r01_to_r05_r12_r27_good_build_has_no_warning_in_cart(self):
        self.add(*GOOD_BUILD)
        self.assertCountEqual(self.cart_skus(), GOOD_BUILD)
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R01_START)
        self.assertNotContains(response, R02_START)
        self.assertNotContains(response, R03_START)
        self.assertNotContains(response, R04_START)
        self.assertNotContains(response, R05_START)
        self.assertNotContains(response, R12_START)
        self.assertNotContains(response, R27_START)

    def test_r01_cart_shows_processor_does_not_fit(self):
        self.add('CPU-0101', 'MB-0202')
        self.assertContains(self.cart(), R01_TEXT, count=1)

    def test_r02_cart_shows_memory_does_not_fit(self):
        self.add('RAM-0302', 'MB-0201')
        self.assertContains(self.cart(), R02_TEXT, count=1)

    def test_r03_cart_shows_graphics_card_does_not_fit(self):
        self.add('GPU-0401', 'CASE-0501')
        self.assertContains(self.cart(), R03_TEXT, count=1)

    def test_r03_limit_in_cart(self):
        self.add('GPU-0401', 'CASE-0501')
        self.set_length('GPU-0401', 338)
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R03_START)
        self.set_length('GPU-0401', 339)
        self.assertContains(
            self.cart(), R03_TEXT.replace('348 mm', '339 mm'), count=1)

    def test_r04_cart_shows_power_supply_is_too_weak(self):
        self.add('CPU-0102', 'GPU-0401', 'PSU-0601')
        self.assertContains(self.cart(), R04_TEXT, count=1)

    def test_r04_limit_in_cart(self):
        self.add('CPU-0102', 'GPU-0401', 'PSU-0601')
        self.set_power('GPU-0401', 330)
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R04_START)
        self.set_power('GPU-0401', 331)
        self.assertContains(
            self.cart(),
            'The power supply is too weak: AMD Ryzen 9 7900X (170 W) and ASUS TUF '
            'Gaming GeForce RTX 5080 16GB GDDR7 OC Edition (331 W) need 501 W '
            'together, 652 W with the 30% reserve. Corsair CX Series CX650 gives '
            '650 W.', count=1)

    def test_r05_cart_shows_what_we_cannot_check(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.add('GPU-0401', 'CASE-0503')
        response = self.cart()
        self.assertContains(
            response, f'<p class="alert alert-warning">{R05_TEXT}</p>', count=1, html=True)
        # Red would look as if the order is stopped.
        self.assertNotContains(response, 'alert-danger')

    def test_r05_other_problems_still_show_in_cart(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.add('GPU-0401', 'CASE-0503', 'CPU-0101', 'MB-0202')
        response = self.cart()
        self.assertContains(response, R05_TEXT, count=1)
        self.assertContains(
            response, f'<p class="alert alert-danger">{R01_TEXT}</p>', count=1, html=True)

    def test_r27_cart_shows_motherboard_does_not_fit_case(self):
        self.add('MB-0204', 'CASE-0501')
        self.assertContains(
            self.cart(), f'<p class="alert alert-danger">{R27_TEXT}</p>', count=1,
            html=True)
        self.assertCountEqual(self.cart_skus(), ['MB-0204', 'CASE-0501'])  # R-10

    def test_r27_limit_in_cart(self):
        self.add('MB-0206', 'CASE-0505')
        self.assertEqual(self.cart().context['fit_problems'], [])
        self.remove('MB-0206')
        self.add('MB-0201')
        self.assertContains(self.cart(), R27_SMALLEST_CASE_TEXT, count=1)

    def test_r27_unknown_sizes_show_in_cart(self):
        self.clear_value('CASE-0503', 'fits_boards')
        self.add('MB-0204', 'CASE-0503')
        response = self.cart()
        self.assertEqual(len(response.context['fit_problems']), 1)
        self.assertContains(
            response, f'<p class="alert alert-warning">{R27_UNKNOWN_TEXT}</p>', count=1,
            html=True)
        self.assertNotContains(response, 'alert-danger')

    def test_r09_processor_and_memory_texts_show_together(self):
        self.add('CPU-0103', 'MB-0203', 'RAM-0301')
        response = self.cart()
        self.assertContains(
            response,
            'The processor does not fit the motherboard: AMD Ryzen 5 7600 needs '
            'socket AM5, ASUS PRIME B760M-A D4-CSM has socket LGA1700.', count=1)
        self.assertContains(
            response,
            'The memory does not fit the motherboard: Corsair VENGEANCE 16GB (2x8GB) '
            'DDR5 6000MT/s CL36 is DDR5, ASUS PRIME B760M-A D4-CSM takes DDR4.', count=1)
        self.remove('MB-0203')
        self.add('MB-0202')
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R01_START)
        self.assertNotContains(response, R02_START)

    def test_r09_old_notice_is_gone(self):
        self.add('CPU-0101', 'MB-0201')
        self.assertNotContains(self.cart(), 'We do not check yet')

    def test_r09_text_goes_when_part_is_removed(self):
        self.add('CPU-0101', 'MB-0201', 'MB-0202')
        self.assertContains(self.cart(), R01_TEXT, count=1)
        # The cart page sends this request without a page reload.
        response = self.remove('MB-0202', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        html = response.json()['content_html']
        self.assertIn('ASUS PRIME B760M-A AX', html)
        self.assertNotIn(R01_START, html)
        self.assertNotContains(self.cart(), R01_START)

    def test_r10_part_that_does_not_fit_goes_into_cart(self):
        self.add('MB-0202')
        self.assertNotContains(self.cart(), R01_START)
        self.add('CPU-0101')
        self.assertCountEqual(self.cart_skus(), ['MB-0202', 'CPU-0101'])
        self.assertContains(self.cart(), R01_TEXT, count=1)

    def test_r12_cart_shows_two_of_the_same_part(self):
        for sku, words in (
                ('CPU-0101', '2 processors'),
                ('MB-0201', '2 motherboards'),
                ('RAM-0301', '2 memory kits'),
                ('GPU-0402', '2 graphics cards'),
                ('CASE-0502', '2 cases'),
                ('PSU-0601', '2 power supplies')):
            with self.subTest(sku=sku):
                self.add(sku, sku)
                response = self.cart()
                self.assertContains(response, r12_text(words), count=1)
                self.assertEqual(len(response.context['fit_problems']), 1)
                self.set_quantity(sku, 1)
                self.assertNotContains(self.cart(), R12_START)
                self.remove(sku)

    def test_r12_every_motherboard_is_checked_for_fit(self):
        self.add('CPU-0103', 'MB-0201', 'MB-0205')
        response = self.cart()
        self.assertContains(response, r12_text('2 motherboards'), count=1)
        self.assertContains(response, R01_START, count=2)
        for name in ('ASUS PRIME B760M-A AX', 'ASUS TUF GAMING B760-PLUS WIFI'):
            self.assertContains(
                response,
                'The processor does not fit the motherboard: AMD Ryzen 5 7600 needs '
                f'socket AM5, {name} has socket LGA1700.', count=1)
        self.remove('MB-0205')
        self.add('MB-0201')
        response = self.cart()
        self.assertContains(response, r12_text('2 motherboards'), count=1)
        self.assertContains(response, R01_START, count=1)

    def test_r12_older_cart_with_a_different_motherboard(self):
        self.sign_in()
        self.add('MB-0201')
        self.client.logout()
        self.assertEqual(self.cart_skus(), [])
        self.add('MB-0205')
        self.sign_in_with_form()
        self.assertContains(self.cart(), r12_text('2 motherboards'), count=1)
        self.assertCountEqual(self.cart_skus(), ['MB-0201', 'MB-0205'])

    def test_r12_older_cart_with_the_same_motherboard(self):
        self.sign_in()
        self.add('MB-0201')
        self.client.logout()
        self.assertEqual(self.cart_skus(), [])
        self.add('MB-0201')
        self.sign_in_with_form()
        response = self.cart()
        self.assertNotContains(response, R12_START)
        [form] = response.context['formset'].forms
        self.assertEqual(form.instance.product.upc, 'MB-0201')
        self.assertEqual(form.instance.quantity, 1)

    def test_r18_cable_gives_no_warning_in_cart(self):
        self.create_cable()
        self.add(*GOOD_BUILD, CABLE, CABLE)
        self.assertCountEqual(self.cart_skus(), [*GOOD_BUILD, CABLE])
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R05_START)
        self.assertNotContains(response, R12_START)

    def test_r18_parts_next_to_cable_are_checked_in_cart(self):
        self.create_cable()
        self.add('CPU-0101', 'MB-0202', CABLE)
        response = self.cart()
        self.assertContains(response, R01_TEXT, count=1)
        self.assertEqual(len(response.context['fit_problems']), 1)

    def test_r18_renamed_kind_is_still_checked_in_cart(self):
        self.add('CPU-0101', 'MB-0202')
        self.rename_kind('Motherboard', 'Mainboard')
        self.assertContains(self.cart(), R01_TEXT, count=1)
        self.import_parts()
        self.assertContains(self.cart(), R01_TEXT, count=1)

    def test_r17_cart_shows_the_text_once_in_place_of_the_others(self):
        self.add('CPU-0101', 'MB-0202', 'MB-0202')
        response = self.cart()
        self.assertContains(response, R01_TEXT, count=1)
        self.assertContains(response, r12_text('2 motherboards'), count=1)
        with self.broken_check():
            response = self.cart()
        self.assertContains(
            response, f'<p class="alert alert-danger">{R17_TEXT}</p>', count=1, html=True)
        self.assertNotContains(response, R01_START)
        self.assertNotContains(response, R12_START)
        self.assertNotContains(self.cart(), R17_TEXT)

    def test_r17_text_takes_the_place_of_r27(self):
        self.add('MB-0204', 'CASE-0501')
        with self.broken_check():
            response = self.cart()
        self.assertContains(response, R17_TEXT, count=1)
        self.assertNotContains(response, R27_START)
        self.assertContains(self.cart(), R27_TEXT, count=1)

    def test_r17_parts_can_be_added_and_removed(self):
        with self.broken_check():
            self.add(*GOOD_BUILD)
            self.assertCountEqual(self.cart_skus(), GOOD_BUILD)
            # The cart page sends this request without a page reload.
            response = self.remove('GPU-0402', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
            self.assertEqual(response.json()['content_html'].count(R17_TEXT), 1)
            self.assertEqual(len(self.cart_skus()), 5)
            self.assertContains(self.cart(), R17_TEXT, count=1)

    def test_r17_unreadable_answer_is_a_broken_check(self):
        self.add(*GOOD_BUILD)
        for answer in (None, 'R-01', ['R-01']):
            with self.subTest(answer=answer), self.broken_check(return_value=answer):
                self.assertContains(self.cart(), R17_TEXT, count=1)

    def test_r17_error_is_logged(self):
        self.add('CPU-0101')
        with self.broken_check() as log:
            self.cart()
        [entry] = log.output
        self.assertIn('Traceback', entry)
        self.assertIn('broken on purpose', entry)


class CartLogTests(ShopTestCase):
    def cart_lines(self):
        """Open the cart and return its log lines without the order number."""
        with self.new_log_lines() as lines:
            self.assertEqual(self.cart().status_code, 200)
        number = 100000 + Basket.objects.get().pk
        for line in lines:
            self.assertTrue(line.startswith(f'order={number} where=cart '), line)
        return [line.split(' where=cart ')[1] for line in lines]

    def test_r00_cart_logs_each_problem(self):
        self.add('CPU-0101', 'MB-0202', 'GPU-0401', 'CASE-0501')
        self.assertEqual(self.cart_lines(), [
            'rule=R-01 result=blocked parts=CPU-0101,MB-0202 '
            'cart=CPU-0101,MB-0202,GPU-0401,CASE-0501 '
            'reason="processor LGA1700 != motherboard AM5"',
            'rule=R-03 result=blocked parts=GPU-0401,CASE-0501 '
            'cart=CPU-0101,MB-0202,GPU-0401,CASE-0501 '
            'reason="card 348 mm > case 338 mm"'])

    def test_r00_cart_logs_ok(self):
        self.add('CPU-0101', 'MB-0201')
        self.assertEqual(self.cart_lines(), [
            'rule=- result=ok parts=CPU-0101,MB-0201 reason="no problem found"'])

    def test_r00_empty_cart_logs_nothing(self):
        with self.new_log_lines() as lines:
            self.cart()
        self.assertEqual(lines, [])
        self.add('CPU-0101')
        self.remove('CPU-0101')
        self.assertEqual(self.cart_lines(), [])

    def test_r00_missing_data_is_logged_as_not_checked(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.add('GPU-0401', 'CASE-0503')
        self.assertEqual(self.cart_lines(), [
            'rule=R-05 result=not_checked parts=CASE-0503 cart=GPU-0401,CASE-0503 '
            'reason="maximum graphics card length is not known"'])

    def test_r17_log_line_is_an_error_and_says_why(self):
        # new_log_lines() checks that the line is an ERROR.
        self.add('CPU-0101', 'MB-0201')
        start = (
            'rule=R-17 result=blocked parts=- cart=CPU-0101,MB-0201 '
            'reason="the check is broken: ')
        with self.broken_check():
            [line] = self.cart_lines()
        self.assertTrue(line.startswith(f'{start}RuntimeError: broken on purpose ('), line)
        self.assertRegex(line, r' \([\w.]+:\d+, \w+\)"$')
        with self.broken_check(return_value=None):
            [line] = self.cart_lines()
        self.assertRegex(line, r': TypeError: Not a list of problems: None \(fit\.py:\d+, ask\)"$')

    def test_r00_cart_works_when_the_log_cannot_be_written(self):
        self.add('CPU-0101', 'MB-0202')
        with (mock.patch('demoparts.shop_log.shop_log.log', side_effect=OSError),
              self.assertLogs('demoparts.shop_log_errors', 'ERROR')):
            response = self.cart()
        self.assertContains(response, R01_TEXT, count=1)
        self.assertNotContains(response, R17_TEXT)
