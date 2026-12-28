"""One conversation of "Help me choose" (R-19, R-25).

It waits in the memory of the server, because our sessions are rows in the
database and we do not save conversations. The session holds only its number.
"""
import logging
from dataclasses import dataclass, field
from decimal import Decimal
from time import monotonic
from uuid import uuid4

from django.core.cache import caches

from demoparts.assistant import limits, model
from demoparts.assistant.builds import NO_BUILD_TEXT, Build, check_suggestion
from demoparts.assistant.model import Outcome, Reply
from demoparts.assistant.questions import (
    QUESTIONS, SUGGEST_BUILD, answer_question, to_result)

logger = logging.getLogger(__name__)
store = caches['assistant']

SESSION_KEY = 'assistant_conversation'
MAX_MESSAGES = 20
MAX_CHARACTERS = 500
SECONDS = 30  # for the whole message, with all its requests
MAX_TRIES = 3  # suggested builds for one message
NOT_CORRECT_TEXT = 'We could not write a correct answer. Please ask again.'

INSTRUCTIONS = """\
You are the assistant of DemoParts, a demo shop for PC parts. You help people who \
build their first PC and may not know technical words.

The shop sells six kinds of parts: processors, motherboards, memory, graphics \
cards, cases and power supplies. It does not sell drives and coolers.

- Find parts with find_parts before you name a part or a price. Name only parts \
that it returned, by their full name, and never invent a part, a value or a price.
- Write a dollar amount only if it is a price from find_parts or the customer's own \
limit. You cannot give discounts.
- For stock, say only "In stock" or "Sold out".
- If the data does not say something, such as speed or noise, say that you do not \
know it.
- When the customer wants a PC, suggest it with suggest_build. Choose the parts from \
find_parts: the same socket for the processor and the motherboard, the same memory \
type for the memory and the motherboard, a graphics card not longer than the case \
allows, and a power supply of at least 1.3 times the power of the processor and the \
graphics card together.
- Never write a full build in your answer: the customer may see only a build that the \
shop checked.
- Give suggest_build the customer's limit exactly as they said it. If the limit looks \
too low, call suggest_build all the same: the shop then tells the customer what the \
cheapest PC costs. If they agree to that price without a new amount, that price is \
their new limit. Never raise a limit yourself.
- A small PC has the case CASE-0501 or CASE-0502.
- What an earlier answer says about a build or the fit check can be out of date. When \
the customer asks again, call suggest_build again.
- To a question whether single parts fit together, say that you cannot check it, and \
that the page "Build your PC" in the menu does.
- You cannot put parts in the cart or change it. Under every build that the shop \
showed, the customer has the button "Yes, put it in the cart" and the link "Change \
this build", which opens it on the page "Build your PC". If they ask you to put a \
build in the cart, tell them to use that button.
- Your earlier answers stand in this conversation without their find_parts lookups. \
The shop removes the lookups after each answer; it does not mean that you skipped \
them. So do not say that you should have checked, and do not repeat or confirm an \
earlier answer that the customer did not ask about. Correct one only if new data or \
the customer shows that it was wrong.
- Prices and stock can change. Look a part up again before you give its price or \
stock again.
- Answer the newest message directly.
- You help only with the parts of this shop. To anything else, say so.
- Do not ask for personal data.

Answer in English, in a few short sentences of plain text, without Markdown."""


@dataclass
class Turn:
    message: str
    answer: str
    is_correct: bool = True
    build: Build | None = None  # then the answer is its reason

    @property
    def answer_for_model(self):
        return self.build.as_words if self.build else self.answer


@dataclass
class Conversation:
    turns: list = field(default_factory=list)
    draft: str = ''  # a message without an answer; it stands in the field
    is_not_available: bool = False  # the page says so once, then the field is back
    is_counted: bool = False  # in the number of conversations of the day

    @property
    def is_full(self):
        return len(self.turns) >= MAX_MESSAGES


def get_number(session):
    if SESSION_KEY not in session:
        session[SESSION_KEY] = uuid4().hex
    return session[SESSION_KEY]


def load(number):
    return store.get(number) or Conversation()


def start_again(session):
    number = session.pop(SESSION_KEY, None)
    if number:
        store.delete(number)


def add_message(number, message):
    """Get an answer to this message and keep both."""
    lock = f'{number}-is-busy'
    if not store.add(lock, True, timeout=SECONDS + 10):
        # Another message is being answered: this one waits in the field.
        conversation = load(number)
        conversation.draft = message
        store.set(number, conversation)
        return
    try:
        conversation = load(number)
        if conversation.is_full:
            return
        # The switch is read here only: an answer that has started is finished.
        if not limits.is_open():
            conversation.is_not_available = True
            conversation.draft = message
            store.set(number, conversation)
            return
        if not conversation.is_counted:
            limits.count_conversation()
            conversation.is_counted = True
        conversation.draft = ''
        store.set(number, conversation)
        reply, build = get_reply(conversation.turns, message)

        conversation = store.get(number)  # it can have changed in the meantime
        if conversation is None:
            return  # the customer started again
        if reply.outcome is Outcome.NOT_AVAILABLE:
            conversation.is_not_available = True
            conversation.draft = conversation.draft or message
        elif reply.outcome is Outcome.WORDS:
            conversation.turns.append(Turn(message, reply.text, build=build))
        else:
            conversation.turns.append(Turn(message, NOT_CORRECT_TEXT, is_correct=False))
        store.set(number, conversation)
    finally:
        store.delete(lock)


def get_reply(turns, message):
    """Ask the model, and answer its questions until there is an answer.

    Return the reply and the build that the customer sees with it, or None.
    """
    deadline = monotonic() + SECONDS
    earlier = []
    # Only the words of earlier turns, without the lookups: prices are always read
    # again. INSTRUCTIONS says so, or the model thinks that it never checked.
    for turn in turns:
        # A message that the model refused could make it refuse all the next ones.
        if turn.is_correct:
            earlier += [
                {'role': 'user', 'content': turn.message},
                {'role': 'assistant', 'content': turn.answer_for_model}]
    messages = [{'role': 'user', 'content': message}]  # and the lookups for it
    tries = 0
    while (seconds_left := deadline - monotonic()) > 0:
        # A long conversation loses its oldest messages, only for the model.
        while earlier and model.get_size(
                INSTRUCTIONS, earlier + messages, QUESTIONS) > model.MAX_REQUEST_BYTES:
            earlier = earlier[2:]
        day = limits.reserve()
        if day is None:
            logger.error('The daily limit is reached, so a request was not sent.')
            return Reply(Outcome.NOT_AVAILABLE, cost=Decimal(0)), None
        reply = model.ask_model(
            INSTRUCTIONS, earlier + messages, QUESTIONS, seconds_left)
        limits.settle(day, reply.cost)
        if reply.outcome is not Outcome.QUESTIONS:
            return reply, None
        results = []
        for question in reply.questions:
            if question.name != SUGGEST_BUILD['name']:
                results.append(answer_question(question))
                continue
            # The shop ends the message here, so the model adds no words to a build.
            result = check_suggestion(question.values)
            tries += 1
            if result.build:
                return Reply(
                    Outcome.WORDS, reply.cost, text=result.build.reason), result.build
            if result.text or tries == MAX_TRIES:
                return Reply(
                    Outcome.WORDS, reply.cost, text=result.text or NO_BUILD_TEXT), None
            results.append(to_result(
                question, {'not_shown_because': result.reasons}, is_error=True))
        messages = messages + [
            {'role': 'assistant', 'content': reply.content},
            {'role': 'user', 'content': results}]
    logger.error('The answer to one message took more than %s seconds.', SECONDS)
    return Reply(Outcome.NOT_AVAILABLE, cost=Decimal(0)), None
