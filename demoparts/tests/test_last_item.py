"""R-32: "Only 1 left" stands next to the last piece of a part."""
import re

from django.test import Client
from django.urls import reverse

from demoparts.tests.base import (
    GOOD_BUILD, Category, Order, Product, ProductClass, ShopTestCase, StockRecord)

TEXT = 'Only 1 left'
BOARD = 'MB-0201'


class LastItemTests(ShopTestCase):
    def set_stock(self, number):
        StockRecord.objects.filter(partner_sku=BOARD).update(num_in_stock=number)

    def items(self, css, browser=None, **build):
        """{part number: HTML} for one of the two lists of the build page."""
        page = (browser or self.client).get(
            reverse('build'), {'place': 'motherboard', **build})
        [html] = re.findall(
            rf'<ul class="{css}">(.*?)</ul>', page.content.decode(), re.S)
        return {
            sku: item for item in re.findall(r'<li\b.*?</li>', html, re.S)
            for sku in re.findall(r'<span class="no">(.*?)</span>', item)}

    def product_page(self):
        return self.client.get(Product.objects.get(upc=BOARD).get_absolute_url())

    def category_items(self):
        """{product name: HTML} for the motherboards on their category page."""
        page = self.client.get(
            Category.objects.get(code='motherboard').get_absolute_url())
        items = re.findall(
            r'<article class="product_pod">.*?</article>', page.content.decode(), re.S)
        names = Product.objects.filter(
            product_class__slug='motherboard').values_list('title', flat=True)
        found = {
            name: item for item in items for name in names if f'>{name}</a>' in item}
        self.assertEqual(len(found), 6)
        return found

    def assert_only_board_has_text(self, items, key=BOARD):
        self.assertIn(key, items)
        self.assertEqual([name for name, html in items.items() if TEXT in html], [key])

    def assert_text_everywhere(self):
        build = {
            Product.objects.get(upc=sku).product_class.slug: sku for sku in GOOD_BUILD}
        self.assert_only_board_has_text(self.items('parts', **build))
        chosen = self.items('places', **build)
        self.assertCountEqual(chosen, GOOD_BUILD)
        self.assert_only_board_has_text(chosen)
        self.assertContains(self.product_page(), TEXT, count=1)
        self.assert_only_board_has_text(
            self.category_items(), Product.objects.get(upc=BOARD).title)

    def assert_text_nowhere(self):
        for css in ('parts', 'places'):
            items = self.items(css, motherboard=BOARD)
            self.assertIn(BOARD, items)
            self.assertNotIn(TEXT, ''.join(items.values()))
        self.assertNotContains(self.product_page(), TEXT)
        self.assertNotIn(TEXT, ''.join(self.category_items().values()))

    def test_r32_last_piece_on_build_page(self):
        self.set_stock(1)
        self.assert_only_board_has_text(self.items('parts'))
        chosen = self.items('places', motherboard=BOARD, processor='CPU-0101')
        self.assertCountEqual(chosen, ['CPU-0101', BOARD])
        self.assert_only_board_has_text(chosen)

    def test_r32_last_piece_on_product_page(self):
        self.set_stock(1)
        self.assertContains(self.product_page(), TEXT, count=1)

    def test_r32_last_piece_on_category_page(self):
        self.set_stock(1)
        self.assert_only_board_has_text(
            self.category_items(), Product.objects.get(upc=BOARD).title)

    def test_r32_two_pieces_have_no_text(self):
        self.set_stock(2)
        self.assert_text_nowhere()

    def test_r32_sold_out_part_says_only_sold_out(self):
        self.set_stock(0)
        self.assert_text_nowhere()
        self.assertIn('Sold out', self.items('parts')[BOARD])

    def test_r32_last_piece_that_does_not_fit_has_both_texts(self):
        self.set_stock(1)
        item = self.items('parts', processor='CPU-0103')[BOARD]
        self.assertIn(TEXT, item)
        self.assertIn(
            'The processor does not fit the motherboard: AMD Ryzen 5 7600 needs '
            'socket AM5, ASUS PRIME B760M-A AX has socket LGA1700.', item)
        self.assertNotIn('Sold out', item)
        [address] = re.findall(r'href="([^"]*)"', item)
        page = self.client.get(address.replace('&amp;', '&'))
        [chosen] = [place['part'].sku for place in page.context['places']
                    if place['kind'] == 'motherboard']
        self.assertEqual(chosen, BOARD)

    def test_r32_choosing_does_not_reserve(self):
        self.set_stock(1)
        self.items('places', motherboard=BOARD)
        self.put_build(BOARD)
        self.assertEqual(self.cart_skus(), [BOARD])
        item = self.items('parts', browser=Client())[BOARD]
        self.assertIn(TEXT, item)
        self.assertIn('href=', item)

    def test_r32_part_without_tracked_stock_has_no_text(self):
        self.set_stock(1)
        ProductClass.objects.filter(slug='motherboard').update(track_stock=False)
        self.assert_text_nowhere()

    def order_one_of_two(self, guest):
        self.set_stock(2)
        self.assert_text_nowhere()
        self.put_build(*GOOD_BUILD)
        self.open_checkout(guest)
        self.place_order()
        self.assertEqual(Order.objects.count(), 1)
        # The piece is only allocated: the number in stock is still 2.
        self.assertEqual(StockRecord.objects.get(partner_sku=BOARD).num_in_stock, 2)
        self.assert_text_everywhere()

    def test_r32_pieces_in_orders_do_not_count_as_guest(self):
        self.order_one_of_two(guest=True)

    def test_r32_pieces_in_orders_do_not_count_signed_in(self):
        self.sign_in()
        self.order_one_of_two(guest=False)
