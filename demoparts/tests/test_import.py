from demoparts.tests.base import Product, ProductClass, ShopTestCase

SIX_KINDS = [
    'processor', 'motherboard', 'memory', 'graphics-card', 'case', 'power-supply']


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
