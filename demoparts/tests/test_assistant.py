import json
from decimal import Decimal
from threading import Event
from types import SimpleNamespace
from unittest import mock

import anthropic
import httpx2
from django.apps import apps
from django.contrib.sessions.models import Session
from django.db import connection
from django.test import override_settings
from django.urls import resolve, reverse

from demoparts.assistant import conversation as conversations
from demoparts.assistant import model
from demoparts.assistant.model import Outcome, Question, Reply
from demoparts.assistant.questions import answer_question
from demoparts.tests.base import GOOD_BUILD, Product, ShopTestCase, StockRecord

ASK_TEXT = 'Tell us what the PC is for and how much you want to spend.'
PRIVACY_TEXT = (
    'An outside AI service reads this conversation. Please do not write personal data.')
TOO_LONG_TEXT = 'Please write at most 500 characters.'
FULL_TEXT = 'This conversation is full. Please start again.'
NOT_CORRECT_TEXT = 'We could not write a correct answer. Please ask again.'
NOT_AVAILABLE_HTML = (
    'The assistant is not available right now. You can choose the parts yourself: '
    '<a href="/build-your-pc/">Build your PC</a>.')
FIELD = '<textarea'


def words(text):
    return Reply(Outcome.WORDS, Decimal('0.001'), text=text)


def find_parts(kind, search):
    question = Question('toolu_1', 'find_parts', {'kind': kind, 'words': search})
    return Reply(
        Outcome.QUESTIONS, Decimal('0.001'), questions=(question,),
        content=[{
            'type': 'tool_use', 'id': 'toolu_1', 'name': 'find_parts',
            'input': question.values}])


NOT_CORRECT = Reply(Outcome.NOT_CORRECT, Decimal('0.001'))
NOT_AVAILABLE = Reply(Outcome.NOT_AVAILABLE, Decimal('0.012'))


@override_settings(DEMOPARTS_ANTHROPIC_API_KEY='a-false-key')
class AssistantPageTests(ShopTestCase):
    """The page with a false ask_model: nothing here calls the real service."""

    def setUp(self):
        patcher = mock.patch('demoparts.assistant.model.ask_model')
        self.ask_model = patcher.start()
        self.ask_model.return_value = words('Good choice.')
        self.addCleanup(patcher.stop)

    def page(self):
        return self.client.get(reverse('assistant'))

    def write(self, message):
        return self.client.post(
            reverse('assistant'), {'message': message}, follow=True)

    def sent(self, call=-1):
        """The messages of one request to the model."""
        return self.ask_model.call_args_list[call].args[1]

    def test_r19_page_texts(self):
        response = self.page()
        self.assertContains(response, '<h1>Help me choose</h1>', html=True)
        self.assertRegex(response.content.decode(), r'<title>\s*Help me choose')
        page = response.content.decode()
        self.assertLess(page.index(PRIVACY_TEXT), page.index(ASK_TEXT))
        self.assertLess(page.index(ASK_TEXT), page.index(FIELD))
        self.assertNotContains(response, 'Start again')
        self.ask_model.assert_not_called()

    def test_r19_menu_link_opens_the_page(self):
        product = Product.objects.get(upc='CPU-0101')
        for url in (product.get_absolute_url(), reverse('basket:summary'),
                    reverse('build')):
            with self.subTest(url=url):
                self.assertContains(
                    self.client.get(url),
                    '<a class="nav-link" href="/help-me-choose/">Help me choose</a>',
                    html=True)

    def test_r19_message_gets_an_answer(self):
        response = self.write('A PC for photos')
        self.assertRedirects(response, reverse('assistant') + '#latest')
        self.assertContains(response, 'A PC for photos')
        self.assertContains(response, 'Good choice.')
        self.assertContains(response, FIELD)
        self.page()  # opening the page again sends nothing
        self.assertEqual(self.ask_model.call_count, 1)

    def test_r19_empty_message_is_not_sent(self):
        self.write(' \r\n ')
        self.ask_model.assert_not_called()

    def test_r19_model_gets_the_earlier_messages(self):
        self.write('A PC for photos')
        self.write('A smaller one')
        self.assertEqual(self.sent(), [
            {'role': 'user', 'content': 'A PC for photos'},
            {'role': 'assistant', 'content': 'Good choice.'},
            {'role': 'user', 'content': 'A smaller one'}])

    def test_model_knows_that_earlier_lookups_are_removed(self):
        # Without this, it "corrects" an earlier answer that was right.
        self.ask_model.side_effect = [
            find_parts('graphics-card', 'b580'), words('It is In stock.'),
            words('Here is a motherboard.')]
        self.write('Is the Intel Arc B580 in stock?')
        self.write('And a motherboard?')
        self.assertEqual(self.sent(), [
            {'role': 'user', 'content': 'Is the Intel Arc B580 in stock?'},
            {'role': 'assistant', 'content': 'It is In stock.'},
            {'role': 'user', 'content': 'And a motherboard?'}])
        self.assertIn(
            'The shop removes the lookups after each answer',
            self.ask_model.call_args.args[0])

    def test_r19_message_of_500_characters_and_501(self):
        response = self.write('x' * 501)
        self.assertContains(response, TOO_LONG_TEXT)
        self.assertContains(response, 'x' * 501)
        self.ask_model.assert_not_called()
        # A browser sends a new line as two characters; it counts as one.
        response = self.write('x' * 498 + '\r\n' + 'y')
        self.assertNotContains(response, TOO_LONG_TEXT)
        self.assertEqual(self.ask_model.call_count, 1)

    def test_r19_message_20_gets_an_answer_then_the_field_is_closed(self):
        for number in range(1, 20):
            response = self.write(f'Message {number}')
        self.assertContains(response, FIELD)
        self.assertNotContains(response, FULL_TEXT)
        self.ask_model.return_value = words('The last answer.')
        response = self.write('Message 20')
        self.assertContains(response, 'The last answer.')
        self.assertContains(response, FULL_TEXT)
        self.assertNotContains(response, FIELD)
        self.write('Message 21')
        self.assertEqual(self.ask_model.call_count, 20)

    def test_r19_start_again_clears_the_conversation(self):
        self.write('A PC for photos')
        self.assertContains(self.page(), 'Start again')
        response = self.client.post(reverse('assistant-start-again'), follow=True)
        self.assertRedirects(response, reverse('assistant'))
        self.assertNotContains(response, 'A PC for photos')
        self.assertContains(response, FIELD)
        self.write('A PC for games')
        self.assertEqual(self.sent(), [{'role': 'user', 'content': 'A PC for games'}])

    def test_r19_start_again_during_an_answer(self):
        def start_again(*args):
            self.client.post(reverse('assistant-start-again'))
            return words('Too late.')

        self.page()
        self.ask_model.side_effect = start_again
        response = self.write('A PC for photos')
        self.assertNotContains(response, 'Too late.')
        self.assertNotContains(response, 'A PC for photos')

    def test_r19_second_message_waits_for_the_first(self):
        def write_again(*args):
            response = self.write('The second message')
            self.assertContains(response, 'The second message</textarea>')
            return words('The first answer.')

        self.page()
        self.ask_model.side_effect = write_again
        response = self.write('The first message')
        self.assertEqual(self.ask_model.call_count, 1)
        self.assertContains(response, 'The first answer.')
        self.assertContains(response, 'The second message</textarea>')
        self.ask_model.side_effect = None
        response = self.write('The second message')
        self.assertEqual(self.ask_model.call_count, 2)
        self.assertNotContains(response, 'The second message</textarea>')

    def test_r19_answer_is_never_html(self):
        self.ask_model.return_value = words('<script>alert("a")</script>')
        response = self.write('<b>bold</b>')
        self.assertNotContains(response, '<script>alert(')
        self.assertNotContains(response, '<b>bold')

    def test_r22_conversation_goes_on_after_the_text(self):
        self.ask_model.return_value = NOT_CORRECT
        response = self.write('A strange message')
        self.assertContains(response, NOT_CORRECT_TEXT)
        self.assertContains(response, FIELD)
        self.ask_model.return_value = words('Good choice.')
        response = self.write('A PC for photos')
        self.assertContains(response, 'Good choice.')
        self.assertContains(response, 'A strange message')
        # The model does not get the message again that it could not answer.
        self.assertEqual(self.sent(), [{'role': 'user', 'content': 'A PC for photos'}])

    def test_r26_not_available_replaces_the_field(self):
        self.write('A PC for photos')
        self.ask_model.return_value = NOT_AVAILABLE
        response = self.write('A smaller one')
        self.assertContains(response, NOT_AVAILABLE_HTML)
        self.assertNotContains(response, FIELD)
        self.assertContains(response, 'Good choice.')
        self.assertEqual(self.client.get('/build-your-pc/').status_code, 200)
        # Opened again: the conversation is still there, and so is the message.
        response = self.page()
        self.assertNotContains(response, 'not available right now')
        self.assertContains(response, 'Good choice.')
        self.assertContains(response, 'A smaller one</textarea>')
        self.assertEqual(len(response.context['turns']), 1)

    @override_settings(DEMOPARTS_ANTHROPIC_API_KEY='')
    def test_r26_page_without_a_key(self):
        response = self.page()
        self.assertContains(response, NOT_AVAILABLE_HTML)
        self.assertNotContains(response, FIELD)

    def test_r26_thirty_seconds_are_for_the_whole_message(self):
        clock = SimpleNamespace(now=100.0)

        def slow(*args):
            clock.now += 12
            return find_parts('processor', '')

        self.ask_model.side_effect = slow
        with (mock.patch.object(conversations, 'monotonic', lambda: clock.now),
              self.assertLogs('demoparts.assistant.conversation', 'ERROR')):
            response = self.write('A PC for photos')
        self.assertEqual(
            [call.args[3] for call in self.ask_model.call_args_list], [30, 18, 6])
        self.assertContains(response, NOT_AVAILABLE_HTML)

    def test_r25_nothing_about_the_customer_is_sent_as_guest(self):
        self.check_that_nothing_about_the_customer_is_sent()

    def test_r25_nothing_about_the_customer_is_sent_signed_in(self):
        self.sign_in()
        self.check_that_nothing_about_the_customer_is_sent(
            'customer@example.com', 'Natalia', 'Customerova', '1 Secret Street')

    def check_that_nothing_about_the_customer_is_sent(self, *private):
        self.add(*GOOD_BUILD)
        if private:
            user = apps.get_model('auth', 'User').objects.get(username='customer')
            user.first_name, user.last_name = 'Natalia', 'Customerova'
            user.save()
            apps.get_model('address', 'UserAddress').objects.create(
                user=user, first_name='Natalia', last_name='Customerova',
                line1='1 Secret Street', line4='New York', postcode='10001',
                country_id='US')
        self.ask_model.side_effect = [
            find_parts('memory', 'ddr5'), words('Good choice.')]
        self.write('A PC for photos')
        self.assertEqual(self.ask_model.call_count, 2)
        # Everything we give to the model, word for word.
        self.assertEqual(self.sent(0), [{'role': 'user', 'content': 'A PC for photos'}])
        for call in self.ask_model.call_args_list:
            instructions, messages, questions, seconds_left = call.args
            self.assertEqual(instructions, conversations.INSTRUCTIONS)
            self.assertEqual(questions, conversations.QUESTIONS)
            sent = json.dumps(messages)
            for text in (*private, self.client.session.session_key):
                self.assertNotIn(text, sent)
            # The model asked for memory only, so other parts can only come
            # from the cart.
            for sku in GOOD_BUILD:
                if not sku.startswith('RAM'):
                    self.assertNotIn(sku, sent)

    def test_r25_conversation_is_not_in_the_database(self):
        self.sign_in()
        self.write('A PC for my zebra')
        self.assertContains(self.page(), 'zebra')
        with connection.cursor() as cursor:
            for table in connection.introspection.table_names():
                cursor.execute(f'SELECT * FROM "{table}"')
                self.assertNotIn('zebra', str(cursor.fetchall()), table)
        for session in Session.objects.all():
            self.assertNotIn('zebra', str(session.get_decoded()))

    def test_r25_find_parts_sends_only_part_data(self):
        StockRecord.objects.filter(partner_sku='CPU-0103').update(num_in_stock=0)
        self.ask_model.side_effect = [
            find_parts('processor', ''), words('Good choice.')]
        self.write('Which processors do you have?')
        [result] = self.sent()[-1]['content']
        self.assertEqual(result['tool_use_id'], 'toolu_1')
        parts = {
            part['part_number']: part
            for part in json.loads(result['content'])['parts']}
        self.assertEqual(parts['CPU-0101'], {
            'part_number': 'CPU-0101', 'name': 'Intel Core i5-12400F processor',
            'kind': 'processor', 'data': {'socket': 'LGA1700', 'power_w': 117},
            'price': '$194.00', 'stock': 'In stock'})
        self.assertEqual(parts['CPU-0103']['stock'], 'Sold out')

    def test_find_parts_searches_all_kinds(self):
        def found(kind, search):
            answer = answer_question(find_parts(kind, search).questions[0])
            self.assertFalse(answer['is_error'])
            return {
                part['part_number'] for part in json.loads(answer['content'])['parts']}

        self.assertLess({'CPU-0102', 'MB-0202'}, found(None, 'am5'))
        self.assertNotIn('CPU-0102', found('motherboard', 'am5'))
        self.assertEqual(found(None, 'no such part'), set())
        self.assertLess(set(GOOD_BUILD), found(None, ''))

    def test_question_that_the_shop_cannot_read(self):
        for question in (
                Question('1', 'find_parts', {'kind': 'cable', 'words': ''}),
                Question('1', 'find_parts', {'kind': ['case'], 'words': ''}),
                Question('1', 'find_parts', {'kind': None, 'words': 5}),
                Question('1', 'empty_the_cart', {})):
            with self.subTest(question=question):
                self.assertTrue(answer_question(question)['is_error'])

    def test_page_is_not_one_transaction(self):
        view = resolve(reverse('assistant')).func
        self.assertEqual(view._non_atomic_requests, {'default'})


@override_settings(DEMOPARTS_ANTHROPIC_API_KEY='a-false-key')
class AskModelTests(ShopTestCase):
    """ask_model with a false network: the real package, but no real service."""

    def ask(self, handler, seconds=5):
        self.requests = []

        def remember(request):
            self.requests.append(request)
            return handler(request)

        real_client = anthropic.Anthropic

        def false_client(**options):
            return real_client(**options, http_client=anthropic.DefaultHttpxClient(
                transport=httpx2.MockTransport(remember)))

        with mock.patch('anthropic.Anthropic', false_client):
            return model.ask_model(
                'Be kind.', [{'role': 'user', 'content': 'My zebra'}],
                conversations.QUESTIONS, seconds)

    @staticmethod
    def message(stop_reason, *content):
        return lambda request: httpx2.Response(200, json={
            'id': 'msg_1', 'type': 'message', 'role': 'assistant',
            'model': model.MODEL, 'content': list(content),
            'stop_reason': stop_reason, 'stop_sequence': None,
            'usage': {'input_tokens': 10_000, 'output_tokens': 1000}})

    THINKING = {'type': 'thinking', 'thinking': '', 'signature': 'abc'}

    def test_model_answer_has_its_cost(self):
        reply = self.ask(self.message(
            'end_turn', self.THINKING, {'type': 'text', 'text': 'Good choice.'}))
        self.assertEqual(reply.outcome, Outcome.WORDS)
        self.assertEqual(reply.text, 'Good choice.')
        self.assertEqual(reply.cost, Decimal('0.0015'))
        self.assertEqual(model.HIGHEST_COST, Decimal('0.012'))
        [request] = self.requests
        self.assertEqual(request.url.host, 'api.anthropic.com')
        self.assertEqual(request.headers['authorization'], 'Bearer a-false-key')
        sent = json.loads(request.content)
        self.assertEqual(sent['model'], 'claude-haiku-5-5')
        self.assertEqual(sent['max_tokens'], 4000)

    def test_model_asks_the_shop(self):
        values = {'kind': 'case', 'words': ''}
        reply = self.ask(self.message('tool_use', self.THINKING, {
            'type': 'tool_use', 'id': 'toolu_1', 'name': 'find_parts', 'input': values}))
        self.assertEqual(reply.outcome, Outcome.QUESTIONS)
        self.assertEqual(reply.questions, (Question('toolu_1', 'find_parts', values),))
        self.assertEqual([block.type for block in reply.content], ['thinking', 'tool_use'])

    def test_r22_refused_cut_off_or_unreadable_answer(self):
        text = {'type': 'text', 'text': 'Half an ans'}
        for name, handler in {
                'refused': self.message('refusal', text),
                'cut off': self.message('max_tokens', text),
                'no words': self.message('end_turn', self.THINKING),
                'not JSON': lambda request: httpx2.Response(
                    200, text='{oh', headers={'content-type': 'application/json'}),
                'a web page': lambda request: httpx2.Response(200, html='<p>Hi</p>'),
                'another shape': lambda request: httpx2.Response(200, json={'a': 1}),
        }.items():
            with self.subTest(name), self.assertLogs(model.logger, 'ERROR'):
                reply = self.ask(handler)
                self.assertEqual(reply.outcome, Outcome.NOT_CORRECT)
                self.assertEqual(reply.text, '')

    def test_r26_error_late_answer_or_no_key_is_not_available(self):
        def no_connection(request):
            raise httpx2.ConnectError('no network')

        for name, handler in {
                'too many requests': lambda request: httpx2.Response(429, json={}),
                'their error': lambda request: httpx2.Response(500, json={}),
                'wrong key': lambda request: httpx2.Response(401, json={}),
                'no connection': no_connection,
        }.items():
            with self.subTest(name), self.assertLogs(model.logger, 'ERROR'):
                reply = self.ask(handler)
                self.assertEqual(reply.outcome, Outcome.NOT_AVAILABLE)
                self.assertEqual(reply.cost, model.HIGHEST_COST)
                self.assertEqual(len(self.requests), 1)  # no automatic retry

        may_answer = Event()
        self.addCleanup(may_answer.set)

        def late(request):
            may_answer.wait(10)
            return self.message('end_turn', {'type': 'text', 'text': 'Late'})(request)

        with self.assertLogs(model.logger, 'ERROR'):
            reply = self.ask(late, seconds=0.2)
        self.assertFalse(may_answer.is_set())  # we did not wait for it
        self.assertEqual(reply.outcome, Outcome.NOT_AVAILABLE)
        self.assertEqual(reply.cost, model.HIGHEST_COST)

        with override_settings(DEMOPARTS_ANTHROPIC_API_KEY=''):
            reply = self.ask(late)
        self.assertEqual((reply.outcome, reply.cost), (Outcome.NOT_AVAILABLE, 0))
        self.assertEqual(self.requests, [])

    def test_r25_log_has_no_conversation(self):
        def repeats_the_conversation(request):
            return httpx2.Response(400, json={
                'type': 'error', 'error': {
                    'type': 'invalid_request_error', 'message': 'Bad: My zebra'}})

        for handler in (
                repeats_the_conversation,
                self.message('refusal', {'type': 'text', 'text': 'Your zebra'})):
            with self.assertLogs(level='ERROR') as log:
                self.ask(handler)
            self.assertNotIn('zebra', '\n'.join(log.output))
