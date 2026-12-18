"""Run transaction-safe local tests without granting the role CREATEDB."""

import os
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

import django
from django.conf import settings
from django.core.management import call_command
from django.db import connection, transaction
from django.test.utils import override_settings, setup_test_environment


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    if not settings.DEBUG or connection.settings_dict["HOST"] not in (
        "localhost", "127.0.0.1", "::1",
    ):
        raise SystemExit("This check requires local development settings.")

    setup_test_environment()
    schema = "check_" + uuid4().hex
    # Only run transaction-safe suites on this connection.
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(f'CREATE SCHEMA "{schema}"')
            cursor.execute(f'SET LOCAL search_path TO "{schema}"')
            cursor.execute("SELECT current_schema()")
            if cursor.fetchone()[0] != schema or connection.introspection.table_names():
                raise RuntimeError("Expected a new empty schema.")
        call_command("migrate", interactive=False, verbosity=0)
        suite = unittest.TestSuite()
        for domain in ("accounts", "stores", "catalog", "subscriptions", "engagement", "administration", "customers", "notifications"):
            suite.addTests(unittest.defaultTestLoader.discover(
                str(settings.BASE_DIR / domain / "tests"), top_level_dir=str(settings.BASE_DIR)
            ))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName("config.test_settings"))
        # Django closes the connection after each TestCase class. The outer
        # transaction must stay open until every class has finished.
        with TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder), \
                patch.object(connection, "close", return_value=None):
            result = unittest.TextTestRunner(verbosity=2).run(suite)
        transaction.set_rollback(True)

    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_namespace WHERE nspname=%s", [schema])
        if cursor.fetchone():
            raise RuntimeError("Test schema rollback failed.")
    print("Test schema rollback verified.")
    return not result.wasSuccessful()


if __name__ == "__main__":
    raise SystemExit(main())
