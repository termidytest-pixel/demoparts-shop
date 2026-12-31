import re
from decimal import Decimal
from html import unescape
from html.parser import HTMLParser
from unittest import mock

from django.urls import reverse
from oscar.core.loading import get_model

from demoparts.build.parts import get_total
from demoparts.compat import check_build
from demoparts.tests.base import (
    GOOD_BUILD, R01_TEXT, R02_TEXT, R03_TEXT, R04_TEXT, R05_TEXT, R17_TEXT,
    R27_SMALLEST_CASE_TEXT, R27_TEXT, R27_UNKNOWN_TEXT, Product, ShopTestCase, StockRecord)

PLACES = (
    'processor', 'motherboard', 'memory', 'graphics card', 'case', 'power supply')
START_TEXT = (
    'New to this? Start with the processor, then choose the other parts in any order. '
    'We tell you at once if two parts do not fit.')
REPLACE_TEXT = 'Your cart is not empty. This build will replace the parts in it.'
REFUSED = 'We cannot put this build in the cart: {}. Your cart has not changed.'
Basket = get_model('basket', 'Basket')
DRIVES_TEXT = 'We do not sell drives and coolers.'


class Links(HTMLParser):
    """Collects (address, class, text) of every link on a page."""

    def __init__(self, html):
        super().__init__()
        self.links, self.current = [], None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            attrs = dict(attrs)
            self.current = [attrs.get('href'), attrs.get('class') or '', '']

    def handle_data(self, data):
        if self.current:
            self.current[2] += data

    def handle_endtag(self, tag):
        if tag == 'a' and self.current:
            href, css, text = self.current
            self.links.append((href, css, ' '.join(text.split())))
            self.current = None


class PutForm(HTMLParser):
    """Reads the form with "Put the build in the cart"."""

    def __init__(self, html):
        super().__init__()
        self.action, self.data, self.disabled = None, {}, None
        self.inside = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'form':
            self.inside = attrs.get('class') == 'put'
            if self.inside:
                self.action = attrs['action']
        elif self.inside and tag == 'input':
            self.data[attrs['name']] = attrs['value']
        elif self.inside and tag == 'button':
            self.disabled = 'disabled' in attrs

    def handle_endtag(self, tag):
        if tag == 'form':
            self.inside = False


class TotalTests(ShopTestCase):
    """The total of a build, without the page (SHOP-80)."""

    def test_r00_total_of_good_build(self):
        prices = StockRecord.objects.filter(
            partner_sku__in=GOOD_BUILD).values_list('price', flat=True)
        self.assertEqual(len(prices), len(GOOD_BUILD))
        self.assertEqual(get_total(prices), Decimal('972.96'))

    def test_r00_total_of_no_parts(self):
        total = get_total([])
        self.assertIsInstance(total, Decimal)
        self.assertEqual(str(total), '0.00')


class BuildPageTests(ShopTestCase):
    """Follows the links on the page, as a customer does."""

    def setUp(self):
        super().setUp()
        self.go(reverse('build'))

    def go(self, address):
        self.page = self.client.get(address)
        self.assertEqual(self.page.status_code, 200)

    def links(self, css):
        links = Links(self.page.content.decode()).links
        return [(href, text) for href, link_css, text in links if link_css == css]

    def open(self, place):
        [href] = [
            href for href, text in self.links('place')
            if text.lower().startswith(place)]
        self.go(href)

    def choose(self, *skus):
        for sku in skus:
            product = Product.objects.get(upc=sku)
            self.open(product.product_class.slug.replace('-', ' '))
            [href] = [href for href, text in self.links('part') if sku in text]
            self.go(href)

    def remove(self, sku):
        name = Product.objects.get(upc=sku).get_title()
        self.assertContains(self.page, f'aria-label="Remove {name}"', count=1)
        kinds = [place['part'].sku for place in self.page.context['places']
                 if place['part']]
        self.go(self.links('remove')[kinds.index(sku)][0])

    def assert_build(self, *skus):
        """The chosen parts under "Your build", and nothing else."""
        texts = [text for _, text in self.links('place')]
        self.assertEqual(len(texts), len(PLACES))
        filled = [text for text in texts if 'Still missing' not in text]
        self.assertEqual(len(filled), len(skus))
        for sku in skus:
            self.assertEqual(sum(sku in text for text in filled), 1, sku)

    def assert_total(self, total):
        self.assertContains(self.page, f'<strong>Total: {total}</strong>', html=True)

    def assert_missing(self, *names):
        self.assertContains(
            self.page, f"<p>Still missing: {', '.join(names)}.</p>", html=True)

    def assert_problems(self, *texts, css='problem'):
        """Above the drawing are these texts in this style, and no other.

        The lists can show texts next to other parts (R-07).
        """
        self.assertCountEqual(self.shown_problems(), [(css, text) for text in texts])

    def assert_no_problems(self):
        self.assertEqual(self.shown_problems(), [])

    def shown_problems(self):
        """(class, text) of every text above the drawing."""
        above = self.page.content.decode().split('<div class="mat">')[0]
        # "everywhere" only says that a laptop shows the text here too (R-17).
        return [
            (css.removesuffix(' everywhere'), unescape(text)) for css, text
            in re.findall(r'<p class="(problem[^"]*)">(.*?)</p>', above, re.S)]

    def drawn_problems(self):
        """{spot: [(class, text), ...]} for the texts in the drawing (R-15)."""
        html = self.page.content.decode()
        drawn = {}
        for spot, texts in re.findall(
                r'<div(?: class="([^"]*)")?>((?:\s*<p class="note.*?</p>)+)', html, re.S):
            drawn[spot.removeprefix('notes ') or 'at-power-supply'] = [
                (css, unescape(text)) for css, text
                in re.findall(r'<p class="(note[^"]*)">(.*?)</p>', texts, re.S)]
        # Every text in the drawing is in one of the spots.
        self.assertEqual(html.count('<p class="note'), sum(map(len, drawn.values())))
        return drawn

    def assert_wrong(self, *names):
        """These places, and no others, are red under "Your build" and in the drawing."""
        html = self.page.content.decode()
        [places] = re.findall(r'<ul class="places">(.*?)</ul>', html, re.S)
        self.assertEqual(
            [name.lower() for name in re.findall(
                r'<b>([^<]*)</b>\s*<span class="bad">', places)], list(names))
        [drawing] = re.findall(r'<svg.*?</svg>', html, re.S)
        self.assertCountEqual(
            [name.lower() for name in re.findall(
                r'<a [^>]*class="[^"]*\bwrong\b.*?<text[^>]*>'
                r'(Processor|Motherboard|Memory|Graphics card|Case|Power supply)',
                drawing, re.S)], names)

    def listed(self):
        """{part number: (address, "Sold out" or '', [(class, text), ...])}"""
        [html] = re.findall(
            r'<ul class="parts">(.*?)</ul>', self.page.content.decode(), re.S)
        parts = {}
        for item in re.findall(r'<li>(.*?)</li>', html, re.S):
            [sku] = re.findall(r'<span class="no">(.*?)</span>', item)
            [(address, _, _)] = Links(item).links
            parts[sku] = (
                address,
                ''.join(re.findall(r'<span class="tag">(.*?)</span>', item)),
                [(css, unescape(text)) for css, text
                 in re.findall(r'<span class="(why[^"]*)">(.*?)</span>', item)])
        return parts

    def reasons(self):
        """{part number: [text, ...]} for the parts in the list with a text."""
        return {
            sku: [text for _, text in texts]
            for sku, (_, _, texts) in self.listed().items() if texts}

    def test_r01_to_r05_r27_good_build_has_no_warning(self):
        self.assert_no_problems()
        for sku in GOOD_BUILD:
            self.choose(sku)
            self.assert_no_problems()
        self.assert_build(*GOOD_BUILD)

    def test_r01_page_shows_processor_does_not_fit(self):
        self.choose('CPU-0101', 'MB-0202')
        self.assert_problems(R01_TEXT)

    def test_r02_page_shows_memory_does_not_fit(self):
        self.choose('RAM-0302', 'MB-0201')
        self.assert_problems(R02_TEXT)

    def test_r03_page_shows_graphics_card_does_not_fit(self):
        self.choose('GPU-0401', 'CASE-0501')
        self.assert_problems(R03_TEXT)

    def test_r03_limit_on_page(self):
        self.set_length('GPU-0401', 338)
        self.choose('GPU-0401', 'CASE-0501')
        self.assert_no_problems()
        self.set_length('GPU-0401', 339)
        self.choose('CASE-0501')
        self.assert_problems(R03_TEXT.replace('348 mm', '339 mm'))

    def test_r04_page_shows_power_supply_is_too_weak(self):
        self.choose('CPU-0102', 'GPU-0401', 'PSU-0601')
        self.assert_problems(R04_TEXT)

    def test_r04_limit_on_page(self):
        self.set_power('GPU-0401', 330)
        self.choose('CPU-0102', 'GPU-0401', 'PSU-0601')
        self.assert_no_problems()
        self.set_power('GPU-0401', 331)
        self.choose('PSU-0601')
        self.assert_problems(
            R04_TEXT.replace('360 W', '331 W').replace('530 W', '501 W')
            .replace('689 W', '652 W'))

    def test_r27_page_shows_motherboard_does_not_fit_case(self):
        self.choose('MB-0204', 'CASE-0501')
        self.assert_problems(R27_TEXT)

    def test_r27_limit_on_page(self):
        self.choose('MB-0206', 'CASE-0505')
        self.assert_no_problems()
        self.choose('MB-0201')
        self.assert_problems(R27_SMALLEST_CASE_TEXT)

    def test_r27_reasons_in_the_lists(self):
        self.choose('CASE-0501')
        self.open('motherboard')
        self.assertEqual(self.reasons(), {
            'MB-0204': [R27_TEXT],
            'MB-0205': [R27_TEXT.replace(
                'ASUS PRIME B850-PLUS WIFI', 'ASUS TUF GAMING B760-PLUS WIFI')],
        })
        self.go(reverse('build'))
        self.choose('MB-0204')
        self.open('case')
        self.assertEqual(set(self.reasons()), {'CASE-0501', 'CASE-0502', 'CASE-0505'})
        self.assertEqual(self.listed()['CASE-0501'][2], [('why', R27_TEXT)])

    def test_r27_unknown_sizes_on_page(self):
        self.clear_value('CASE-0503', 'fits_boards')
        self.choose('MB-0204')
        self.open('case')
        self.assert_no_problems()
        self.assertEqual(
            self.listed()['CASE-0503'][2], [('why unknown', R27_UNKNOWN_TEXT)])
        self.choose('CASE-0503')
        self.assert_problems(R27_UNKNOWN_TEXT, css='problem unknown')
        self.assertEqual(self.drawn_problems(), {
            'at-graphics-card': [('note unknown', R27_UNKNOWN_TEXT)]})
        self.assert_wrong()

    def test_r05_page_shows_what_we_cannot_check(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.choose('GPU-0401', 'CASE-0503')
        # Not the red style: it would look as if the order is stopped.
        self.assert_problems(R05_TEXT, css='problem unknown')
        self.click()
        self.assert_cart(GPU_0401=1, CASE_0503=1)

    def test_r05_other_problems_still_show_on_page(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.choose('GPU-0401', 'CASE-0503', 'CPU-0101', 'MB-0202')
        self.assertEqual(
            [problem.text for problem in self.page.context['fit_problems']],
            [R01_TEXT, R05_TEXT])
        self.assertContains(
            self.page, f'<p class="problem">{R01_TEXT}</p>', count=1, html=True)
        self.assertContains(
            self.page, f'<p class="problem unknown">{R05_TEXT}</p>', count=1, html=True)

    def test_r09_processor_and_memory_texts_show_together(self):
        self.choose('CPU-0103', 'MB-0203', 'RAM-0301')
        self.assert_problems(
            'The processor does not fit the motherboard: AMD Ryzen 5 7600 needs '
            'socket AM5, ASUS PRIME B760M-A D4-CSM has socket LGA1700.',
            'The memory does not fit the motherboard: Corsair VENGEANCE 16GB (2x8GB) '
            'DDR5 6000MT/s CL36 is DDR5, ASUS PRIME B760M-A D4-CSM takes DDR4.')
        self.choose('MB-0202')
        self.assert_build('CPU-0103', 'MB-0202', 'RAM-0301')
        self.assert_no_problems()

    def test_r07_motherboards_that_do_not_fit_have_the_reason(self):
        self.choose('CPU-0101')
        self.open('motherboard')
        self.assertEqual(
            list(self.listed()), [f'MB-020{number}' for number in range(1, 7)])
        board = 'ASUS PRIME B650M-A AX II'
        self.assertEqual(self.reasons(), {
            'MB-0202': [R01_TEXT],
            'MB-0204': [R01_TEXT.replace(board, 'ASUS PRIME B850-PLUS WIFI')],
            'MB-0206': [R01_TEXT.replace(board, 'ASUS ROG STRIX B850-I GAMING WIFI')],
        })
        self.assertEqual(self.listed()['MB-0202'][2], [('why', R01_TEXT)])
        self.assert_no_problems()

    def test_r07_part_that_does_not_fit_can_be_chosen(self):
        self.choose('CPU-0101', 'MB-0202')
        self.assert_build('CPU-0101', 'MB-0202')
        self.assert_problems(R01_TEXT)
        self.assertEqual(self.reasons()['MB-0202'], [R01_TEXT])
        self.click()
        self.assert_cart(CPU_0101=1, MB_0202=1)

    def test_r07_part_is_not_compared_with_the_one_it_replaces(self):
        self.choose('CPU-0101', 'MB-0202')
        self.assertNotIn('MB-0201', self.reasons())

    def test_r07_only_the_reasons_about_the_part_itself(self):
        self.choose('CPU-0101', 'MB-0202')
        self.open('graphics card')
        self.assert_problems(R01_TEXT)
        self.assertEqual(self.reasons(), {})

    def test_r07_reasons_of_other_rules_in_the_lists(self):
        self.choose('MB-0201')
        self.open('memory')
        self.assertEqual(set(self.reasons()), {'RAM-0302', 'RAM-0304'})
        self.assertEqual(self.reasons()['RAM-0302'], [R02_TEXT])
        self.choose('CPU-0102', 'GPU-0401')
        self.open('case')
        self.assertEqual(set(self.reasons()), {'CASE-0501', 'CASE-0505'})
        self.assertEqual(self.reasons()['CASE-0501'], [R03_TEXT])
        self.open('power supply')
        self.assertEqual(self.reasons(), {'PSU-0601': [R04_TEXT]})

    def test_r05_unknown_value_shows_next_to_the_part(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.open('case')
        self.assertEqual(self.reasons(), {})
        self.choose('GPU-0401')
        self.open('case')
        self.assert_no_problems()
        self.assertEqual(self.listed()['CASE-0503'][2], [('why unknown', R05_TEXT)])
        self.assertEqual(
            [sku for sku, texts in self.reasons().items() if R05_TEXT in texts],
            ['CASE-0503'])

    def test_r15_good_build_has_no_problem_in_the_drawing(self):
        self.choose(*GOOD_BUILD)
        self.assertContains(self.page, '<h1>Build your PC</h1>', html=True)
        self.assert_total('$972.96')
        self.assertEqual(self.drawn_problems(), {})
        self.assert_wrong()
        for mark in ('class="gap"', 'class="limit"', '<g transform'):
            self.assertNotContains(self.page, mark)

    def test_r15_processor_text_stands_in_the_drawing(self):
        self.sell_out('MB-0201')
        self.choose('CPU-0101', 'MB-0202', 'RAM-0301', 'CASE-0502')
        self.assert_problems(R01_TEXT)  # above the drawing, for a phone
        self.assertEqual(
            self.drawn_problems(), {'at-processor': [('note', R01_TEXT)]})
        self.assert_wrong('processor', 'motherboard')
        self.assertContains(self.page, 'class="gap"', count=1)
        self.assertContains(self.page, '<g transform', count=1)

    def test_r15_other_rules_stand_in_the_drawing(self):
        self.choose('RAM-0302', 'MB-0201')
        self.assertEqual(self.drawn_problems(), {'at-memory': [('note', R02_TEXT)]})
        self.assert_wrong('motherboard', 'memory')
        self.assertContains(self.page, 'class="gap"', count=2)

        self.go(reverse('build'))
        self.choose('GPU-0401', 'CASE-0501')
        self.assertEqual(
            self.drawn_problems(), {'at-graphics-card': [('note', R03_TEXT)]})
        self.assert_wrong('graphics card', 'case')
        # The card starts at 60, and the case takes up to 338 mm.
        self.assertContains(self.page, '<path class="limit" d="M398 282V376"/>')

        self.go(reverse('build'))
        self.choose('CPU-0102', 'GPU-0401', 'PSU-0601')
        self.assertEqual(
            self.drawn_problems(), {'at-power-supply': [('note', R04_TEXT)]})
        self.assert_wrong('processor', 'graphics card', 'power supply')

    def test_r15_motherboard_text_stands_in_the_drawing(self):
        self.choose('MB-0204', 'CASE-0501')
        self.assertEqual(
            self.drawn_problems(), {'at-motherboard': [('note', R27_TEXT)]})
        self.assert_wrong('motherboard', 'case')

    def test_r15_unknown_value_is_in_the_drawing_and_not_red(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.choose('GPU-0401', 'CASE-0503')
        self.assert_problems(R05_TEXT, css='problem unknown')
        self.assertEqual(
            self.drawn_problems(), {'at-graphics-card': [('note unknown', R05_TEXT)]})
        self.assert_wrong()

    def test_r15_texts_at_the_same_spot_both_show(self):
        self.clear_value('CPU-0101', 'power_w')
        self.choose('CPU-0101', 'MB-0202', 'GPU-0402', 'PSU-0601')
        self.assertEqual(self.drawn_problems(), {'at-processor': [
            ('note', R01_TEXT),
            ('note unknown', 'We cannot check this: we do not know the power draw '
                             'of Intel Core i5-12400F processor.')]})
        self.assert_wrong('processor', 'motherboard')

    def test_r15_broken_check_is_not_in_the_drawing(self):
        with self.broken_check():
            self.choose('CPU-0101', 'MB-0202')
        self.assertContains(
            self.page, f'<p class="problem everywhere">{R17_TEXT}</p>', count=1, html=True)
        self.assertEqual(self.drawn_problems(), {})
        self.assert_wrong()

    def sell_out(self, sku):
        StockRecord.objects.filter(partner_sku=sku).update(num_in_stock=0)

    def test_r16_sold_out_part_cannot_be_chosen(self):
        self.sell_out('MB-0201')
        self.open('motherboard')
        parts = self.listed()
        self.assertEqual(len(parts), 6)
        self.assertEqual(parts.pop('MB-0201'), (None, 'Sold out', []))
        for sku, (address, sold_out, _) in parts.items():
            self.assertIn(sku, address)
            self.assertEqual(sold_out, '')

    def test_r16_sold_out_part_that_does_not_fit_has_both_texts(self):
        self.sell_out('MB-0201')
        self.choose('CPU-0103')
        self.open('motherboard')
        self.assertEqual(self.listed()['MB-0201'], (None, 'Sold out', [(
            'why',
            'The processor does not fit the motherboard: AMD Ryzen 5 7600 needs '
            'socket AM5, ASUS PRIME B760M-A AX has socket LGA1700.')]))

    def test_r16_part_sold_out_after_the_choice_stays_in_the_build(self):
        self.choose('MB-0201')
        self.sell_out('MB-0201')
        self.open('motherboard')
        self.assert_build('MB-0201')
        self.assertEqual(self.listed()['MB-0201'], (None, 'Sold out', []))

    def test_r00_empty_places_are_on_the_page(self):
        """The places for R-30, R-31 and R-32 (SHOP-80)."""
        self.choose(*GOOD_BUILD)
        folder = 'oscar/build/partials/'
        self.assertTemplateUsed(self.page, folder + 'saved_builds.html')
        self.assertTemplateUsed(self.page, folder + 'discount.html')
        # Once for each chosen part, then once for each part in the open list.
        parts = [
            context['part'].sku for template, context
            in zip(self.page.templates, self.page.context, strict=True)
            if template.name == folder + 'last_item.html']
        self.assertEqual(parts, [*GOOD_BUILD, *self.listed()])

    def test_r06_total_changes_with_every_part(self):
        self.assert_total('$0.00')
        self.choose('CASE-0502', 'CPU-0101')
        self.assert_total('$253.99')
        self.choose('MB-0201', 'RAM-0301', 'GPU-0402', 'PSU-0601')
        self.assert_build(*GOOD_BUILD)
        self.assert_total('$972.96')
        self.choose('GPU-0401')
        self.assert_total('$2,823.95')
        self.assertContains(self.page, '$2,099.99')
        self.choose('GPU-0402')
        self.assert_total('$972.96')

    def test_r06_second_part_of_a_kind_takes_the_place(self):
        self.choose('CPU-0101', 'CPU-0103')
        self.assert_build('CPU-0103')
        self.assert_total('$229.00')

    def test_r06_remove_empties_the_place(self):
        self.choose('CPU-0101', 'MB-0202')
        self.assert_build('CPU-0101', 'MB-0202')
        self.assert_problems(R01_TEXT)
        self.remove('MB-0202')
        self.assert_build('CPU-0101')
        self.assert_no_problems()
        self.assert_total('$194.00')
        self.assert_missing(
            'motherboard', 'memory', 'graphics card', 'case', 'power supply')
        self.choose('MB-0202')
        self.assert_build('CPU-0101', 'MB-0202')
        self.assert_problems(R01_TEXT)

    def test_r06_page_without_parts_says_where_to_start(self):
        self.assert_build()
        self.assertContains(self.page, START_TEXT, count=1)
        html = self.page.content.decode()
        self.assertLess(html.index('<h1>Build your PC</h1>'), html.index(START_TEXT))
        self.assertLess(html.index(START_TEXT), html.index('<div class="mat">'))

    def test_r06_first_part_takes_away_where_to_start(self):
        self.choose('CASE-0502')
        self.assert_build('CASE-0502')
        self.assertNotContains(self.page, 'New to this?')
        self.remove('CASE-0502')
        self.assert_build()
        self.assertContains(self.page, START_TEXT, count=1)

    def test_r06_start_over_empties_the_build_and_keeps_the_cart(self):
        self.add('CPU-0103')
        self.go(reverse('build'))
        self.choose('CPU-0101', 'MB-0202')
        self.assert_build('CPU-0101', 'MB-0202')
        [(href, text)] = self.links('start-over')
        self.assertEqual(text, 'Start over')
        self.go(href)
        self.assert_build()
        self.assert_missing(*PLACES)
        self.assert_no_problems()
        self.assert_total('$0.00')
        self.assertContains(self.page, START_TEXT, count=1)
        self.assertNotContains(self.page, 'Start over')
        self.assert_cart(CPU_0103=1)

    def test_r06_start_over_stands_under_the_title_from_the_first_part(self):
        self.assertNotContains(self.page, 'Start over')
        for skus in (['CASE-0502'], GOOD_BUILD):
            with self.subTest(skus=skus):
                self.choose(*skus)
                self.assertContains(self.page, 'Start over', count=1)
                html = self.page.content.decode()
                self.assertLess(
                    html.index('<h1>Build your PC</h1>'), html.index('Start over'))
                self.assertLess(html.index('Start over'), html.index('<div class="mat">'))

    def test_r06_part_numbers_in_lists_and_your_build(self):
        listed = []
        for place in PLACES:
            self.open(place)
            listed += [text for _, text in self.links('part')]
        skus = list(Product.objects.order_by('upc').values_list('upc', flat=True))
        self.assertEqual(len(listed), len(skus))
        for sku in skus:
            self.assertEqual(sum(sku in text for text in listed), 1, sku)
        self.choose(*GOOD_BUILD)
        self.assert_build(*GOOD_BUILD)

    def test_r06_renamed_kind_keeps_its_place(self):
        self.rename_kind('Motherboard', 'Mainboard')
        self.go(reverse('build'))
        self.assert_missing(*PLACES)
        self.choose('MB-0202')
        self.assert_build('MB-0202')

    def test_r06_unknown_or_misplaced_part_is_ignored(self):
        self.go(reverse('build') + '?processor=NO-SUCH&memory=MB-0201&place=nowhere')
        self.assert_build()
        self.assert_total('$0.00')

    def test_r06_part_without_a_price_or_a_value(self):
        self.clear_value('GPU-0401', 'length_mm')
        Product.objects.get(upc='GPU-0402').stockrecords.all().delete()
        self.open('graphics card')
        listed = ' '.join(text for _, text in self.links('part'))
        self.assertNotIn('GPU-0402', listed)
        self.choose('GPU-0401')
        self.assert_build('GPU-0401')
        self.assertNotContains(self.page, 'None')

    def test_r06_menu_link_opens_build_page(self):
        product = Product.objects.get(upc='CPU-0101')
        for address in (product.get_absolute_url(), reverse('basket:summary')):
            with self.subTest(address=address):
                self.go(address)
                [href] = [href for href, text in self.links('nav-link')
                          if text == 'Build your PC']
                self.go(href)
                self.assertContains(self.page, '<title>Build your PC</title>', html=True)

    def test_r08_missing_parts_are_named_in_order(self):
        self.assert_missing(*PLACES)
        self.assertContains(self.page, DRIVES_TEXT, count=1)
        self.choose('RAM-0301', 'CPU-0101', 'MB-0201')
        self.assert_missing('graphics card', 'case', 'power supply')
        self.assertContains(self.page, DRIVES_TEXT, count=1)

    def test_r08_full_build_misses_nothing(self):
        self.choose(*GOOD_BUILD)
        self.assertNotContains(self.page, 'Still missing')
        self.assertContains(self.page, DRIVES_TEXT, count=1)

    def put_form(self):
        self.assertContains(self.page, 'Put the build in the cart</button>', count=1)
        return PutForm(self.page.content.decode())

    def click(self):
        """Click "Put the build in the cart"."""
        form = self.put_form()
        self.assertFalse(form.disabled)
        self.page = self.client.post(form.action, form.data, follow=True)

    def assert_cart(self, **quantities):
        """The cart has these parts: CPU_0101=1 stands for one of CPU-0101."""
        lines = {
            form.instance.product.upc: form.instance.quantity
            for form in self.cart().context['formset'].forms}
        self.assertEqual(
            lines, {sku.replace('_', '-'): n for sku, n in quantities.items()})

    def assert_good_build_in_cart(self):
        self.assertRedirects(self.page, reverse('basket:summary'))
        self.assert_cart(**{sku.replace('-', '_'): 1 for sku in GOOD_BUILD})
        self.assertEqual(self.page.context['fit_problems'], [])

    def test_r06_click_puts_the_build_in_the_cart(self):
        self.choose('CASE-0502', 'CPU-0101', 'MB-0201', 'RAM-0301', 'GPU-0402',
                    'PSU-0601')
        self.assertNotContains(self.page, REPLACE_TEXT)
        self.click()
        self.assert_good_build_in_cart()

    def test_r06_click_replaces_the_cart_as_guest(self):
        self.assert_click_replaces_the_cart()

    def test_r06_click_replaces_the_cart_signed_in(self):
        self.sign_in()
        self.assert_click_replaces_the_cart()

    def assert_click_replaces_the_cart(self):
        self.add('CPU-0103', 'CPU-0101', 'CPU-0101')
        self.assert_cart(CPU_0103=1, CPU_0101=2)
        self.choose(*GOOD_BUILD)
        self.assertContains(self.page, REPLACE_TEXT, count=1)
        self.click()
        self.assert_good_build_in_cart()

    def test_r06_page_says_that_the_cart_will_be_replaced(self):
        self.assertNotContains(self.page, REPLACE_TEXT)
        self.add('CPU-0103')
        self.go(reverse('build'))
        self.assertContains(self.page, REPLACE_TEXT, count=1)
        self.remove_from_cart('CPU-0103')
        self.go(reverse('build'))
        self.assertNotContains(self.page, REPLACE_TEXT)

    def remove_from_cart(self, sku):
        super().remove(sku)  # remove() of this class is for the build page

    def test_r06_button_needs_a_part(self):
        self.add('CPU-0103')
        self.go(reverse('build'))
        self.assertTrue(self.put_form().disabled)
        self.choose('CPU-0101')
        self.assertFalse(self.put_form().disabled)
        self.remove('CPU-0101')
        self.assertTrue(self.put_form().disabled)
        self.assert_cart(CPU_0103=1)

    def test_r06_click_without_parts_keeps_the_cart(self):
        self.add('CPU-0103')
        response = self.client.post(reverse('basket:put-build'))
        self.assertRedirects(response, reverse('build') + '?place=processor')
        self.assert_cart(CPU_0103=1)

    def test_r06_failed_click_keeps_the_old_cart(self):
        self.add('CPU-0103')
        self.choose(*GOOD_BUILD)
        form, add_product, added = self.put_form(), Basket.add_product, []

        def fail_on_third(basket, product, *args, **kwargs):
            if len(added) == 2:
                raise RuntimeError('broken on purpose')
            added.append(product)
            return add_product(basket, product, *args, **kwargs)

        with mock.patch.object(Basket, 'add_product', fail_on_third):
            with self.assertRaisesMessage(RuntimeError, 'broken on purpose'):
                self.client.post(form.action, form.data)
        self.assertEqual(len(added), 2)
        self.assert_cart(CPU_0103=1)

    def test_r06_sold_out_part_keeps_the_old_cart(self):
        self.add('CPU-0103')
        self.choose('CPU-0101', 'MB-0201')
        address = self.page.request['PATH_INFO'], self.page.request['QUERY_STRING']
        StockRecord.objects.filter(partner_sku='MB-0201').update(num_in_stock=0)
        self.click()
        self.assertRedirects(self.page, '?'.join(address))
        self.assertContains(
            self.page, REFUSED.format('ASUS PRIME B760M-A AX is sold out'), count=1)
        self.assert_build('CPU-0101', 'MB-0201')
        self.assert_cart(CPU_0103=1)

    def test_r06_part_no_longer_sold_keeps_the_old_cart(self):
        self.add('CPU-0103')
        self.choose('CPU-0101', 'MB-0201')
        Product.objects.filter(upc='MB-0201').update(is_public=False)
        self.click()
        self.assertContains(
            self.page, REFUSED.format('we no longer sell one of the parts'), count=1)
        self.assert_build('CPU-0101')
        self.assert_cart(CPU_0103=1)

    def test_r10_build_that_does_not_fit_goes_in_the_cart(self):
        self.choose('CPU-0101', 'MB-0202')
        self.click()
        self.assertContains(self.page, R01_TEXT, count=1)
        self.assert_cart(CPU_0101=1, MB_0202=1)

    def assert_only_r17(self):
        """The text of R-17 is on the page once, and no other fit text."""
        self.assert_problems(R17_TEXT)
        self.assertContains(self.page, R17_TEXT, count=1)
        self.assertEqual(self.reasons(), {})

    def test_r17_good_build_with_broken_check(self):
        with self.broken_check():
            self.choose(*GOOD_BUILD)
            self.assert_only_r17()
            self.assert_total('$972.96')
            self.click()
            self.assertContains(self.page, R17_TEXT, count=1)
        self.assertRedirects(self.page, reverse('basket:summary'))
        self.assert_cart(**{sku.replace('-', '_'): 1 for sku in GOOD_BUILD})

    def test_r17_text_takes_the_place_of_r27(self):
        with self.broken_check():
            self.choose('MB-0204', 'CASE-0501')
            self.assert_only_r17()
        self.choose('CASE-0501')
        self.assert_problems(R27_TEXT)

    def test_r17_parts_can_be_chosen_and_removed(self):
        with self.broken_check() as log:
            self.choose('CPU-0101', 'MB-0202')
            self.assert_build('CPU-0101', 'MB-0202')
            self.assert_only_r17()
            self.remove('MB-0202')
            self.assert_build('CPU-0101')
            log.output.clear()
            self.open('motherboard')
            self.assert_only_r17()
            self.assertEqual(len(log.output), 1)  # not one for each part in the list
        self.open('motherboard')
        self.assert_no_problems()
        self.assertIn('MB-0202', self.reasons())

    def test_r17_check_that_breaks_only_in_the_list(self):
        def break_on_mb_0204(parts):
            if any(part.name == name for part in parts):
                raise RuntimeError('broken on purpose')
            return check_build(parts)

        name = Product.objects.get(upc='MB-0204').get_title()
        self.choose('CPU-0101', 'RAM-0301')
        with self.broken_check(side_effect=break_on_mb_0204):
            self.open('motherboard')
            self.assert_only_r17()

    def test_r17_sold_out_still_shows(self):
        self.sell_out('MB-0201')
        self.choose('CPU-0103')
        with self.broken_check():
            self.open('motherboard')
            self.assert_only_r17()
        self.assertEqual(self.listed()['MB-0201'], (None, 'Sold out', []))

    def assert_fit_line(self, text):
        """Between the heading of the open place and its parts is only this text."""
        html = self.page.content.decode()
        [between] = re.findall(
            r'<span id="parts"></span>\s*<h2>[^<]*</h2>(.*?)<ul class="parts">', html, re.S)
        self.assertEqual(re.sub(r'<[^>]*>', '', between).strip(), text)
        self.assertEqual(html.count('Fit your build'), 1 if text else 0)

    def test_r40_no_line_without_a_part_in_another_place(self):
        self.assert_fit_line('')
        self.choose('MB-0201')
        self.open('motherboard')
        self.assert_fit_line('')
        self.go(reverse('build'))
        self.choose('CPU-0101')
        self.open('processor')
        self.assert_fit_line('')

    def test_r40_line_says_how_many_motherboards_fit(self):
        self.choose('CPU-0101')
        self.open('motherboard')
        self.assert_fit_line('Fit your build: 3 of 6.')

    def test_r40_sold_out_part_counts(self):
        self.sell_out('MB-0201')
        self.choose('CPU-0101')
        self.open('motherboard')
        self.assertEqual(self.listed()['MB-0201'], (None, 'Sold out', []))
        self.assert_fit_line('Fit your build: 3 of 6.')

    def test_r40_part_we_cannot_check_does_not_count(self):
        self.choose('GPU-0401')
        self.open('case')
        self.assert_fit_line('Fit your build: 3 of 5.')
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.open('case')
        self.assert_fit_line('Fit your build: 2 of 5.')

    def test_r40_no_line_when_the_check_is_broken(self):
        def break_on_mb_0204(parts):
            if any(part.name == name for part in parts):
                raise RuntimeError('broken on purpose')
            return check_build(parts)

        name = Product.objects.get(upc='MB-0204').get_title()
        self.choose('CPU-0101')
        with self.broken_check():
            self.open('motherboard')
            self.assert_only_r17()
            self.assert_fit_line('')
        self.open('processor')
        with self.broken_check(side_effect=break_on_mb_0204):
            self.open('motherboard')
            self.assert_only_r17()
            self.assert_fit_line('')
