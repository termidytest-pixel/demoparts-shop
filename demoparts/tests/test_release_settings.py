"""The settings on Render. Each case reads them in a new Python, as a start does."""
import json
import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

HOST = 'demoparts-test.onrender.com'
READ = '''
import json
from demoparts import settings as s
print(json.dumps({name: getattr(s, name, None) for name in (
    "DEBUG", "ALLOWED_HOSTS", "CSRF_TRUSTED_ORIGINS", "EMAIL_BACKEND", "MIDDLEWARE",
    "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE", "OSCAR_BASKET_COOKIE_SECURE")}))
'''


class ReleaseSettingsTests(SimpleTestCase):
    def read(self, **environ):
        clean = {
            name: value for name, value in os.environ.items()
            if not name.startswith('RENDER') and name != 'DJANGO_SECRET_KEY'}
        return subprocess.run(
            [sys.executable, '-c', READ], cwd=settings.BASE_DIR, env={**clean, **environ},
            capture_output=True, text=True)

    def test_development(self):
        found = json.loads(self.read().stdout)
        self.assertTrue(found['DEBUG'])
        self.assertFalse(found['SESSION_COOKIE_SECURE'])
        self.assertNotIn('whitenoise.middleware.WhiteNoiseMiddleware', found['MIDDLEWARE'])

    def test_render(self):
        found = json.loads(self.read(
            RENDER='true', RENDER_EXTERNAL_HOSTNAME=HOST, DJANGO_SECRET_KEY='test').stdout)
        self.assertFalse(found['DEBUG'])
        self.assertEqual(found['ALLOWED_HOSTS'], [HOST])
        self.assertEqual(found['CSRF_TRUSTED_ORIGINS'], [f'https://{HOST}'])
        for name in (
                'SESSION_COOKIE_SECURE', 'CSRF_COOKIE_SECURE', 'OSCAR_BASKET_COOKIE_SECURE'):
            self.assertTrue(found[name], name)
        self.assertEqual(
            found['MIDDLEWARE'][1], 'whitenoise.middleware.WhiteNoiseMiddleware')
        # Printed emails would put personal data into the logs.
        self.assertIn('dummy', found['EMAIL_BACKEND'])

    def test_render_without_a_key_does_not_start(self):
        answer = self.read(RENDER='true', RENDER_EXTERNAL_HOSTNAME=HOST)
        self.assertNotEqual(answer.returncode, 0)
        self.assertIn('DJANGO_SECRET_KEY is missing', answer.stderr)

    def test_build_runs_only_on_render(self):
        # In an empty PATH, so that nothing could be deleted even if it did run.
        answer = subprocess.run(
            ['/bin/bash', settings.BASE_DIR / 'build.sh'], env={'PATH': ''},
            capture_output=True, text=True)
        self.assertEqual(answer.returncode, 1)
        self.assertIn('only on Render', answer.stderr)
