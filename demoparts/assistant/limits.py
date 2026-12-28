"""The daily limit and the switch of the assistant (R-26)."""
from decimal import Decimal

from django.db.models import F
from django.utils import timezone

from demoparts.assistant import model
from demoparts.assistant.models import DailyUse, Switch

DAILY_LIMIT = Decimal('1.00')
SWITCH_ID = 1


def to_nanodollars(dollars):
    return int(dollars * 1_000_000_000)


def get_today():
    # Always UTC, also if the shop gets another time zone.
    return timezone.now().date()


def get_use():
    """Return the use of today, without saving a row for it."""
    today = get_today()
    return DailyUse.objects.filter(day=today).first() or DailyUse(day=today)


def is_on():
    return Switch.objects.filter(pk=SWITCH_ID, is_on=True).exists()


def turn(is_on):
    Switch.objects.update_or_create(pk=SWITCH_ID, defaults={'is_on': is_on})


def is_open():
    """Can the next message be sent: a key, the switch, money for one request."""
    return (
        model.has_key() and is_on()
        and get_use().cost + model.HIGHEST_COST <= DAILY_LIMIT)


def count_conversation():
    today = get_today()
    DailyUse.objects.get_or_create(day=today)
    DailyUse.objects.filter(day=today).update(conversations=F('conversations') + 1)


def reserve():
    """Reserve the highest cost of one request.

    Return the day it is reserved on, or None if the request could pass the limit.
    """
    today = get_today()
    DailyUse.objects.get_or_create(day=today)
    highest = to_nanodollars(model.HIGHEST_COST)
    # One step in the database, so that two customers cannot pass the limit together.
    is_reserved = DailyUse.objects.filter(
        day=today, nanodollars__lte=to_nanodollars(DAILY_LIMIT) - highest,
    ).update(nanodollars=F('nanodollars') + highest)
    return today if is_reserved else None


def settle(day, cost):
    """Put the real cost of a request in the place of its reservation."""
    difference = to_nanodollars(cost) - to_nanodollars(model.HIGHEST_COST)
    DailyUse.objects.filter(day=day).update(nanodollars=F('nanodollars') + difference)
