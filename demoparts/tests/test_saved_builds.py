import re
from decimal import Decimal
from html import unescape

from django.contrib.auth import get_user_model
from django.urls import reverse

from demoparts.build.parts import PLACES, build_address
from demoparts.compat import PROCESSOR
from demoparts.saved_builds.models import SavedBuild
from demoparts.tests.base import (
    GOOD_BUILD, R01_TEXT, Product, ShopTestCase, StockRecord)

QUESTION = 'You already have a build with this name. Do you want to replace it?'
SIGN_IN_TEXT = 'Sign in to save this build'
B760_NAME = 'ASUS PRIME B760M-A AX'
B580_NAME = "Intel Arc B580 graphics (Intel's own card)"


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

    def list(self):
        """[(name, total, address to open, address to delete), ...]"""
        page = self.client.get(reverse('saved_builds:list'))
        self.assertEqual(page.status_code, 200)
        return [
            (unescape(name), total, href, delete)
            for href, name, total, delete in re.findall(
                r'<td[^>]*><a href="([^"]*)">([^<]*)</a></td>\s*<td>([^<]*)</td>'
                r'\s*<td>\s*<form method="post" action="([^"]*)">',
                page.content.decode())]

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
