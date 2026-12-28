"""Asks the model behind "Help me choose". Nothing else imports `anthropic`.

To change the model, change the values at the top and run the 20 questions.
"""
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

import anthropic
from django.conf import settings

logger = logging.getLogger(__name__)

MODEL = 'claude-haiku-5-5'
MAX_ANSWER_TOKENS = 4000  # the model's hidden reasoning counts too
EFFORT = 'low'  # the customer waits for the answer
# Dollars for one token, for requests of up to 100,000 tokens.
INPUT_PRICE = Decimal('0.10') / 1_000_000
OUTPUT_PRICE = Decimal('0.50') / 1_000_000
# A token is at least one byte, so this is also the highest number of tokens.
MAX_REQUEST_BYTES = 100_000
# What we reserve before a request, and count when we never learn its real cost.
HIGHEST_COST = MAX_REQUEST_BYTES * INPUT_PRICE + MAX_ANSWER_TOKENS * OUTPUT_PRICE


class Outcome(Enum):
    QUESTIONS = 'the model asks the shop'
    WORDS = 'an answer for the customer'
    NOT_AVAILABLE = 'no answer: the text of R-26'
    NOT_CORRECT = 'refused, cut off or unreadable: the text of R-22'


@dataclass
class Question:
    id: str
    name: str
    values: dict


@dataclass
class Reply:
    outcome: Outcome
    cost: Decimal
    text: str = ''
    questions: tuple = ()
    # What the model sent, to give back unchanged with the answers to its questions.
    content: object = None


def has_key():
    return bool(settings.DEMOPARTS_ANTHROPIC_API_KEY)


def get_size(instructions, messages, questions):
    """Return the bytes of a request; `messages` can hold objects of the package."""
    return len(json.dumps(
        [instructions, messages, questions], ensure_ascii=False,
        default=lambda block: block.to_dict()).encode(errors='surrogatepass'))


def ask_model(instructions, messages, questions, seconds_left):
    """Send one request, and always return a Reply within `seconds_left`."""
    if not has_key():
        return Reply(Outcome.NOT_AVAILABLE, cost=Decimal(0))
    if get_size(instructions, messages, questions) > MAX_REQUEST_BYTES:
        logger.error('A request was too long, so it was not sent.')
        return Reply(Outcome.NOT_CORRECT, cost=Decimal(0))
    # The timeout of the package is for each wait for data, so the whole request
    # can take longer. We stop waiting ourselves; an answer that still comes is
    # ignored.
    executor = ThreadPoolExecutor(max_workers=1)
    try:
        response = executor.submit(
            send, instructions, messages, questions, seconds_left,
        ).result(timeout=seconds_left)
        return read(response)
    except TimeoutError:
        logger.error('The AI service did not answer in time.')
        return Reply(Outcome.NOT_AVAILABLE, cost=HIGHEST_COST)
    except anthropic.APIResponseValidationError:
        return unreadable('invalid response')
    except anthropic.APIError as error:
        # Only the kind of the error: its message can repeat the conversation.
        logger.error(
            'The AI service gave an error: %s, status %s, request %s.',
            type(error).__name__, getattr(error, 'status_code', None),
            getattr(error, 'request_id', None))
        return Reply(Outcome.NOT_AVAILABLE, cost=HIGHEST_COST)
    except Exception as error:
        return unreadable(type(error).__name__)
    finally:
        executor.shutdown(wait=False)


def send(instructions, messages, questions, seconds_left):
    client = anthropic.Anthropic(
        api_key=settings.DEMOPARTS_ANTHROPIC_API_KEY,
        # Never the address or the tracing from a developer's own environment.
        base_url='https://api.anthropic.com',
        open_telemetry=False,
        timeout=seconds_left,
        max_retries=0,  # a repeated request costs money that we would not see
    )
    with client:
        return client.messages.create(
            model=MODEL,
            max_tokens=MAX_ANSWER_TOKENS,
            thinking={'type': 'adaptive'},
            output_config={'effort': EFFORT},
            system=instructions,
            messages=messages,
            tools=questions,
        )


def read(response):
    cost = (
        response.usage.input_tokens * INPUT_PRICE
        + response.usage.output_tokens * OUTPUT_PRICE)
    if response.stop_reason == 'tool_use':
        questions = tuple(
            Question(block.id, block.name, block.input)
            for block in response.content if block.type == 'tool_use')
        if questions:
            return Reply(
                Outcome.QUESTIONS, cost, questions=questions, content=response.content)
    elif response.stop_reason == 'end_turn':
        text = ''.join(
            block.text for block in response.content if block.type == 'text').strip()
        if text:
            return Reply(Outcome.WORDS, cost, text=text)
    return unreadable(f'stopped with {response.stop_reason}', cost)


def unreadable(reason, cost=HIGHEST_COST):
    logger.error('The AI service gave no correct answer: %s.', reason)
    return Reply(Outcome.NOT_CORRECT, cost)
