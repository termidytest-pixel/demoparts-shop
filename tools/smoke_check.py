"""Is the shop at this address good or bad? The five signs of docs/release.md.

    python tools/smoke_check.py https://ADDRESS-OF-STAGING

It uses the shop as a customer does, with cookies and the real forms, once as a guest
and once signed in. It places two test orders and makes one account.

Exit status: 0 good, 1 bad, 2 the check could not run.
"""
import argparse
import html
import re
import secrets
import sys
import time
from html.parser import HTMLParser
from http.client import HTTPException
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener

SIGNS = {
    1: 'a page answers with an error',
    2: 'the good build cannot be ordered for $972.96, or for $924.31 with the full-set discount',
    3: 'a build that does not fit can be ordered',
    4: 'a page does not say that this is a demo shop',
    5: "a visitor sees Django's yellow debug page",
}
ERROR_PAGE, GOOD_BUILD_STOPPED, MISFIT_ORDERED, NO_NOTICE, DEBUG_PAGE = SIGNS

GOOD_BUILD = {
    'processor': 'CPU-0101', 'motherboard': 'MB-0201', 'memory': 'RAM-0301',
    'graphics-card': 'GPU-0402', 'case': 'CASE-0502', 'power-supply': 'PSU-0601'}
MISFIT = {'processor': 'CPU-0101', 'motherboard': 'MB-0202'}
TOTAL = '$972.96'
# Staff can switch the discount off (R-31). The build page says if it is on, and then
# the cart, the checkout and the order must give it too (R-33).
DISCOUNT_LINE = 'With 5% off for a full set:'
LOWER_PRICE = '$924.31'
NOTICE = (
    'Demo shop: nothing is sold here. Do not enter real personal data. '
    'This shop is not connected with the makers of the parts.')
DEBUG_TEXT = 'DEBUG = True'  # Django's debug pages say why they show
CART = '/basket/'
PUT_BUILD = '/basket/put-build/'
THANK_YOU = '/checkout/thank-you/'

ANSWER_SECONDS = 60
PAUSE_SECONDS = 5


class Bad(Exception):
    def __init__(self, sign, where):
        super().__init__(f'Sign {sign}, {SIGNS[sign]}: {where}')


class CannotCheck(Exception):
    pass


class NoAnswer(Exception):
    pass


class PageParser(HTMLParser):
    """Collects the links and the forms, with the values that a browser would send."""

    def __init__(self):
        super().__init__()
        self.links = []
        self.forms = []
        self.select = None

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        name = attributes.get('name')
        if tag == 'a' and attributes.get('href'):
            self.links.append(attributes['href'])
        elif tag == 'form':
            self.forms.append((attributes.get('action') or '', {}))
        elif not self.forms:
            return
        elif tag == 'option' and self.select:
            fields = self.forms[-1][1]
            if self.select not in fields or 'selected' in attributes:
                fields[self.select] = attributes.get('value') or ''
        elif not name:
            return
        elif tag == 'select':
            self.select = name
        elif tag == 'textarea':
            self.forms[-1][1][name] = ''
        elif tag == 'input':
            kind = attributes.get('type', 'text')
            if kind in ('radio', 'checkbox') and 'checked' not in attributes:
                return
            if kind not in ('submit', 'button', 'image', 'file'):
                self.forms[-1][1][name] = attributes.get('value') or ''

    def handle_endtag(self, tag):
        if tag == 'select':
            self.select = None


class Page:
    def __init__(self, address, status, body):
        self.address = address
        self.path = urlsplit(address).path
        self.status = status
        self.body = body
        self.text = ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', body)).split())
        parser = PageParser()
        parser.feed(body)
        self.links = parser.links
        self.forms = parser.forms

    def form_with(self, field, target=''):
        """The address and the values of the form that has this field, or None.

        With a target, only the form that is sent there: on the build page, "Save this
        build" sends the same parts.
        """
        for action, fields in self.forms:
            if field in fields and action.endswith(target):
                return urljoin(self.address, action), dict(fields)
        return None


class Browser:
    """One customer. Every page that it opens is checked for the signs 1, 4 and 5."""

    def __init__(self, shop):
        self.shop = shop
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        self.opener.addheaders = [('User-Agent', 'demoparts-smoke-check')]
        self.has_discount = False  # what the build page said last about the good build

    def fetch(self, address, fields=None, referer=None):
        """Open an address and return the page, whatever its status is."""
        request = Request(urljoin(self.shop, address))
        if fields is not None:
            request.data = urlencode(fields).encode()
            # Django compares these with its own address before it takes a form.
            request.add_header('Origin', self.shop)
            request.add_header('Referer', referer)
        try:
            try:
                answer = self.opener.open(request, timeout=ANSWER_SECONDS)
            except HTTPError as error:
                answer = error  # also a page, with its own status
            with answer:
                return Page(
                    answer.geturl(), answer.status, answer.read().decode('utf-8', 'replace'))
        except (URLError, HTTPException, OSError) as error:
            raise NoAnswer(getattr(error, 'reason', None) or error) from error

    def open(self, address, fields=None, referer=None, status=200):
        try:
            page = self.fetch(address, fields, referer)
        except NoAnswer as error:
            raise Bad(ERROR_PAGE, f'{address} does not answer ({error})') from error
        if DEBUG_TEXT in page.text:
            raise Bad(DEBUG_PAGE, page.path)
        if page.status != status:
            raise Bad(ERROR_PAGE, f'{page.path} answers {page.status} and not {status}')
        if NOTICE not in page.text:
            raise Bad(NO_NOTICE, page.path)
        return page

    def send(self, page, field, sign, target='', **changes):
        """Send the form that has this field. Without such a form, it is this sign."""
        form = page.form_with(field, target)
        if form is None:
            raise Bad(sign, f'{page.path} has no form with "{field}"')
        address, fields = form
        return self.open(address, {**fields, **changes}, referer=page.address)

    def put_in_cart(self, build, sign):
        page = self.open(f'/build-your-pc/?{urlencode(build)}')
        if build is GOOD_BUILD:
            self.read_price(page, sign)
        cart = self.send(page, 'processor', sign, target=PUT_BUILD)
        if cart.path != CART:
            raise Bad(sign, f'the build does not go into the cart, we are at {cart.path}')
        return cart

    def read_price(self, page, sign):
        if f'Total: {TOTAL}' not in page.text:
            raise Bad(sign, f'the build page does not say "Total: {TOTAL}"')
        self.has_discount = DISCOUNT_LINE in page.text
        if self.has_discount and f'{DISCOUNT_LINE} {LOWER_PRICE}' not in page.text:
            raise Bad(sign, f'the build page does not say "{DISCOUNT_LINE} {LOWER_PRICE}"')

    def check_price(self, page, place):
        """The page has the price that the build page promised, with or without the discount."""
        if TOTAL not in page.text:
            raise Bad(GOOD_BUILD_STOPPED, f'{place} does not say {TOTAL}')
        if self.has_discount and LOWER_PRICE not in page.text:
            raise Bad(GOOD_BUILD_STOPPED, f'{place} does not say {LOWER_PRICE}')
        if not self.has_discount and LOWER_PRICE in page.text:
            raise Bad(
                GOOD_BUILD_STOPPED, f'{place} says {LOWER_PRICE}, the build page does not')

    def open_checkout(self):
        """Go with the good build up to the page with "Place order"."""
        sign = GOOD_BUILD_STOPPED
        page = self.open('/checkout/')
        if page.form_with('options'):  # only a guest is asked who they are
            page = self.send(
                page, 'options', sign, options='anonymous', username=new_email())
        page = self.send(
            page, 'line1', sign, first_name='Test', last_name='Customer',
            line1='1 Test Street', line4='New York', state='NY', postcode='10001',
            country='US')
        if page.path != '/checkout/payment-details/':
            raise Bad(sign, f'the checkout stops at {page.path}')
        page = self.open('/checkout/preview/')
        self.check_price(page, page.path)
        return page

    def sign_up(self):
        password = secrets.token_urlsafe(20)
        page = self.send(
            self.open('/accounts/login/'), 'registration-email', GOOD_BUILD_STOPPED,
            **{'registration-email': new_email(), 'registration-password1': password,
               'registration-password2': password, 'registration_submit': 'Register'})
        if page.form_with('registration-email'):
            raise Bad(GOOD_BUILD_STOPPED, 'a new customer cannot make an account')


def new_email():
    return f'smoke-{secrets.token_hex(8)}@example.com'


def check_pages(browser):
    for address in (
            '/', '/build-your-pc/', '/basket/', '/accounts/login/',
            '/password-reset/', '/dashboard/login/', '/admin/login/'):
        browser.open(address)
    browser.open('/no-such-page/', status=404)

    catalogue = browser.open('/catalogue/')
    categories = {link for link in catalogue.links if '/catalogue/category/' in link}
    found = browser.open('/search/?q=CPU-0101')
    products = {
        link for link in found.links
        if re.search(r'/catalogue/[^/]+_\d+/$', link) and '/category/' not in link}
    if not categories or not products:
        raise CannotCheck('The shop lists no categories, or the search does not find CPU-0101.')
    for address in sorted(categories | products):
        browser.open(address)


def check_good_build(browser):
    cart = browser.put_in_cart(GOOD_BUILD, GOOD_BUILD_STOPPED)
    browser.check_price(cart, 'the cart')
    page = browser.send(browser.open_checkout(), 'action', GOOD_BUILD_STOPPED)
    if page.path != THANK_YOU:
        raise Bad(GOOD_BUILD_STOPPED, f'"Place order" ends at {page.path}')
    browser.check_price(page, 'the confirmation')


def check_misfit(browser):
    browser.put_in_cart(MISFIT, MISFIT_ORDERED)
    page = browser.open('/checkout/')
    if page.path != CART:
        raise Bad(MISFIT_ORDERED, f'"Proceed to checkout" opens {page.path}')

    # "Place order" is reached another way: the cart changes in a second tab.
    browser.put_in_cart(GOOD_BUILD, GOOD_BUILD_STOPPED)
    first_tab = browser.open_checkout()
    browser.put_in_cart(MISFIT, MISFIT_ORDERED)
    page = browser.send(first_tab, 'action', MISFIT_ORDERED)
    if page.path != CART:
        raise Bad(MISFIT_ORDERED, f'"Place order" ends at {page.path}')


def wait_for_shop(shop, seconds):
    """While a version starts, CloudFront answers for it with an error page."""
    end = time.monotonic() + seconds
    while True:
        no_answer = None
        try:
            page = Browser(shop).fetch('/accounts/login/')
            if NOTICE in page.text or DEBUG_TEXT in page.text:
                return
        except NoAnswer as error:
            no_answer = error
        if time.monotonic() >= end:
            break
        time.sleep(PAUSE_SECONDS)
    if no_answer:
        raise CannotCheck(f'{shop} does not answer: {no_answer}')
    # It does answer, so let the checks say what is wrong with it.


def check(shop):
    """Run every check and return the problems, each one once."""
    problems = []

    def attempt(who, step, browser):
        try:
            step(browser)
        except Bad as bad:
            problem = f'{bad}{who}'
            if problem not in problems:
                problems.append(problem)
            return False
        return True

    attempt('', check_pages, Browser(shop))
    for who, signed_in in ((' (guest)', False), (' (signed in)', True)):
        browser = Browser(shop)
        if signed_in and not attempt(who, Browser.sign_up, browser):
            continue
        attempt(who, check_good_build, browser)
        attempt(who, check_misfit, browser)
    return problems


def shop_address(text):
    parts = urlsplit(text)
    if parts.scheme not in ('http', 'https') or not parts.hostname:
        raise argparse.ArgumentTypeError('give the full address, with https://')
    return f'{parts.scheme}://{parts.netloc}'


def main(arguments=None):
    parser = argparse.ArgumentParser(
        description='Is the shop at this address good or bad? See docs/release.md.')
    parser.add_argument('address', type=shop_address, help='for example https://....cloudfront.net')
    parser.add_argument(
        '--wait', type=int, default=180, metavar='SECONDS',
        help='how long the shop may take to answer (180)')
    options = parser.parse_args(arguments)

    try:
        wait_for_shop(options.address, options.wait)
        problems = check(options.address)
    except CannotCheck as error:
        print(f'CANNOT CHECK: {error}', file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    if problems:
        print(f'BAD: {options.address}. Roll back now, see docs/release.md.')
        return 1
    print(f'GOOD: {options.address}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
