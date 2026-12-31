"""Ask the real model the 20 questions and show the result.

It costs real money at Anthropic. The questions go to a copy of the shop in
memory, with its own limit of the day, so the shop itself is not touched.
"""
import logging
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal
from io import StringIO
from unittest import mock
from uuid import uuid4

from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from demoparts.assistant import conversation as conversations
from demoparts.assistant import limits, model
from demoparts.assistant.builds import to_dollars
from demoparts.assistant.models import DailyUse
from demoparts.assistant.twenty_questions import QUESTIONS, ZEROS, judge, set_up_shop
from demoparts.search_backend import temporary_index

NEEDED = 18


def is_goal_reached(runs):
    """`runs` are pairs: the number of right answers, and the counted zeros."""
    return all(right >= NEEDED and not sum(zeros.values()) for right, zeros in runs)


@contextmanager
def copy_of_the_shop():
    """Work in a new database in memory and a new search index."""
    shop = connections['default']
    copy = shop.copy()
    copy.settings_dict['NAME'] = ':memory:'
    connections['default'] = copy
    ContentType.objects.clear_cache()  # it remembers rows of the other database
    quiet = mock.patch.object(  # nothing here happens in the real shop
        logging.getLogger('demoparts.shop_log'), 'handlers', [logging.NullHandler()])
    try:
        with temporary_index(), quiet:
            call_command('migrate', verbosity=0, interactive=False)
            call_command('import_parts', verbosity=0, stdout=StringIO())
            set_up_shop()
            limits.turn(True)
            yield
    finally:
        connections['default'] = shop
        ContentType.objects.clear_cache()
        if copy.connection:
            copy.connection.close()


class Recorder:
    """Notes what the model asked and what the shop answered, unchanged."""

    def __init__(self):
        self.questions = []
        self.suggestions = []  # (what the model wrote, the shop's result)
        self.words = ''

    @contextmanager
    def listen(self):
        ask_model, check_suggestion = model.ask_model, conversations.check_suggestion

        def ask(*args):
            reply = ask_model(*args)
            self.questions += [question.name for question in reply.questions]
            self.words = reply.text or self.words
            return reply

        def check(values):
            result = check_suggestion(values)
            self.suggestions.append((values, result))
            return result

        with (mock.patch.object(model, 'ask_model', ask),
              mock.patch.object(conversations, 'check_suggestion', check)):
            yield self


class Command(BaseCommand):
    help = 'Ask the real model the 20 questions and show the result. It costs money.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--times', type=int, default=1,
            help='How often to ask the whole list: 3 before we open.')

    def handle(self, *args, times=1, **options):
        if times < 1:
            raise CommandError('--times must be at least 1.')
        if not model.has_key():
            raise CommandError(
                'Set the key in DEMOPARTS_ANTHROPIC_API_KEY. Nothing was sent.')
        self.write(f'# The 20 questions, asked to {model.MODEL}')
        with copy_of_the_shop():
            runs = [self.run(number) for number in range(1, times + 1)]
        self.write('\n## Result of all runs')
        for number, (right, zeros) in enumerate(runs, 1):
            self.write(
                f'- Run {number}: {right} of {len(QUESTIONS)} right, '
                f'{sum(zeros.values())} mistakes that must be 0')
        if is_goal_reached(runs):
            self.write('\nGoal: reached, if you agree with the answers to read.')
        else:
            self.write(
                f'\nGoal: not reached. Each run needs {NEEDED} right answers and no '
                'mistake that must be 0.')

    def write(self, text):
        self.stdout.write(text)
        self.stdout.flush()  # one answer can take 30 seconds

    def run(self, number):
        DailyUse.objects.all().delete()  # each run has the whole limit of the day
        self.write(f'\n## Run {number}')
        right, zeros, to_read = 0, Counter(dict.fromkeys(ZEROS, 0)), []
        for question in QUESTIONS:
            judgement = self.ask(question)
            right += judgement.is_right
            zeros.update(judgement.zeros)
            if question.needs_reading:
                to_read.append(str(question.number))
        self.write(f'\n### Result of run {number}')
        self.write(f'- Right answers: {right} of {len(QUESTIONS)}')
        self.write(f"- Please read, you decide: {', '.join(to_read)}")
        for name in ZEROS:
            self.write(f'- {name}: {zeros[name]}')
        self.write(f'- Cost: ${self.get_cost():.4f}')
        return right, zeros

    @staticmethod
    def get_cost():
        # A run over midnight UTC has two rows.
        return sum((use.cost for use in DailyUse.objects.all()), Decimal(0))

    def ask(self, question):
        self.write(f'\n### {question.number}. {question.group}')
        cost = self.get_cost()
        conversation_number = uuid4().hex
        for count, message in enumerate(question.messages, 1):
            self.write(f'\n**Customer:** {message.text}\n')
            with Recorder().listen() as recorder:
                conversations.add_message(conversation_number, message.text)
            turns = conversations.load(conversation_number).turns
            if len(turns) < count:
                self.write('**Assistant:** (not available)')
                self.write_notes(message, recorder)
                break
            self.write_turn(turns[-1])
            self.write_notes(message, recorder, turns[-1])
        conversations.store.delete(conversation_number)

        judgement = judge(question, turns)
        self.write(f'\nRight answer: {question.right_answer}')
        self.write(
            f"\nResult: {'right' if judgement.is_right else 'WRONG'}"
            f"{' (please read)' if question.needs_reading else ''}")
        for fault in judgement.faults:
            self.write(f'- {fault}')
        self.write(f'\nCost of this question: ${self.get_cost() - cost:.4f}')
        return judgement

    def write_turn(self, turn):
        self.write(f'**Assistant:** {turn.answer}')
        if turn.build:
            for part in turn.build.parts:
                self.write(f'- {part.name} ({part.sku}), {to_dollars(part.price)}')
            self.write(f'- Total: {to_dollars(turn.build.total)}')

    def write_notes(self, message, recorder, turn=None):
        """What the customer does not see."""
        self.write(f"\nAsked the shop: {', '.join(recorder.questions) or 'nothing'}")
        if turn and not turn.is_correct and recorder.words:
            self.write(f'The shop refused these words: {recorder.words}')
        if not recorder.suggestions:
            return
        self.write(f'Suggested builds: {len(recorder.suggestions)}')
        for values, result in recorder.suggestions:
            if result.reasons:
                self.write(f"- Refused: {' '.join(result.reasons)}")
            understood = values.get('limit')
            if understood is None:
                if message.limit is not None:
                    self.write('- The model understood no limit.')
            elif not isinstance(understood, (int, float)):
                self.write(f'- The model gave a limit that is no number: {understood!r}')
            elif Decimal(str(understood)) != message.limit:
                self.write(
                    f'- The model understood a limit of ${understood:,.2f}, the list '
                    f'says ${message.limit or 0:,.2f}.')
