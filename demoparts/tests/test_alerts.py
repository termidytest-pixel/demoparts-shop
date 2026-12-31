import time
from unittest import mock

from django.conf import settings
from django.core import mail
from django.test import Client
from django.urls import reverse

from demoparts.tests.base import GOOD_BUILD, Order, R17_TEXT, ShopTestCase


class BrokenCheckAlertTests(ShopTestCase):
    def set_last_email(self, minutes_ago):
        settings.FIT_ALERT_FILE.write_text(str(time.time() - minutes_ago * 60))

    def break_in_cart(self):
        with self.broken_check():
            self.assertContains(self.cart(), R17_TEXT, count=1)

    def test_r17_first_break_sends_one_email_with_the_error(self):
        self.add('CPU-0101', 'MB-0201')
        self.assertEqual(mail.outbox, [])
        self.break_in_cart()
        [email] = mail.outbox
        self.assertEqual(email.to, ['developers@example.com'])
        self.assertEqual(email.subject, 'DemoParts: the fit check is broken')
        self.assertIn('Traceback', email.body)
        self.assertIn('RuntimeError: broken on purpose', email.body)
        self.assertIn('Parts: CPU-0101, MB-0201', email.body)
        # How the alert works.
        self.assertIn('you get one email, and then no other for one hour', email.body)
        self.assertIn('triggers one more email', email.body)

    def test_r17_more_customers_send_no_more_emails_for_an_hour(self):
        self.add('CPU-0101')
        self.break_in_cart()
        with self.broken_check():
            Client().get(reverse('build'), {'processor': 'CPU-0101'})
        self.cart()  # the check works again: that does not end the silence
        self.break_in_cart()
        self.assertEqual(len(mail.outbox), 1)
        self.set_last_email(minutes_ago=59)
        self.break_in_cart()
        self.assertEqual(len(mail.outbox), 1)

    def test_r17_still_broken_after_an_hour_sends_one_more_email(self):
        self.add('CPU-0101')
        self.break_in_cart()
        self.set_last_email(minutes_ago=61)
        self.cart()  # works: no email
        self.assertEqual(len(mail.outbox), 1)
        self.break_in_cart()
        self.break_in_cart()
        self.assertEqual(len(mail.outbox), 2)

    def test_r17_break_on_the_build_page_sends_the_email(self):
        with self.broken_check():
            response = self.client.get(reverse('build'), {'processor': 'CPU-0101'})
        self.assertContains(response, R17_TEXT, count=1)
        self.assertEqual(len(mail.outbox), 1)

    def test_r17_part_that_cannot_be_read_is_named_in_the_email(self):
        self.add('CPU-0101')
        with (mock.patch('demoparts.apps.basket.fit.Part', side_effect=ValueError),
              self.assertLogs('demoparts.apps.basket.fit', 'ERROR')):
            self.assertContains(self.cart(), R17_TEXT, count=1)
        self.assertIn('Parts: CPU-0101', mail.outbox[0].body)

    def test_r17_failed_email_does_not_stop_the_customer_and_is_tried_again(self):
        self.add('CPU-0101')
        with (mock.patch('demoparts.alerts.send_mail', side_effect=OSError),
              self.assertLogs('demoparts.alerts', 'ERROR')):
            self.break_in_cart()
        self.assertEqual(mail.outbox, [])
        self.break_in_cart()
        self.assertEqual(len(mail.outbox), 1)

    def assert_place_order_sends_one_email(self, guest):
        self.add(*GOOD_BUILD)
        self.open_checkout(guest)
        with self.broken_check():
            self.assertContains(self.place_order(), R17_TEXT, count=1)
            self.place_order()
        self.assertEqual(Order.objects.count(), 0)
        [email] = mail.outbox
        # No data of the customer; "customer" itself is a word of the email.
        for private in (
                'guest@', 'customer@', 'Test Customer', 'Test Street', 'New York', '10001'):
            self.assertNotIn(private, email.body)

    def test_r17_place_order_with_broken_check_sends_one_email_as_guest(self):
        self.assert_place_order_sends_one_email(guest=True)

    def test_r17_place_order_with_broken_check_sends_one_email_signed_in(self):
        self.sign_in()
        self.assert_place_order_sends_one_email(guest=False)
