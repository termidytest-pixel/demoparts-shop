"""The builds that customers saved (R-30).

A saved build keeps part numbers and no prices, so it always opens with today's
prices.
"""
from django.conf import settings
from django.db import models

NAME_LENGTH = 50


def get_name_key(name):
    """"Games" and "games" are the same name."""
    return name.casefold()


class SavedBuild(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='saved_builds')
    name = models.CharField(max_length=NAME_LENGTH)
    # Longer than the name: a letter such as "ß" becomes two.
    name_key = models.CharField(max_length=3 * NAME_LENGTH, editable=False)

    class Meta:
        ordering = ['name_key']
        constraints = [
            models.UniqueConstraint(
                fields=['owner', 'name_key'], name='one_saved_build_per_name')]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.name_key = get_name_key(self.name)
        super().save(*args, **kwargs)


class SavedBuildPart(models.Model):
    build = models.ForeignKey(
        SavedBuild, on_delete=models.CASCADE, related_name='parts')
    kind = models.CharField(max_length=50)
    sku = models.CharField(max_length=64)
    # For "We no longer sell ...", when the product itself can be gone.
    name = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['build', 'kind'], name='one_saved_part_per_kind')]

    def __str__(self):
        return f'{self.name} ({self.sku})'
