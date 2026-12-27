from html.parser import HTMLParser

from django.urls import reverse

from demoparts.tests.base import GOOD_BUILD, Product, ShopTestCase

PLACES = (
    'processor', 'motherboard', 'memory', 'graphics card', 'case', 'power supply')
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


class BuildPageTests(ShopTestCase):
    """Follows the links on the page, as a customer does."""

    def setUp(self):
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
        self.remove('MB-0202')
        self.assert_build('CPU-0101')
        self.assert_total('$194.00')
        self.assert_missing(
            'motherboard', 'memory', 'graphics card', 'case', 'power supply')
        self.choose('MB-0202')
        self.assert_build('CPU-0101', 'MB-0202')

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
