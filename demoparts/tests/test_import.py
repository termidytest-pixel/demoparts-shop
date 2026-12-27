import csv
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import CommandError, call_command
from django.urls import reverse

from demoparts.tests.base import (
    SUPPLIER_LIST, Category, Product, ProductClass, ShopTestCase, StockRecord)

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


class ChangedImportTestCase(ShopTestCase):
    def import_changed(self, change):
        """Import a changed copy of the parts and return the log lines."""
        with (settings.BASE_DIR / 'data' / 'parts.csv').open(
                newline='', encoding='utf-8-sig') as f:
            rows = {row['sku']: row for row in csv.DictReader(f)}
        change(rows)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'new parts.csv'
            with path.open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, rows['CPU-0101'])
                writer.writeheader()
                writer.writerows(rows.values())
            with self.new_log_lines() as lines:
                try:
                    call_command('import_parts', path, stdout=StringIO())
                except CommandError as error:
                    self.error = error
        return lines


class ImportLogTests(ChangedImportTestCase):
    def test_r00_import_logs_changed_values(self):
        old_price = StockRecord.objects.get(partner_sku='MB-0201').price

        def change(rows):
            rows['CASE-0501']['max_gpu_length_mm'] = '358'
            rows['MB-0201']['price_usd'] = '1.50'
            rows['RAM-0301']['memory_type'] = ''
        self.assertCountEqual(self.import_changed(change), [
            'part=CASE-0501 value=max_gpu_length_mm old=338 new=358 '
            'file="new parts.csv"',
            f'part=MB-0201 value=price_usd old={old_price} new=1.50 '
            'file="new parts.csv"',
            'part=RAM-0301 value=memory_type old=DDR5 new=- file="new parts.csv"'])

    def test_r00_import_logs_a_value_changed_by_staff(self):
        self.set_length('GPU-0401', 300)
        with self.new_log_lines() as lines:
            self.import_parts()
        self.assertEqual(lines, [
            'part=GPU-0401 value=length_mm old=300 new=348 file=data/parts.csv'])

    def test_r00_import_without_changes_logs_nothing(self):
        with self.new_log_lines() as lines:
            self.import_parts()
        self.assertEqual(lines, [])

    def test_r00_new_part_is_logged_once(self):
        def change(rows):
            rows['CPU-0999'] = {**rows['CPU-0101'], 'sku': 'CPU-0999'}
        self.assertEqual(self.import_changed(change), [
            'part=CPU-0999 result=created file="new parts.csv"'])

    def test_r00_failed_import_logs_nothing(self):
        def change(rows):
            rows['CPU-0101']['price_usd'] = '1.50'
            rows['PSU-0601']['category'] = 'cable'
        self.assertEqual(self.import_changed(change), [])
        self.assertIn('unknown category', str(self.error))


class ImportUnitTests(ChangedImportTestCase):
    def test_r03_supplier_list_in_inches_is_stored_in_millimetres(self):
        self.import_parts(SUPPLIER_LIST)
        for sku, length in (('CASE-0503', 406), ('CASE-0504', 430)):
            case = Product.objects.get(upc=sku)
            self.assertEqual(case.attr.max_gpu_length_mm, length, sku)

    def test_r03_inches_never_round_to_a_better_fit(self):
        def change(rows):
            for row in rows.values():
                row['unit'] = 'mm'
            # 13.7 in is 347.98 mm.
            rows['CASE-0501'].update(max_gpu_length_mm='13.7', unit='in')
            rows['GPU-0402'].update(length_mm='13.7', unit='in')
        self.assertCountEqual(self.import_changed(change), [
            'part=CASE-0501 value=max_gpu_length_mm old=338 new=347 '
            'file="new parts.csv"',
            'part=GPU-0402 value=length_mm old=272 new=348 file="new parts.csv"'])

    def test_r03_unknown_or_missing_unit_stops_the_import(self):
        for unit in ('cm', ''):
            with self.subTest(unit=unit):
                def change(rows):
                    for row in rows.values():
                        row['unit'] = 'mm'
                    rows['CPU-0101']['price_usd'] = '1.50'
                    rows['CASE-0503']['unit'] = unit
                self.assertEqual(self.import_changed(change), [])
                self.assertEqual(
                    str(self.error),
                    f'CASE-0503: max_gpu_length_mm has the unit {unit!r}, not mm or in')
                self.assert_price_is_unchanged()

    def test_r00_unknown_column_stops_the_import_and_is_named(self):
        def change(rows):
            rows['CPU-0101'].update(price_usd='1.50', colour='black')
        self.assertEqual(self.import_changed(change), [])
        self.assertEqual(
            str(self.error), 'Unknown column: colour. Nothing was imported.')
        self.assert_price_is_unchanged()

    def test_r00_value_without_a_heading_stops_the_import(self):
        def change(rows):
            rows['CPU-0101'].update({'price_usd': '1.50', '': 'black'})
        self.assertEqual(self.import_changed(change), [])
        self.assertEqual(
            str(self.error),
            'CPU-0101: a value has no column heading. Nothing was imported.')
        self.assert_price_is_unchanged()

    def assert_price_is_unchanged(self):
        price = StockRecord.objects.get(partner_sku='CPU-0101').price
        self.assertEqual(price, Decimal('194.00'))
