from demoparts.tests.base import (
    GOOD_BUILD, Product, R01_START, R01_TEXT, R02_START, R02_TEXT, R03_START, R03_TEXT,
    R04_START, R04_TEXT, R05_START, R05_TEXT, ShopTestCase)


class CartFitTests(ShopTestCase):
    def test_r01_to_r05_good_build_has_no_warning_in_cart(self):
        self.add(*GOOD_BUILD)
        self.assertCountEqual(self.cart_skus(), GOOD_BUILD)
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R01_START)
        self.assertNotContains(response, R02_START)
        self.assertNotContains(response, R03_START)
        self.assertNotContains(response, R04_START)
        self.assertNotContains(response, R05_START)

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

    def set_length(self, sku, length):
        product = Product.objects.get(upc=sku)
        product.attr.length_mm = length
        product.save()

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

    def set_power(self, sku, watts):
        product = Product.objects.get(upc=sku)
        product.attr.power_w = watts
        product.save()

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
