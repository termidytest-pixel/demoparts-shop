import re
from decimal import Decimal
from html import unescape
from unittest import mock

from django.contrib.auth import get_user_model
from django.urls import reverse
from oscar.core.loading import get_model

from demoparts.build.parts import PLACES, build_address
from demoparts.compat import PROCESSOR
from demoparts.saved_builds.models import SavedBuild
from demoparts.tests.base import (
    GOOD_BUILD, R01_TEXT, Order, Product, ShopTestCase, StockRecord)

ConditionalOffer = get_model('offer', 'ConditionalOffer')

QUESTION = 'You already have a build with this name. Do you want to replace it?'
TAKEN_TEXT = 'You already have a build with this name.'
SIGN_IN_TEXT = 'Sign in to save this build'
B760_NAME = 'ASUS PRIME B760M-A AX'
B580_NAME = "Intel Arc B580 graphics (Intel's own card)"
OFFER = '5% off for a full set'
LOWER_START = 'With 5% off for a full set'


class SavedBuildTests(ShopTestCase):
    def build_url(self, *skus):
        return build_address(PROCESSOR, {
            Product.objects.get(upc=sku).product_class.slug: sku for sku in skus})

    def forms(self, page):
        """The forms of the R-30 place: [(address, {field: value}, html), ...]"""
        html = page.content.decode().split('id="save-build"')[1].split('</section>')[0]
        forms = []
        for action, body in re.findall(
                r'<form[^>]*action="([^"]*)"[^>]*>(.*?)</form>', html, re.S):
            data = {}
            for tag in re.findall(r'<input[^>]*>|<button[^>]*name=[^>]*>', body):
                attrs = dict(re.findall(r'(\w+)="([^"]*)"', tag))
                data[attrs['name']] = unescape(attrs['value'])
            forms.append((action, data, body))
        return forms

    def save(self, name, *skus):
        """Write a name on the build page and click "Save this build"."""
        page = self.client.get(self.build_url(*skus))
        [(action, data, body)] = self.forms(page)
        self.assertIn('Save this build', body)
        self.assertNotIn('disabled', body)
        return self.client.post(action, {**data, 'name': name}, follow=True)

    def replace(self, page):
        """Click "Replace" under the question."""
        [_, (action, data, body)] = self.forms(page)
        self.assertIn('Replace', body)
        return self.client.post(action, data, follow=True)

    def rows(self):
        """[(name, total, line with the lower price, open, delete), ...]"""
        page = self.client.get(reverse('saved_builds:list'))
        self.assertEqual(page.status_code, 200)
        return [
            (unescape(name), total, lower, href, delete)
            for href, name, total, lower, delete in re.findall(
                r'<td[^>]*><a href="([^"]*)">([^<]*)</a>\s*<a [^>]*>Rename</a>\s*</td>'
                r'\s*<td>\s*([^<]*?)\s*(?:<p[^>]*>([^<]*)</p>\s*)?</td>'
                r'\s*<td>\s*<form method="post" action="([^"]*)">',
                page.content.decode())]

    def list(self):
        """[(name, total, address to open, address to delete), ...]"""
        return [(name, total, href, delete) for name, total, _, href, delete in self.rows()]

    def prices(self):
        """[(name, total, line with the lower price or ''), ...]"""
        return [row[:3] for row in self.rows()]

    def totals(self):
        return [(name, total) for name, total, _, _ in self.list()]

    def open(self, name):
        """Click a name in the list."""
        [address] = [href for listed, _, href, _ in self.list() if listed == name]
        page = self.client.get(address, follow=True)
        self.assertEqual(page.status_code, 200)
        return page

    def assert_build(self, page, *skus):
        """The build page is open with these parts."""
        self.assertEqual(page.request['PATH_INFO'], reverse('build'))
        self.assertCountEqual(
            [place['part'].sku for place in page.context['places'] if place['part']],
            skus)

    def assert_total(self, page, total):
        self.assertContains(page, f'<strong>Total: {total}</strong>', html=True)

    def messages(self, page):
        return [str(message) for message in page.context['messages']]

    def set_price(self, sku, price):
        StockRecord.objects.filter(partner_sku=sku).update(price=Decimal(price))

    def sign_in_other(self):
        user = get_user_model().objects.create_user(
            'other', 'other@example.com', 'a-long-password')
        self.client.force_login(
            user, backend='oscar.apps.customer.auth_backends.EmailBackend')

    # Saving

    def test_r30_one_part_is_enough(self):
        self.sign_in()
        page = self.save('Games', 'CPU-0101')
        self.assert_build(page, 'CPU-0101')
        self.assertEqual(self.messages(page), ['Your build is saved as Games.'])
        self.assertEqual(self.totals(), [('Games', '$194.00')])

    def test_r30_no_part_cannot_be_saved(self):
        self.sign_in()
        [(action, data, body)] = self.forms(self.client.get(reverse('build')))
        self.assertRegex(body, r'<button type="submit" disabled>Save this build')
        self.client.post(action, {**data, 'name': 'Games'})
        # A part number that we do not sell is no part either.
        self.client.post(action, {'name': 'Games', PROCESSOR: 'CPU-9999'})
        self.assertFalse(SavedBuild.objects.exists())

    def test_r30_name_is_needed_and_not_too_long(self):
        self.sign_in()
        for name, text in (
                ('', 'Please write a name for this build.'),
                ('   ', 'Please write a name for this build.'),
                ('x' * 51, 'The name can have up to 50 characters.')):
            with self.subTest(name=name):
                page = self.save(name, 'CPU-0101')
                self.assertEqual(self.messages(page), [text])
                self.assert_build(page, 'CPU-0101')
        self.assertFalse(SavedBuild.objects.exists())
        self.save('x' * 50, 'CPU-0101')
        self.assertEqual(self.totals(), [('x' * 50, '$194.00')])

    def test_r30_name_is_shown_as_text_and_not_as_html(self):
        self.sign_in()
        name = '<b>"Mine" & yours</b>'
        self.assertNotContains(self.save(name, 'CPU-0101'), '<b>"Mine"')
        page = self.save(name, 'CASE-0502')
        self.assertContains(page, QUESTION)
        self.assertNotContains(page, '<b>"Mine"')
        self.replace(page)
        self.assertEqual(self.totals(), [(name, '$59.99')])

    def test_r30_taken_name_asks_and_keeps_the_old_build(self):
        self.sign_in()
        self.assertNotContains(self.save('Games', *GOOD_BUILD), QUESTION)
        page = self.save('Games', 'CPU-0101', 'MB-0202')
        self.assertContains(page, QUESTION, count=1)
        self.assert_build(page, 'CPU-0101', 'MB-0202')
        self.assertEqual(self.messages(page), [])
        self.assertEqual(self.totals(), [('Games', '$972.96')])
        self.assert_build(self.open('Games'), *GOOD_BUILD)

    def test_r30_replace_changes_the_build(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        page = self.replace(self.save('Games', 'CPU-0101', 'MB-0202'))
        self.assertNotContains(page, QUESTION)
        self.assertEqual(self.messages(page), ['Your build is saved as Games.'])
        self.assertEqual(len(self.list()), 1)
        page = self.open('Games')
        self.assert_build(page, 'CPU-0101', 'MB-0202')
        self.assertContains(page, f'<p class="problem">{R01_TEXT}</p>', html=True)

    def test_r30_same_name_in_other_letters_is_taken(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        page = self.save(' games ', 'CPU-0101')
        self.assertContains(page, QUESTION)
        self.assertEqual(self.totals(), [('Games', '$972.96')])
        self.replace(page)
        self.assertEqual(self.totals(), [('games', '$194.00')])

    def test_r30_two_customers_can_use_the_same_name(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.sign_in_other()
        self.assertEqual(self.list(), [])
        self.assertNotContains(self.save('Games', 'CPU-0101'), QUESTION)
        self.assertEqual(self.totals(), [('Games', '$194.00')])
        self.assertEqual(SavedBuild.objects.count(), 2)

    # Guests

    def sign_in_address(self, page):
        [address] = re.findall(rf'<a [^>]*href="([^"]*)">{SIGN_IN_TEXT}</a>', page.content.decode())
        self.assertNotContains(page, 'Save this build')
        return unescape(address)

    def test_r30_guest_signs_in_and_is_back_at_the_build(self):
        self.sign_in()
        self.client.logout()
        address = self.sign_in_address(
            self.client.get(self.build_url('CPU-0101', 'CASE-0502')))
        form = self.client.get(address).context['login_form']
        page = self.client.post(address, {
            'login-username': 'customer@example.com',
            'login-password': 'a-long-password',
            'login-redirect_url': form['redirect_url'].value(),
            'login_submit': 'Log In'}, follow=True)
        self.assert_build(page, 'CPU-0101', 'CASE-0502')
        self.assertNotContains(page, SIGN_IN_TEXT)
        self.save('Games', 'CPU-0101', 'CASE-0502')
        self.assertEqual(self.totals(), [('Games', '$253.99')])

    def test_r30_guest_registers_and_is_back_at_the_build(self):
        address = self.sign_in_address(
            self.client.get(self.build_url('CPU-0101', 'CASE-0502')))
        form = self.client.get(address).context['registration_form']
        page = self.client.post(address, {
            'registration-email': 'new@example.com',
            'registration-password1': 'a-long-pass-phrase',
            'registration-password2': 'a-long-pass-phrase',
            'registration-redirect_url': form['redirect_url'].value(),
            'registration_submit': 'Register'}, follow=True)
        self.assert_build(page, 'CPU-0101', 'CASE-0502')
        self.assertContains(page, 'Save this build')

    def test_r30_save_after_signing_out_leads_to_sign_in(self):
        self.sign_in()
        address = self.build_url('CPU-0101', 'CASE-0502')
        [(action, data, _)] = self.forms(self.client.get(address))
        self.client.logout()
        page = self.client.post(action, {**data, 'name': 'Games'}, follow=True)
        self.assertEqual(page.request['PATH_INFO'], reverse('customer:login'))
        self.assertEqual(page.context['login_form']['redirect_url'].value(), address)
        self.assertFalse(SavedBuild.objects.exists())

    def test_r30_guest_cannot_open_the_list(self):
        address = reverse('saved_builds:list')
        self.assertRedirects(
            self.client.get(address), f"{reverse('customer:login')}?next={address}")

    # The list in the account

    def test_r30_list_shows_todays_total(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.assertEqual(self.totals(), [('Games', '$972.96')])
        self.set_price('GPU-0402', '259.00')
        self.assertEqual(self.totals(), [('Games', '$982.96')])

    def test_r30_delete(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.save('Work', 'CPU-0101')
        [(_, _, _, address), _] = self.list()
        self.assertEqual(self.client.get(address).status_code, 405)
        self.assertEqual(len(self.list()), 2)
        self.assertRedirects(self.client.post(address), reverse('saved_builds:list'))
        self.assertEqual(self.totals(), [('Work', '$194.00')])
        [(_, _, _, address)] = self.list()
        self.assertContains(
            self.client.post(address, follow=True), 'You have no saved builds.')

    def test_r30_link_in_account_menu_and_on_build_page(self):
        self.sign_in()
        link = f'href="{reverse("saved_builds:list")}"'
        self.assertContains(self.client.get(reverse('customer:profile-view')), link)
        self.assertContains(self.client.get(reverse('customer:order-list')), link)
        self.assertContains(self.client.get(reverse('build')), link)
        self.assertContains(self.client.get(reverse('saved_builds:list')), link)

    # Opening

    def test_r30_open_shows_todays_prices(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.set_price('GPU-0402', '259.00')
        page = self.open('Games')
        self.assert_build(page, *GOOD_BUILD)
        self.assert_total(page, '$982.96')
        self.assertEqual(self.messages(page), [])

    def test_r30_sold_out_and_no_longer_sold_parts(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        StockRecord.objects.filter(partner_sku='MB-0201').update(num_in_stock=0)
        Product.objects.filter(upc='GPU-0402').update(is_public=False)
        page = self.open('Games')
        self.assertEqual(self.messages(page), [
            f'{B760_NAME} is sold out.', f'We no longer sell {B580_NAME}.'])
        self.assert_build(page, *(sku for sku in GOOD_BUILD if sku != 'GPU-0402'))
        self.assertContains(page, '<p>Still missing: graphics card.</p>', html=True)
        self.assert_total(page, '$723.96')
        self.assertEqual(self.totals(), [('Games', '$723.96')])

    def test_r30_deleted_product_keeps_its_name(self):
        self.sign_in()
        self.save('Games', 'CPU-0101', 'GPU-0402')
        Product.objects.get(upc='GPU-0402').delete()
        page = self.open('Games')
        self.assertEqual(self.messages(page), [f'We no longer sell {B580_NAME}.'])
        self.assert_build(page, 'CPU-0101')

    def test_r30_saved_kinds_are_the_places(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.assertEqual(
            list(SavedBuild.objects.get().parts.order_by('pk').values_list(
                'kind', 'sku')), list(zip(PLACES, GOOD_BUILD, strict=True)))

    def test_r30_other_customer_cannot_open_or_delete(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        [(_, _, open_address, delete_address)] = self.list()
        self.sign_in_other()
        self.assertEqual(self.client.get(open_address).status_code, 404)
        self.assertEqual(self.client.post(delete_address).status_code, 404)
        self.client.logout()
        self.assertRedirects(
            self.client.get(open_address),
            f"{reverse('customer:login')}?next={open_address}")
        self.client.post(delete_address)
        self.assertTrue(SavedBuild.objects.exists())

    # Renaming

    def rename_address(self, name):
        """The address of "Rename" next to this name."""
        [address] = [
            unescape(href) for listed, href in re.findall(
                r'>([^<]*)</a>\s*<a [^>]*href="([^"]*)"[^>]*>Rename</a>',
                self.client.get(reverse('saved_builds:list')).content.decode())
            if unescape(listed) == name]
        return address

    def rename_forms(self, page):
        """The open fields: [(address, {field: value}), ...]"""
        return [
            (action, {
                attrs['name']: unescape(attrs['value']) for attrs in (
                    dict(re.findall(r'(\w+)="([^"]*)"', tag))
                    for tag in re.findall(r'<input[^>]*>', body))})
            for action, body in re.findall(
                r'<form[^>]*action="([^"]*/rename/)"[^>]*>(.*?)</form>',
                page.content.decode(), re.S)]

    def click_rename(self, name):
        """Click "Rename" next to a name; return the address and the fields."""
        page = self.client.get(reverse('saved_builds:list') + self.rename_address(name))
        [(action, data)] = self.rename_forms(page)
        self.assertEqual(data['name'], name)
        return action, data

    def rename(self, name, new_name):
        """Click "Rename", write the new name and click "Save"."""
        action, data = self.click_rename(name)
        return self.client.post(action, {**data, 'name': new_name}, follow=True)

    def names(self):
        return [name for name, _ in self.totals()]

    def test_r30_rename(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.save('Work', 'CPU-0101')
        page = self.rename('Work', ' Office ')
        self.assertEqual(page.request['PATH_INFO'], reverse('saved_builds:list'))
        self.assertEqual(self.rename_forms(page), [])
        self.assertEqual(
            self.totals(), [('Games', '$972.96'), ('Office', '$194.00')])
        self.assert_build(self.open('Office'), 'CPU-0101')
        self.assert_build(self.open('Games'), *GOOD_BUILD)

    def test_r30_rename_to_a_taken_name_changes_nothing(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.save('Office', 'CPU-0101')
        page = self.rename('Office', 'games')
        self.assertEqual(self.messages(page), [TAKEN_TEXT])
        self.assertContains(page, TAKEN_TEXT, count=1)
        # The field is still open, for another try.
        [(_, data)] = self.rename_forms(page)
        self.assertEqual(data['name'], 'Office')
        self.assertEqual(
            self.totals(), [('Games', '$972.96'), ('Office', '$194.00')])
        self.assert_build(self.open('Office'), 'CPU-0101')
        self.assert_build(self.open('Games'), *GOOD_BUILD)

    def test_r30_rename_opens_a_field_only_for_this_build(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.save('Work', 'CPU-0101')
        address = reverse('saved_builds:list')
        # An address that belongs to no build opens nothing.
        for closed in (address, f'{address}?rename=', f'{address}?rename=x'):
            with self.subTest(address=closed):
                page = self.client.get(closed)
                self.assertEqual(self.rename_forms(page), [])
                for name in ('Games', 'Work'):
                    self.assertContains(page, f'>{name}<', count=1)
                    self.assertNotContains(page, f'value="{name}"')
        page = self.client.get(address + self.rename_address('Work'))
        self.assertEqual(
            [data['name'] for _, data in self.rename_forms(page)], ['Work'])
        self.assertNotContains(page, 'value="Games"')
        self.assertContains(page, 'Save</button>', count=1)

    def test_r30_rename_to_other_letters_of_its_own_name(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.assertEqual(self.messages(self.rename('Games', 'GAMES')), [])
        self.assertEqual(self.names(), ['GAMES'])
        self.rename('GAMES', 'GAMES')
        self.assertEqual(self.names(), ['GAMES'])

    def test_r30_rename_needs_a_name_that_is_not_too_long(self):
        self.sign_in()
        self.save('Games', 'CPU-0101')
        for name, text in (
                ('', 'Please write a name for this build.'),
                ('   ', 'Please write a name for this build.'),
                ('x' * 51, 'The name can have up to 50 characters.')):
            with self.subTest(name=name):
                page = self.rename('Games', name)
                self.assertEqual(self.messages(page), [text])
                self.assertEqual(len(self.rename_forms(page)), 1)
                self.assertEqual(self.names(), ['Games'])
        self.rename('Games', 'x' * 50)
        self.assertEqual(self.names(), ['x' * 50])

    def test_r30_rename_shows_the_name_as_text_and_not_as_html(self):
        self.sign_in()
        self.save('Games', 'CPU-0101')
        name = '<b>"Mine" & yours</b>'
        self.assertNotContains(self.rename('Games', name), '<b>"Mine"')
        self.assertNotContains(
            self.client.get(reverse('saved_builds:list') + self.rename_address(name)),
            '<b>"Mine"')
        self.click_rename(name)

    def test_r30_two_customers_can_rename_to_the_same_name(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.sign_in_other()
        self.save('Work', 'CPU-0101')
        self.assertEqual(self.messages(self.rename('Work', 'Games')), [])
        self.assertEqual(self.totals(), [('Games', '$194.00')])

    def test_r30_other_customer_cannot_rename(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        address = reverse('saved_builds:list') + self.rename_address('Games')
        action, data = self.click_rename('Games')
        data['name'] = 'Mine'
        self.assertEqual(self.client.get(action).status_code, 405)
        self.sign_in_other()
        self.assertEqual(self.client.post(action, data).status_code, 404)
        page = self.client.get(address)
        self.assertEqual(self.rename_forms(page), [])
        self.assertNotContains(page, 'Games')
        self.client.logout()
        self.assertRedirects(
            self.client.post(action, data),
            f"{reverse('customer:login')}?next={action}")
        self.assertEqual(SavedBuild.objects.get().name, 'Games')

    # One price on every page

    def test_r33_list_shows_the_lower_price(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.assertEqual(
            self.prices(), [('Games', '$972.96', f'{LOWER_START}: $924.31')])

    def assert_only_total(self, name, total):
        """The list and the build page show this total and no lower price."""
        self.assertEqual(self.prices(), [(name, total, '')])
        page = self.open(name)
        self.assert_total(page, total)
        self.assertNotContains(page, LOWER_START)

    def test_r33_no_lower_price_for_parts_that_do_not_fit(self):
        self.sign_in()
        self.save('Games', *(
            'MB-0202' if sku == 'MB-0201' else sku for sku in GOOD_BUILD))
        total = sum(StockRecord.objects.filter(partner_sku__in=(
            'MB-0202', *GOOD_BUILD)).exclude(
                partner_sku='MB-0201').values_list('price', flat=True))
        self.assert_only_total('Games', f'${total}')

    def test_r33_no_lower_price_when_data_is_missing(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        self.clear_value('CASE-0502', 'max_gpu_length_mm')
        self.assert_only_total('Games', '$972.96')

    def test_r33_no_lower_price_with_a_part_we_no_longer_sell(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        Product.objects.filter(upc='GPU-0402').update(is_public=False)
        self.assert_only_total('Games', '$723.96')

    def test_r33_no_lower_price_when_the_check_is_broken(self):
        self.sign_in()
        self.save('Games', *GOOD_BUILD)
        with self.broken_check():
            self.assert_only_total('Games', '$972.96')
        self.assertEqual(
            self.prices(), [('Games', '$972.96', f'{LOWER_START}: $924.31')])

    def test_r33_fit_is_asked_only_for_six_parts(self):
        self.sign_in()
        self.save('Five', *GOOD_BUILD[:-1])
        self.save('Six', *GOOD_BUILD)
        with mock.patch(
                'demoparts.apps.basket.fit.check_build', return_value=[]) as check:
            self.assertEqual([lower for _, _, lower in self.prices()], [
                '', f'{LOWER_START}: $924.31'])
        self.assertEqual([len(call.args[0]) for call in check.call_args_list], [6])

    def assert_three_amounts(self, page):
        """The price before the discount, the discount and the price to pay."""
        for text in ('$982.96', OFFER, '$49.15', '$933.81'):
            self.assertContains(page, text)

    def check_every_page(self, guest):
        if not guest:
            self.sign_in()
            self.save('Games', *GOOD_BUILD)
        self.set_price('GPU-0402', '259.00')

        # 1 and 2: the list and the build page. A guest has no list.
        if guest:
            page = self.client.get(self.build_url(*GOOD_BUILD))
        else:
            self.assertEqual(
                self.prices(), [('Games', '$982.96', f'{LOWER_START}: $933.81')])
            page = self.open('Games')
        self.assert_total(page, '$982.96')
        self.assertContains(page, f'{LOWER_START}: $933.81', count=1)

        # 3: the cart.
        self.put_build(*GOOD_BUILD)
        self.assert_three_amounts(self.cart())

        # 4: the last page before "Place order", the confirmation, the order.
        self.open_checkout(guest)
        self.assert_three_amounts(self.client.get(reverse('checkout:preview')))
        confirmation = self.place_order()
        self.assertRedirects(confirmation, reverse('checkout:thank-you'))
        self.assert_three_amounts(confirmation)
        order = Order.objects.get()
        self.assertEqual(order.user is None, guest)
        self.assertEqual(order.total_incl_tax, Decimal('933.81'))
        if guest:
            key = {'order_number': order.number, 'hash': order.verification_hash()}
            address = reverse('customer:anon-order', kwargs=key)
            self.assertContains(confirmation, address)
            # A guest opens the order with the email address of the order.
            self.assertRedirects(self.client.post(
                reverse('customer:anon-order-form', kwargs=key),
                {'email': 'guest@example.com'}), address)
        else:
            address = reverse('customer:order', kwargs={'order_number': order.number})
            self.assert_three_amounts(self.client.get(address))

        # 5: without the offer, only the placed order keeps the lower price.
        offer = ConditionalOffer.objects.get(name=OFFER)
        self.staff_browser().post(
            reverse('dashboard:offer-detail', kwargs={'pk': offer.pk}), {'suspend': ''})
        if not guest:
            self.assertEqual(self.prices(), [('Games', '$982.96', '')])
        page = self.client.get(self.build_url(*GOOD_BUILD))
        self.assert_total(page, '$982.96')
        self.assertNotContains(page, '5% off')
        self.assertContains(self.client.get(address), '$933.81')

    def test_r33_one_price_on_every_page_as_guest(self):
        self.check_every_page(guest=True)

    def test_r33_one_price_on_every_page_signed_in(self):
        self.check_every_page(guest=False)
