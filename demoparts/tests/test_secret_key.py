from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from demoparts import settings as settings_file
from demoparts.secret_key import read_secret_key


class SecretKeyTests(SimpleTestCase):
    def test_key_comes_from_the_environment(self):
        for debug in (True, False):
            with self.subTest(debug=debug):
                self.assertEqual(
                    read_secret_key({'DJANGO_SECRET_KEY': 'from-outside'}, debug),
                    'from-outside')

    def test_development_without_a_key_gets_a_random_one(self):
        first, second = (read_secret_key({}, debug=True) for _ in range(2))
        self.assertGreaterEqual(len(first), 50)
        self.assertNotEqual(first, second)

    def test_release_without_a_key_does_not_start(self):
        for environ in ({}, {'DJANGO_SECRET_KEY': ''}, {'DJANGO_SECRET_KEY': ' '}):
            with self.subTest(environ=environ):
                with self.assertRaisesMessage(ImproperlyConfigured, 'DJANGO_SECRET_KEY'):
                    read_secret_key(environ, debug=False)

    def test_settings_file_has_no_key(self):
        text = Path(settings_file.__file__).read_text()
        self.assertNotIn('django-insecure', text)
        self.assertIn('SECRET_KEY = read_secret_key(os.environ, DEBUG)', text)
