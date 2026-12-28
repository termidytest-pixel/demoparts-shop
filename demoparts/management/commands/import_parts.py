"""Load data/parts.csv into the Oscar catalogue.

Safe to run again: products are matched by SKU and updated in place. Stock is
set only when a part is first created, so a re-run does not undo sales.
A list without a value that the fit checks need is refused before anything is
saved (R-05). The search index is updated at the end.
"""
import csv
import re
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from oscar.core.loading import get_model
from oscar.core.utils import slugify

from demoparts.compat import (
    CASE, COMPARED_VALUES, GRAPHICS_CARD, MEMORY, MOTHERBOARD, POWER_SUPPLY,
    PROCESSOR)

Category = get_model('catalogue', 'Category')
Partner = get_model('partner', 'Partner')
StockRecord = get_model('partner', 'StockRecord')
Product = get_model('catalogue', 'Product')
ProductAttribute = get_model('catalogue', 'ProductAttribute')
ProductCategory = get_model('catalogue', 'ProductCategory')
ProductClass = get_model('catalogue', 'ProductClass')

INITIAL_STOCK = 50

MAKER = ('maker', 'Maker', 'text')
SOCKET = ('socket', 'Socket', 'text')
MEMORY_TYPE = ('memory_type', 'Memory type', 'text')
FORM_FACTOR = ('form_factor', 'Form factor', 'text')
LENGTH = ('length_mm', 'Length (mm)', 'integer')

# CSV category -> (slug of the product type, its first name, first name of the
# shop category, attributes). The fit module knows a type by its slug, and the
# import knows a shop category by its code, which is the same word. Staff can
# change both names.
# An attribute is (CSV column and attribute code, label, type).
CATEGORIES = {
    'processor': (PROCESSOR, 'Processor', 'Processors', [
        MAKER, SOCKET, ('power_w', 'Power draw (W)', 'integer')]),
    'motherboard': (MOTHERBOARD, 'Motherboard', 'Motherboards', [
        MAKER, SOCKET, MEMORY_TYPE, FORM_FACTOR]),
    'memory': (MEMORY, 'Memory', 'Memory', [MAKER, MEMORY_TYPE]),
    'graphics card': (GRAPHICS_CARD, 'Graphics card', 'Graphics cards', [
        MAKER, LENGTH, ('power_w', 'Power draw (W)', 'integer')]),
    'case': (CASE, 'Case', 'Cases', [
        MAKER, FORM_FACTOR, ('fits_boards', 'Fits motherboards', 'text'),
        ('max_gpu_length_mm', 'Max graphics card length (mm)', 'integer')]),
    'power supply': (POWER_SUPPLY, 'Power supply', 'Power supplies', [
        MAKER, FORM_FACTOR, LENGTH,
        ('power_w', 'Power output (W)', 'integer')]),
}
TECHNICAL_COLUMNS = (
    'socket', 'memory_type', 'length_mm', 'max_gpu_length_mm', 'power_w',
    'form_factor', 'fits_boards',
)


def full_name(maker, name):
    """Put the maker in front of the name, unless the name already has it."""
    if re.search(rf'\b{re.escape(maker)}\b', name, re.IGNORECASE):
        return name
    return f'{maker} {name}'


def categories_without_code(name):
    """Categories that look like the one with this first name, the oldest first.

    After a rename the slug usually still comes from the first name.
    """
    return Category.objects.filter(
        Q(slug=slugify(name)) | Q(name=name), code=None).order_by('pk')


def get_category(code, name):
    """Find a shop category by its code, whatever name staff gave it."""
    category = Category.objects.filter(code=code).first()
    if category is None:
        # A shop from before the codes: the oldest one is the original.
        category = categories_without_code(name).first()
        if category is None:
            return Category.add_root(name=name, code=code)
        category.code = code
        category.save()
    return category


def find_gaps(rows):
    """Name each value that a fit check needs and the list does not have (R-05).

    Without it the check cannot stop an order, so such a list must not open a shop.
    """
    gaps = []
    for row in rows:
        if row['category'] not in CATEGORIES:
            continue  # load() refuses it
        kind = CATEGORIES[row['category']][0]
        for compared in COMPARED_VALUES:
            for compared_kind, column, words in compared:
                if compared_kind == kind and not (row[column] or '').strip():
                    gaps.append(f"{row['sku']}: {words}")
    return gaps


class Command(BaseCommand):
    help = 'Load the parts in data/parts.csv into the catalogue.'

    def add_arguments(self, parser):
        parser.add_argument(
            'path', nargs='?', type=Path,
            default=settings.BASE_DIR / 'data' / 'parts.csv')

    def handle(self, *args, path, **options):
        with path.open(newline='', encoding='utf-8-sig') as f:
            rows = list(csv.DictReader(f))

        gaps = find_gaps(rows)
        if gaps:
            raise CommandError('\n'.join([
                f'Nothing was imported: {path} does not have these values, and '
                'the fit checks need them.', *gaps]))

        created_count = 0
        with transaction.atomic():
            partner, _ = Partner.objects.update_or_create(
                code='demoparts', defaults={'name': 'DemoParts'})
            for row in rows:
                created_count += self.load(row, partner)

        # Saving a product indexes it before its category and price are saved,
        # so index the products again now that everything is in place.
        call_command('update_index', verbosity=0)
        self.report_second_categories()
        self.stdout.write(self.style.SUCCESS(
            f'{len(rows)} parts read: {created_count} created, '
            f'{len(rows) - created_count} updated.'))

    def report_second_categories(self):
        """Name the copies that older imports made after a rename.

        Staff may use such a category by now, so the import does not delete it.
        """
        for code, _, name, _ in CATEGORIES.values():
            category = Category.objects.filter(code=code).first()
            if category is None:
                continue  # no part of this category was imported yet
            for second in categories_without_code(name):
                self.stdout.write(self.style.WARNING(
                    f'Category "{second.name}" looks like a copy of '
                    f'"{category.name}". If you do not need it, delete it on '
                    'the staff pages.'))

    def load(self, row, partner):
        sku = row['sku']
        if row['category'] not in CATEGORIES:
            raise CommandError(f"{sku}: unknown category {row['category']!r}")
        type_slug, type_name, category_name, attributes = CATEGORIES[row['category']]

        # Never drop a technical value silently.
        known = {code for code, _, _ in attributes}
        for column in TECHNICAL_COLUMNS:
            if row[column] and column not in known:
                raise CommandError(
                    f"{sku}: {column} is not set up for {row['category']}")

        product_class, _ = ProductClass.objects.get_or_create(
            slug=type_slug, defaults={'name': type_name})
        for code, label, kind in attributes:
            ProductAttribute.objects.update_or_create(
                product_class=product_class, code=code,
                defaults={'name': label, 'type': kind})

        product = Product.objects.filter(upc=sku).first()
        created = product is None
        if created:
            product = Product(upc=sku)
        product.product_class = product_class
        title = full_name(row['maker'], row['product_name'])
        if product.title != title:
            product.title = title
            product.slug = ''  # Oscar builds a new one from the title
        for code, _, kind in attributes:
            value = row[code] or None
            if value and kind == 'integer':
                value = int(value)
            setattr(product.attr, code, value)
        product.full_clean(exclude=['slug'])
        product.save()

        ProductCategory.objects.get_or_create(
            product=product, category=get_category(type_slug, category_name))

        stock, new_stock = StockRecord.objects.get_or_create(
            partner=partner, partner_sku=sku,
            defaults={
                'product': product,
                'price_currency': 'USD',
                'price': Decimal(row['price_usd']),
                'num_in_stock': INITIAL_STOCK,
            })
        if not new_stock:
            stock.price = Decimal(row['price_usd'])
            stock.save()
        return created
