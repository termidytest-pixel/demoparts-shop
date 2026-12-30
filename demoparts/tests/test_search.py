from django.urls import reverse

from demoparts.tests.base import ShopTestCase

SIX_PROCESSORS = [f'CPU-010{number}' for number in range(1, 7)]
SIX_MOTHERBOARDS = [f'MB-020{number}' for number in range(1, 7)]


class SearchTests(ShopTestCase):
    def assert_finds(self, words, skus):
        """The search page lists exactly these parts, each of them once."""
        response = self.client.get(reverse('search:search'), {'q': words})
        page = response.context['page_obj']
        self.assertFalse(page.has_other_pages())
        self.assertCountEqual([result.object.upc for result in page.object_list], skus)

    def test_r28_socket_finds_processors_and_motherboards(self):
        for words in ('AM5', 'am5'):
            with self.subTest(words=words):
                self.assert_finds(words, [
                    'CPU-0102', 'CPU-0103', 'CPU-0104', 'MB-0202', 'MB-0204', 'MB-0206'])

    def test_r28_kind_finds_all_its_parts(self):
        for words, skus in (
                ('motherboard', SIX_MOTHERBOARDS), ('processor', SIX_PROCESSORS)):
            with self.subTest(words=words):
                self.assert_finds(words, skus)

    def test_r28_memory_type_finds_motherboards_and_memory(self):
        self.assert_finds('DDR4', ['MB-0203', 'RAM-0302', 'RAM-0304'])

    def test_r28_memory_type_and_kind_together(self):
        self.assert_finds('DDR4 motherboard', ['MB-0203'])

    def test_r28_name_and_part_number_as_before(self):
        self.assert_finds('ryzen', ['CPU-0102', 'CPU-0103', 'CPU-0104'])
        self.assert_finds('CPU-0101', ['CPU-0101'])

    def test_r28_kind_has_its_name_in_the_menu(self):
        self.rename_category('Motherboards', 'Mainboards')
        self.import_parts()  # updates the index
        self.assert_finds('mainboard', SIX_MOTHERBOARDS)
