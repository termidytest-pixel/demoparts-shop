import csv
import shlex
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse

from demoparts.tests.base import (
    Category, Product, ProductClass, ShopTestCase, StockRecord)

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


class ImportGapTests(ShopTestCase):
    """A list without a value that the fit checks compare is refused (R-05)."""

    def import_changed_list(self, *changes):
        """Import a copy of the real list with these (part, column, value) changes."""
        with (settings.BASE_DIR / 'data' / 'parts.csv').open(
                newline='', encoding='utf-8-sig') as f:
            rows = {row['sku']: row for row in csv.DictReader(f)}
        for sku, column, value in changes:
            self.assertIn(column, rows[sku])
            rows[sku][column] = value
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'parts.csv'
            with path.open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(rows['CPU-0101']))
                writer.writeheader()
                writer.writerows(rows.values())
            call_command('import_parts', path, verbosity=0, stdout=StringIO())

    def test_r05_import_refuses_a_list_with_a_gap(self):
        for sku, column, words in (
                ('CPU-0101', 'socket', 'socket'),
                ('CPU-0101', 'power_w', 'power draw'),
                ('MB-0202', 'socket', 'socket'),
                ('MB-0202', 'memory_type', 'memory type'),
                ('RAM-0301', 'memory_type', 'memory type'),
                ('GPU-0401', 'length_mm', 'length'),
                ('GPU-0401', 'power_w', 'power draw'),
                ('CASE-0503', 'max_gpu_length_mm', 'maximum graphics card length'),
                ('PSU-0601', 'power_w', 'power output')):
            for empty in ('', ' '):
                with self.subTest(sku=sku, column=column, empty=empty):
                    with self.assertRaises(CommandError) as caught:
                        self.import_changed_list((sku, column, empty))
                    self.assertIn(f'{sku}: {words}', str(caught.exception).splitlines())

    def test_r05_import_refuses_a_list_without_sizes(self):
        """The two values of R-27, which came in at the same time as this check."""
        with self.assertRaises(CommandError) as caught:
            self.import_changed_list(('MB-0204', 'form_factor', ''), ('CASE-0501', 'fits_boards', ''))
        self.assertEqual(
            str(caught.exception).splitlines()[1:], ['MB-0204: size', 'CASE-0501: motherboard sizes'])

    def test_r05_import_names_every_gap_and_changes_nothing(self):
        with self.assertRaises(CommandError) as caught:
            self.import_changed_list(
                ('CPU-0101', 'price_usd', '1.00'),
                ('MB-0202', 'socket', ''),
                ('CASE-0503', 'max_gpu_length_mm', ''))
        self.assertEqual(str(caught.exception).splitlines()[1:], [
            'MB-0202: socket', 'CASE-0503: maximum graphics card length'])
        self.assertEqual(
            StockRecord.objects.get(partner_sku='CPU-0101').price, Decimal('194.00'))
        self.assertEqual(Product.objects.get(upc='MB-0202').attr.socket, 'AM5')
        self.assertEqual(Product.objects.get(upc='CASE-0503').attr.max_gpu_length_mm, 410)

    def test_r05_list_of_the_release_has_no_gap(self):
        """The other tests import the default list; build.sh can name another one."""
        commands = [
            shlex.split(line, comments=True)
            for line in (settings.BASE_DIR / 'build.sh').read_text().splitlines()
            if 'manage.py import_parts' in line]
        self.assertEqual(len(commands), 1, commands)
        python, manage, command, *arguments = commands[0]
        self.assertEqual([python, manage, command], ['python', 'manage.py', 'import_parts'])
        # build.sh runs in the folder of the project.
        paths = [settings.BASE_DIR / argument for argument in arguments]
        call_command(command, *paths, verbosity=0, stdout=StringIO())
        self.assertEqual(Product.objects.get(upc='MB-0202').attr.socket, 'AM5')
