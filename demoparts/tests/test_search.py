from django.core.management import call_command
from django.urls import reverse

from demoparts.tests.base import ShopTestCase

MOTHERBOARDS = ['MB-0201', 'MB-0202', 'MB-0203', 'MB-0204', 'MB-0205', 'MB-0206']


class SearchTests(ShopTestCase):
    def setUp(self):
        # The database goes back to the start after each test, the index does not.
        call_command('update_index', verbosity=0)

    def assert_finds(self, words, skus):
        """Compare all parts on the search page; a part that is there twice fails."""
        response = self.client.get(reverse('search:search'), {'q': words})
        self.assertEqual(response.status_code, 200)
        page = response.context['page']
        self.assertFalse(page.has_other_pages())
        self.assertCountEqual(
            [result.object.upc for result in page.object_list], skus, words)

    def test_r28_socket_finds_its_parts(self):
        parts = ['CPU-0102', 'CPU-0103', 'CPU-0104', 'MB-0202', 'MB-0204', 'MB-0206']
        self.assert_finds('AM5', parts)
        self.assert_finds('am5', parts)

    def test_r28_kind_finds_its_parts(self):
        self.assert_finds('motherboard', MOTHERBOARDS)
        self.assert_finds('processor', [
            'CPU-0101', 'CPU-0102', 'CPU-0103', 'CPU-0104', 'CPU-0105', 'CPU-0106'])

    def test_r28_memory_type_finds_its_parts(self):
        self.assert_finds('DDR4', ['MB-0203', 'RAM-0302', 'RAM-0304'])

    def test_r28_memory_type_and_kind_together(self):
        self.assert_finds('DDR4 motherboard', ['MB-0203'])

    def test_r28_name_and_part_number_as_before(self):
        self.assert_finds('ryzen', ['CPU-0102', 'CPU-0103', 'CPU-0104'])
        self.assert_finds('CPU-0101', ['CPU-0101'])

    def test_r28_renamed_category_is_found_by_its_new_name(self):
        self.rename_category('Motherboards', 'Mainboards')
        self.assert_finds('mainboard', MOTHERBOARDS)
        self.assert_finds('motherboard', [])

    def test_r28_unknown_value_is_not_a_word(self):
        self.clear_value('CPU-0102', 'socket')
        self.assert_finds('None', [])
        self.assert_finds(
            'AM5', ['CPU-0103', 'CPU-0104', 'MB-0202', 'MB-0204', 'MB-0206'])
