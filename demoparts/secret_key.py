"""Django's secret key. It comes from the environment, never from this repository."""
from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key


def read_secret_key(environ, debug):
    """The key from DJANGO_SECRET_KEY.

    Without one, development gets a new random key at every start, and a release
    does not start at all.
    """
    key = environ.get('DJANGO_SECRET_KEY', '').strip()
    if key:
        return key
    if debug:
        return get_random_secret_key()
    raise ImproperlyConfigured(
        'DJANGO_SECRET_KEY is missing in the environment. See .env.example.')
