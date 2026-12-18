from io import StringIO
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command, CommandError
from django.db import connection
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import User


@override_settings(DEBUG=True, ENABLE_DEMO_DATA=True,
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class DemoTests(TestCase):
    password = "OnlyForTesting!457"

    def seed(self, password=password):
        output = StringIO()
        with patch.dict("os.environ", DEMO_SELLER_PASSWORD=password):
            call_command("seed_demo", stdout=output)
        self.assertNotIn(self.password, output.getvalue())

    def test_local_verified_logins_and_roles(self):
        self.seed()
        self.assertEqual(User.objects.count(), 4)
        for user in User.objects.all():
            self.assertIsNotNone(user.email_verified_at)
            self.assertFalse(user.is_staff or user.is_superuser)
            client = APIClient(enforce_csrf_checks=True)
            csrf = client.get("/api/v1/auth/csrf/").json()["csrf_token"]
            response = client.post("/api/v1/auth/login/", {
                "email": user.email, "password": self.password,
            }, format="json", HTTP_X_CSRFTOKEN=csrf)
            self.assertEqual(response.status_code, 200)
            client.credentials(HTTP_AUTHORIZATION="Bearer " + response.json()["access_token"])
            role = "applicant" if user.email.startswith("pending@") else "seller"
            self.assertEqual(client.get("/api/v1/me/").json()["roles"], [role])
        self.assertFalse(mail.outbox)

    def test_repeat_preserves_changes_and_admin(self):
        admin = User.objects.create_superuser("owner@example.org", self.password)
        self.seed()
        user = User.objects.get(email="seller1@stylemarket.test")
        user.is_active = False
        user.save()
        user.groups.clear()
        before = list(User.objects.order_by("pk").values())
        self.seed("Another-Password!52")
        self.assertEqual(before, list(User.objects.order_by("pk").values()))
        self.assertFalse(user.groups.exists())
        admin.refresh_from_db()
        self.assertTrue(admin.is_superuser)

    def test_refuses_non_demo_collision_and_rolls_back(self):
        user = User.objects.create_user("pending@stylemarket.test")
        with self.assertRaisesRegex(CommandError, "conflict"):
            self.seed()
        self.assertEqual(User.objects.get(), user)
        self.assertFalse(user.groups.exists())

    def test_requires_local_debug_and_explicit_opt_in(self):
        for flag in ("DEBUG", "ENABLE_DEMO_DATA"):
            with self.settings(**{flag: False}), self.assertRaises(CommandError):
                self.seed()
        with patch.dict(connection.settings_dict, HOST="db.example.org"), self.assertRaises(CommandError):
            self.seed()
        self.assertFalse(User.objects.exists())

    def test_missing_or_weak_password(self):
        for password in ("", "123"):
            with self.assertRaises(CommandError):
                self.seed(password)
        self.assertFalse(User.objects.exists())

    def test_phase6_local_roles_and_repeat(self):
        self.seed()
        admin = User.objects.create_superuser("owner@example.org", self.password)
        with patch.dict("os.environ", DEMO_ADMIN_PASSWORD=self.password,
                        DEMO_SELLER1_PASSWORD="Local-Test-Alpha", DEMO_SELLER2_PASSWORD="Local-Test-Beta"):
            for _ in range(2):
                call_command("seed_demo", phase6=True, stdout=StringIO())
        reviewer = User.objects.get(email="admin@stylemarket.test")
        self.assertTrue(reviewer.is_staff and reviewer.has_perm("stores.review_application"))
        self.assertFalse(reviewer.is_superuser or reviewer.has_perm("accounts.change_user"))
        self.assertTrue(User.objects.get(email="seller1@stylemarket.test").check_password("Local-Test-Alpha"))
        self.assertTrue(User.objects.get(email="seller2@stylemarket.test").check_password("Local-Test-Beta"))
        self.assertTrue(User.objects.get(email="seller3@stylemarket.test").check_password(self.password))
        self.assertEqual(User.objects.get(pk=admin.pk).password, admin.password)
        self.assertFalse(mail.outbox)
