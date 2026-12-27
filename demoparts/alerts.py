"""Tells the developers by email that the fit check is broken (R-17).

One email, then silence for an hour. The first break after that hour sends the
next one. Nothing here knows whether the check works again: it only looks at the
time of the last email. An alert that fails never stops the customer.
"""
import logging
import time
import traceback

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)

SILENCE = 60 * 60  # seconds

MESSAGE = """\
The fit check of the shop is broken, so customers cannot check out (R-17).

How this alert works: you get one email, and then no other for one hour, even if
the check breaks again or in another way. If it is still broken after that hour,
the next customer who meets it triggers one more email. No email comes when the
check works again.

The ERROR lines in logs/shop.log show which carts and orders met it.

The error:

{error}"""


def check_broke(error):
    try:
        if not start_silence():
            return
        try:
            send_mail(
                subject=f'{settings.OSCAR_SHOP_NAME}: the fit check is broken',
                message=MESSAGE.format(
                    error=''.join(traceback.format_exception(error))),
                from_email=settings.SERVER_EMAIL,
                recipient_list=[settings.DEVELOPERS_EMAIL])
        except Exception:
            settings.FIT_ALERT_FILE.write_text('')  # the next break tries again
            raise
    except Exception:
        logger.exception('The alert about the broken fit check could not be sent.')


def start_silence():
    """Return True and note the time, or False if the last hour had an email.

    Two customers at the same moment can both send it; that is fine.
    """
    try:
        last = float(settings.FIT_ALERT_FILE.read_text())
    except (FileNotFoundError, ValueError):  # no email yet, or not a time
        last = 0
    now = time.time()
    if 0 <= now - last < SILENCE:
        return False
    settings.FIT_ALERT_FILE.write_text(str(now))
    return True
