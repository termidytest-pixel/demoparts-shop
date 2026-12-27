"""5% off for a full set (R-31): the amount, the cart, the order and the build page."""
from decimal import Decimal

from django.test import SimpleTestCase
from django.urls import reverse
from oscar.core.loading import get_model

from demoparts.build.parts import build_address
from demoparts.discount.full_set import get_discount
from demoparts.tests.base import (
    CABLE, GOOD_BUILD, R01_TEXT, R05_TEXT, R17_TEXT, Order, Product, ShopTestCase)

Benefit = get_model('offer', 'Benefit')
Condition = get_model('offer', 'Condition')
ConditionalOffer = get_model('offer', 'ConditionalOffer')
Range = get_model('offer', 'Range')

OFFER = '5% off for a full set'
LINE_START = 'With 5% off for a full set'


def build_with(new, old):
    return [new if sku == old else sku for sku in GOOD_BUILD]


class DiscountAmountTests(SimpleTestCase):
    def test_r31_discount_of_good_build(self):
        prices = [
            Decimal(price) for price in
            ('194.00', '139.99', '249.99', '249.00', '59.99', '79.99')]
        self.assertEqual(get_discount(prices), Decimal('48.65'))

    def test_r31_discount_with_expensive_card(self):
        self.assertEqual(get_discount([Decimal('2823.95')]), Decimal('141.20'))

    def test_r31_half_a_cent_goes_up(self):
        self.assertEqual(get_discount([Decimal('0.10')]), Decimal('0.01'))
        self.assertEqual(get_discount([Decimal('0.50')]), Decimal('0.03'))
        self.assertEqual(get_discount([Decimal('0.49')]), Decimal('0.02'))


class DiscountTests(ShopTestCase):
    def build_page(self, *skus):
        build = {Product.objects.get(upc=sku).product_class.slug: sku for sku in skus}
        response = self.client.get(build_address('processor', build))
        self.assertEqual(response.status_code, 200)
        return response

    def assert_basket(self, page, discount, total):
        """The page shows this discount and this total of the cart."""
        basket = page.context['basket']
        self.assertEqual(basket.total_incl_tax, Decimal(total))
        self.assertEqual(basket.total_discount, Decimal(discount))
        self.assertContains(page, f'${Decimal(total):,}')
        if Decimal(discount):
            self.assertContains(page, OFFER)
            self.assertContains(page, f'-${discount}')
        else:
            self.assertEqual(basket.offer_discounts, [])

    def assert_no_discount(self, *skus):
        """No discount for these parts, on the build page and in the cart."""
        page = self.build_page(*skus)
        self.assertEqual(page.context['has_parts'], True)
        self.assertNotContains(page, LINE_START)
        self.put_build(*skus)
        cart = self.cart()
        self.assertCountEqual(self.cart_skus(), skus)
        self.assert_basket(cart, '0.00', str(page.context['total']))

    # The cart

    def test_r31_good_build_in_cart(self):
        self.put_build(*GOOD_BUILD)
        self.assert_basket(self.cart(), '48.65', '924.31')

    def test_r31_parts_from_product_pages_get_the_same(self):
        self.add(*reversed(GOOD_BUILD))
        self.assert_basket(self.cart(), '48.65', '924.31')

    def test_r31_no_discount_without_power_supply(self):
        self.assert_no_discount(*GOOD_BUILD[:-1])

    def test_r31_no_discount_for_parts_that_do_not_fit(self):
        self.assert_no_discount(*build_with('MB-0202', 'MB-0201'))
        self.assertContains(self.cart(), R01_TEXT)

    def test_r31_no_discount_when_data_is_missing(self):
        self.clear_value('CASE-0503', 'max_gpu_length_mm')
        self.assert_no_discount(*build_with('CASE-0503', 'CASE-0502'))
        self.assertContains(self.cart(), R05_TEXT)

    def test_r31_second_part_of_a_kind_has_no_discount(self):
        self.put_build(*GOOD_BUILD)
        self.add('MB-0205')
        self.assertEqual(self.cart().context['basket'].total_discount, 0)
        self.remove('MB-0205')
        self.assert_basket(self.cart(), '48.65', '924.31')
        self.set_quantity('MB-0201', 2)
        self.assertEqual(self.cart().context['basket'].total_discount, 0)

    def test_r31_cable_gets_nothing_off(self):
        self.create_cable()
        self.put_build(*GOOD_BUILD)
        self.add(CABLE)
        cart = self.cart()
        self.assert_basket(cart, '48.65', '929.31')
        [cable] = [
            line for line in cart.context['basket'].all_lines()
            if line.product.upc == CABLE]
        self.assertEqual(cable.discount_value, 0)

    def test_r31_broken_check_has_no_discount(self):
        self.put_build(*GOOD_BUILD)
        with self.broken_check():
            cart = self.cart()
            page = self.build_page(*GOOD_BUILD)
        self.assert_basket(cart, '0.00', '972.96')
        self.assertContains(cart, R17_TEXT, count=1)
        self.assertContains(page, 'Total: $972.96')
        self.assertNotContains(page, LINE_START)
        self.assert_basket(self.cart(), '48.65', '924.31')

    def test_r31_does_not_combine_with_another_offer(self):
        everything = Range.objects.create(name='All', includes_all_products=True)
        other = ConditionalOffer.objects.create(
            name='Ten percent', priority=1,
            condition=Condition.objects.create(
                range=everything, type=Condition.COUNT, value=1),
            benefit=Benefit.objects.create(
                range=everything, type=Benefit.PERCENTAGE, value=10,
                max_affected_items=1))
        self.put_build(*GOOD_BUILD)
        for priority, exclusive, name in (
                (1, True, 'Ten percent'), (1, False, 'Ten percent'),
                (-1, True, OFFER), (-1, False, OFFER)):
            with self.subTest(priority=priority, exclusive=exclusive):
                ConditionalOffer.objects.filter(pk=other.pk).update(
                    priority=priority, exclusive=exclusive)
                discounts = self.cart().context['basket'].offer_discounts
                self.assertEqual([discount['name'] for discount in discounts], [name])

    def test_r31_cart_does_not_say_what_is_missing(self):
        self.put_build(*GOOD_BUILD[:-1])
        cart = self.cart()
        self.assertEqual(cart.context['upsell_messages'], [])
        self.assertNotContains(cart, OFFER)

    # The order

    def check_order(self, guest):
        if not guest:
            self.sign_in()
        self.put_build(*GOOD_BUILD)
        self.open_checkout(guest)
        self.assert_basket(
            self.client.get(reverse('checkout:preview')), '48.65', '924.31')
        response = self.place_order()
        self.assertRedirects(response, reverse('checkout:thank-you'))
        for text in (OFFER, '$48.65', '$924.31'):
            self.assertContains(response, text)
        order = Order.objects.get()
        self.assertEqual(order.user is None, guest)
        self.assertEqual(order.total_incl_tax, Decimal('924.31'))
        [discount] = order.discounts.all()
        self.assertEqual(discount.offer_name, OFFER)
        self.assertEqual(discount.amount, Decimal('48.65'))
        self.assertEqual(
            sum(line.line_price_incl_tax for line in order.lines.all()),
            Decimal('924.31'))
        self.assertEqual(
            sum(share.amount for line in order.lines.all()
                for share in line.discounts.all()),
            Decimal('48.65'))

    def test_r31_order_has_the_discount_as_guest(self):
        self.check_order(guest=True)

    def test_r31_order_has_the_discount_signed_in(self):
        self.check_order(guest=False)

    # The build page and the staff pages

    def test_r31_build_page_shows_the_lower_price(self):
        for skus, total, lower in (
                (GOOD_BUILD, '$972.96', '$924.31'),
                (build_with('GPU-0401', 'GPU-0402'), '$2,823.95', '$2,682.75')):
            with self.subTest(total=total):
                page = self.build_page(*skus)
                self.assertContains(page, f'Total: {total}', count=1)
                self.assertContains(page, f'{LINE_START}: {lower}', count=1)

    def test_r31_staff_switch_the_offer_off(self):
        self.put_build(*GOOD_BUILD)
        browser = self.staff_browser()
        offer = ConditionalOffer.objects.get(name=OFFER)
        url = reverse('dashboard:offer-detail', kwargs={'pk': offer.pk})
        self.assertContains(browser.get(url), 'Suspend offer')
        browser.post(url, {'suspend': ''})
        self.assert_basket(self.cart(), '0.00', '972.96')
        page = self.build_page(*GOOD_BUILD)
        self.assertContains(page, 'Total: $972.96')
        self.assertNotContains(page, LINE_START)
        browser.post(url, {'unsuspend': ''})
        self.assert_basket(self.cart(), '48.65', '924.31')
        self.assertContains(self.build_page(*GOOD_BUILD), LINE_START)
