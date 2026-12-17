"""Exercise configuration without opening a database or loading local secrets."""

import os
import runpy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured


class SettingsTests(TestCase):
    def load(self, **overrides):
        environment = {
            "DJANGO_SECRET_KEY": "test-only",
            "JWT_SIGNING_KEY": "test-only-" * 5,
            "FRONTEND_ORIGIN": "https://example.org",
            "DJANGO_ALLOWED_HOSTS": "localhost, 127.0.0.1",
            "DB_HOST": "localhost",
            "DB_NAME": "example",
            "DB_USER": "example",
            "DB_PASSWORD": "test-only",
            **overrides,
        }
        with patch.dict(os.environ, environment, clear=True), patch("dotenv.load_dotenv"):
            return runpy.run_path(str(Path(__file__).with_name("settings.py")))

    def test_production_defaults(self):
        settings = self.load()
        self.assertFalse(settings["DEBUG"])
        self.assertTrue(settings["CSRF_COOKIE_SECURE"])
        self.assertTrue(settings["SESSION_COOKIE_SECURE"])
        self.assertTrue(settings["SECURE_SSL_REDIRECT"])
        self.assertEqual(settings["ALLOWED_HOSTS"], ["localhost", "127.0.0.1"])
        database = settings["DATABASES"]["default"]
        self.assertEqual(database["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(database["PORT"], "5432")

    def test_missing_required_values(self):
        for key in ("DJANGO_SECRET_KEY", "DJANGO_ALLOWED_HOSTS", "DB_PASSWORD", "DB_NAME"):
            with self.subTest(key=key), self.assertRaisesRegex(ImproperlyConfigured, key):
                self.load(**{key: ""})

    def test_local_checks_before_database_setup(self):
        settings = self.load(DJANGO_DEBUG="true", DB_PASSWORD="")
        self.assertFalse(settings["SECURE_SSL_REDIRECT"])
        self.assertEqual(settings["DATABASES"]["default"]["PASSWORD"], "")
        self.assertEqual(settings["EMAIL_BACKEND"], "django.core.mail.backends.filebased.EmailBackend")

    def test_resend_is_explicit_and_uses_starttls_in_development(self):
        settings = self.load(DJANGO_DEBUG="true", EMAIL_DELIVERY="resend",
                             RESEND_API_KEY="test-only", DEFAULT_FROM_EMAIL="hello@example.org")
        self.assertEqual(settings["EMAIL_BACKEND"], "django.core.mail.backends.smtp.EmailBackend")
        self.assertEqual(settings["EMAIL_HOST"], "smtp.resend.com")
        self.assertEqual(settings["EMAIL_PORT"], 587)
        self.assertTrue(settings["EMAIL_USE_TLS"])
        self.assertEqual(settings["EMAIL_HOST_USER"], "resend")
        self.assertEqual(settings["EMAIL_HOST_PASSWORD"], "test-only")
        self.assertEqual(settings["DEFAULT_FROM_EMAIL"], "hello@example.org")

    def test_missing_resend_configuration(self):
        with self.assertRaisesRegex(ImproperlyConfigured, "RESEND_API_KEY"):
            self.load(EMAIL_DELIVERY="resend")
        with self.assertRaisesRegex(ImproperlyConfigured, "DEFAULT_FROM_EMAIL"):
            self.load(EMAIL_DELIVERY="resend", RESEND_API_KEY="test-only")
