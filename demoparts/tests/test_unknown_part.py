from demoparts.tests.base import ShopTestCase


class UnknownPartTests(ShopTestCase):
    def test_r06_unknown_part_number_is_named(self):
        page = self.client.get('/build-your-pc/?processor=CPU-0999')
        self.assertContains(page, 'We do not sell CPU-0999.', count=1)

    def test_r06_known_part_number_has_no_such_line(self):
        page = self.client.get('/build-your-pc/?processor=CPU-0101')
        self.assertNotContains(page, 'We do not sell CPU')
