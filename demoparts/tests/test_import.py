from django.urls import reverse

from demoparts.tests.base import Category, Product, ProductClass, ShopTestCase

SIX_KINDS = [
    'processor', 'motherboard', 'memory', 'graphics-card', 'case', 'power-supply']
# Code, first name and number of parts of every menu category.
SIX_CATEGORIES = [
    ('processor', 'Processors', 6), ('motherboard', 'Motherboards', 6),
    ('memory', 'Memory', 5), ('graphics-card', 'Graphics cards', 5),
    ('case', 'Cases', 5), ('power-supply', 'Power supplies', 4)]


class ImportKindTests(ShopTestCase):
    def assert_six_kinds(self):
        self.assertCountEqual(
            ProductClass.objects.values_list('slug', flat=True), SIX_KINDS)

    def test_r18_import_creates_the_six_kinds_of_the_fit_module(self):
        self.assert_six_kinds()

    def test_r18_import_after_rename_keeps_one_kind(self):
        self.rename_kind('Motherboard', 'Mainboard')
        self.import_parts()
        self.assert_six_kinds()
        kind = ProductClass.objects.get(slug='motherboard')
        self.assertEqual(kind.name, 'Mainboard')
        motherboards = Product.objects.filter(upc__startswith='MB-')
        self.assertEqual(motherboards.count(), 6)
        self.assertEqual(motherboards.filter(product_class=kind).count(), 6)


class ImportCategoryTests(ShopTestCase):
    def assert_categories(self, expected):
        """Compare the code, name and number of parts of every category."""
        self.assertCountEqual(
            [(category.code or None, category.name, category.product_set.count())
             for category in Category.objects.all()],
            expected)

    def renamed(self, old, new):
        return [
            (code, new if name == old else name, count)
            for code, name, count in SIX_CATEGORIES]

    def forget_codes(self):
        """Make the shop look as it did before the import wrote codes."""
        Category.objects.update(code=None)

    def test_r00_import_creates_six_categories_with_codes(self):
        self.assert_categories(SIX_CATEGORIES)

    def test_r00_import_after_category_rename_keeps_one_category(self):
        for _, name, _ in SIX_CATEGORIES:
            self.rename_category(name, f'{name} by staff')
        output = self.import_parts()
        self.assert_categories([
            (code, f'{name} by staff', count) for code, name, count in SIX_CATEGORIES])
        for product in Product.objects.all():
            self.assertEqual(product.categories.count(), 1, product.upc)
        self.assertNotIn('looks like a copy', output)

    def test_r00_import_after_rename_with_cleared_slug_keeps_one_category(self):
        self.rename_category('Motherboards', 'Mainboards', slug='')
        self.assertEqual(Category.objects.get(name='Mainboards').slug, 'mainboards')
        self.import_parts()
        self.assert_categories(self.renamed('Motherboards', 'Mainboards'))

    def test_r00_first_import_with_codes_finds_a_renamed_category(self):
        self.forget_codes()
        self.rename_category('Motherboards', 'Mainboards')
        self.import_parts()
        self.assert_categories(self.renamed('Motherboards', 'Mainboards'))

    def test_r00_second_category_is_reported_and_not_deleted(self):
        self.forget_codes()
        self.rename_category('Motherboards', 'Mainboards')
        # What the old import did after the rename.
        second = Category.add_root(name='Motherboards')
        parts = list(Product.objects.filter(upc__startswith='MB-'))
        second.product_set.add(*parts[1:])

        output = self.import_parts()
        # Five parts, not six: the import adds none to the second category.
        one_category = self.renamed('Motherboards', 'Mainboards')
        self.assert_categories([*one_category, (None, 'Motherboards', 5)])
        self.assertEqual(output.count('looks like a copy'), 1)
        self.assertIn(
            'Category "Motherboards" looks like a copy of "Mainboards". If you do '
            'not need it, delete it on the staff pages.', output)

        self.staff_browser().post(reverse(
            'dashboard:catalogue-category-delete', kwargs={'pk': second.pk}))
        output = self.import_parts()
        self.assert_categories(one_category)
        self.assertNotIn('looks like a copy', output)
