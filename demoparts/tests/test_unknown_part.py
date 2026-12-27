from demoparts.tests.base import ShopTestCase


class UnknownPartTests(ShopTestCase):
    def test_r06_unknown_part_number_is_named(self):
        page = self.client.get('/build-your-pc/?processor=CPU-0999')
        self.assertContains(page, 'We do not sell CPU-0999.', count=1)

    def test_r06_known_part_number_has_no_such_line(self):
        page = self.client.get('/build-your-pc/?processor=CPU-0101')
        self.assertNotContains(page, 'We do not sell CPU')

    def test_r06_unknown_part_number_is_escaped(self):
        page = self.client.get(
            '/build-your-pc/', {'processor': '<script>alert(1)</script>'})
        self.assertContains(
            page, 'We do not sell &lt;script&gt;alert(1)&lt;/script&gt;.', count=1)
        self.assertNotContains(page, '<script>alert(1)')

    def test_r06_part_in_the_wrong_place_is_not_called_unknown(self):
        page = self.client.get('/build-your-pc/?processor=CPU-0999&memory=MB-0201')
        self.assertContains(page, 'We do not sell CPU-0999.', count=1)
        self.assertNotContains(page, 'We do not sell MB-0201')
        self.assertContains(page, '<strong>Total: $0.00</strong>', html=True)
