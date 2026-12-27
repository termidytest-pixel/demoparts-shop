"""Our own two tables, for R-25 and R-26. The AI model stands in model.py."""
from decimal import Decimal

from django.db import models


class DailyUse(models.Model):
    """What the assistant used on one UTC day. We keep nothing else about its use."""
    day = models.DateField(unique=True)
    # Billionths of a dollar: SQLite rounds decimals, and a limit must be exact.
    nanodollars = models.BigIntegerField(default=0)
    conversations = models.PositiveIntegerField(default=0)

    @property
    def cost(self):
        return Decimal(self.nanodollars) / 1_000_000_000


class Switch(models.Model):
    """The switch of the assistant: one row. Without it, the assistant is off."""
    is_on = models.BooleanField(default=False)
