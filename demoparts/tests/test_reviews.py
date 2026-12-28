"""R-29: a review waits until our staff approve it, for guests and signed-in customers."""
import json
from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.urls import reverse
from oscar.core.loading import get_model

from demoparts.assistant.model import Question
from demoparts.assistant.questions import answer_question
from demoparts.tests.base import Product, ShopTestCase

ProductReview = get_model('reviews', 'ProductReview')
R29_TEXT = 'Thank you for your review. We check every review before it goes online.'
CASE = 'CASE-0502'
TITLE = 'Recalled part'
BODY = 'Send it back to 1 Fraud Street.'
ONE_STAR = 'star-rating One'


class ReviewTests(ShopTestCase):
    def address(self, name, **kwargs):
        case = Product.objects.get(upc=CASE)
        return reverse(f'catalogue:reviews-{name}', kwargs={
            'product_slug': case.slug, 'product_pk': case.pk, **kwargs})

    def send_review(self, guest, title=TITLE):
        """Send a review with 1 star on the page of the shop, and return it."""
        data = {'title': title, 'score': 1, 'body': BODY}
        if guest:
            data.update(name='Alex', email='alex@example.com')
        response = self.client.post(self.address('add'), data, follow=True)
        self.assertRedirects(
            response, Product.objects.get(upc=CASE).get_absolute_url())
        self.assertContains(response, R29_TEXT, count=1)
        self.assertNotContains(response, 'Thank you for reviewing this product')
        return ProductReview.objects.get(title=title)

    def set_status(self, review, status):
        """Staff choose a status on the list of the staff pages."""
        response = self.staff_browser().post(reverse('dashboard:reviews-list'), {
            'action': 'update_selected_review_status',
            'selected_review': review.pk, 'status': status})
        self.assertRedirects(
            response, reverse('dashboard:reviews-list'), fetch_redirect_response=False)
        review.refresh_from_db()
        self.assertEqual(review.status, status)

    def ask_assistant(self):
        """What the assistant gets when it asks for the reviews."""
        question = Question('1', 'read_reviews', {'part_number': CASE})
        return json.loads(answer_question(question)['content'])

    def assert_hidden(self, *reviews):
        case = Product.objects.get(upc=CASE)
        self.assertIsNone(case.rating)
        self.assertEqual(case.num_approved_reviews, 0)
        for url in (case.get_absolute_url(), self.address('list')):
            response = self.client.get(url)
            self.assertContains(response, 'This product does not have any reviews yet')
            self.assertNotContains(response, BODY)
            self.assertNotContains(response, ONE_STAR)
        for review in reviews:
            response = self.client.get(self.address('detail', pk=review.pk))
            self.assertEqual(response.status_code, 404)
        self.assertEqual(
            self.ask_assistant(), {'number_of_reviews': 0, 'newest_reviews': []})

    def assert_online(self, review):
        case = Product.objects.get(upc=CASE)
        self.assertEqual(case.rating, 1)
        self.assertEqual(case.num_approved_reviews, 1)
        for url in (
                case.get_absolute_url(), self.address('list'),
                self.address('detail', pk=review.pk)):
            response = self.client.get(url)
            self.assertContains(response, BODY)
            self.assertContains(response, ONE_STAR)
        self.assertEqual(self.ask_assistant(), {
            'number_of_reviews': 1,
            'newest_reviews': [{'score': 1, 'title': TITLE, 'text': BODY}]})

    def check_new_review_waits(self, guest):
        review = self.send_review(guest)
        self.assertEqual(review.user is None, guest)
        self.assertEqual(review.status, ProductReview.FOR_MODERATION)
        self.assert_hidden(review)

    def test_r29_new_review_waits_as_guest(self):
        self.check_new_review_waits(guest=True)

    def test_r29_new_review_waits_signed_in(self):
        self.sign_in()
        self.check_new_review_waits(guest=False)

    def check_approved_review_is_online(self, guest):
        review = self.send_review(guest)
        self.set_status(review, ProductReview.APPROVED)
        self.assert_online(review)

    def test_r29_approved_review_is_online_as_guest(self):
        self.check_approved_review_is_online(guest=True)

    def test_r29_approved_review_is_online_signed_in(self):
        self.sign_in()
        self.check_approved_review_is_online(guest=False)

    def check_rejected_review_stays_hidden(self, guest):
        review = self.send_review(guest)
        self.set_status(review, ProductReview.REJECTED)
        self.assert_hidden(review)
        # Also when it was online before.
        self.set_status(review, ProductReview.APPROVED)
        self.assert_online(review)
        self.set_status(review, ProductReview.REJECTED)
        self.assert_hidden(review)

    def test_r29_rejected_review_stays_hidden_as_guest(self):
        self.check_rejected_review_stays_hidden(guest=True)

    def test_r29_rejected_review_stays_hidden_signed_in(self):
        self.sign_in()
        self.check_rejected_review_stays_hidden(guest=False)

    def test_r29_ten_reviews_of_a_guest_stay_hidden(self):
        reviews = [self.send_review(True, f'Bad {number}') for number in range(10)]
        self.assertEqual(ProductReview.objects.count(), 10)
        self.assert_hidden(*reviews)

    def test_r29_waiting_or_rejected_review_gets_no_votes(self):
        review = self.send_review(guest=True)
        self.sign_in()
        url = self.address('vote', pk=review.pk)
        for status in (ProductReview.FOR_MODERATION, ProductReview.REJECTED):
            with self.subTest(status=status):
                self.set_status(review, status)
                self.assertEqual(self.client.post(url, {'delta': 1}).status_code, 404)
                self.assertEqual(review.votes.count(), 0)
        self.set_status(review, ProductReview.APPROVED)
        self.assertEqual(self.client.post(url, {'delta': 1}).status_code, 302)
        self.assertEqual(review.votes.count(), 1)

    def test_r29_reviews_from_before_wait_again(self):
        user = get_user_model().objects.create_user('buyer', 'buyer@example.com', 'x')
        approved, signed_in, rejected = (
            ProductReview.objects.create(
                product=Product.objects.get(upc=CASE), title=TITLE, body=BODY, score=1,
                status=status, **writer)
            for status, writer in (
                (ProductReview.APPROVED, {'name': 'Alex', 'email': 'alex@example.com'}),
                (ProductReview.APPROVED, {'user': user}),
                (ProductReview.REJECTED, {'name': 'Kim', 'email': 'kim@example.com'})))
        self.assertEqual(Product.objects.get(upc=CASE).rating, 1)
        migration = import_module('demoparts.migrations.0001_reviews_wait_for_staff')
        migration.put_back_to_waiting(apps, None)
        for review, status in (
                (approved, ProductReview.FOR_MODERATION),
                (signed_in, ProductReview.FOR_MODERATION),
                (rejected, ProductReview.REJECTED)):
            review.refresh_from_db()
            self.assertEqual(review.status, status)
        self.assert_hidden(approved, signed_in, rejected)
