from demoparts.tests.base import GOOD_BUILD, R01_START, R01_TEXT, ShopTestCase


class CartFitTests(ShopTestCase):
    def test_r01_good_build_has_no_warning_in_cart(self):
        self.add(*GOOD_BUILD)
        self.assertCountEqual(self.cart_skus(), GOOD_BUILD)
        response = self.cart()
        self.assertEqual(response.context['fit_problems'], [])
        self.assertNotContains(response, R01_START)

    def test_r01_cart_shows_processor_does_not_fit(self):
        self.add('CPU-0101', 'MB-0202')
        self.assertContains(self.cart(), R01_TEXT, count=1)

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
