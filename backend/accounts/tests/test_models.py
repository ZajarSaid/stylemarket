from uuid import UUID

from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AccountTests(TestCase):
    def test_email_login_and_deactivation(self):
        user = User.objects.create_user(" Seller@Example.com ", "test-password")
        self.assertIsInstance(user.pk, UUID)
        self.assertEqual(user.email, "seller@example.com")
        self.assertFalse(user.is_staff)
        self.assertEqual(authenticate(email="SELLER@example.com", password="test-password"), user)
        user.is_active = False
        user.save()
        self.assertIsNone(authenticate(email=user.email, password="test-password"))

    def test_duplicate_email_rejected_by_database(self):
        User.objects.create_user("owner@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.bulk_create([User(email="OWNER@example.com")])

    def test_passwordless_customers_have_no_shared_login(self):
        first = User.objects.create_user()
        second = User.objects.create_user()
        self.assertNotEqual(first.pk, second.pk)
        self.assertIsNone(first.email)
        self.assertFalse(first.has_usable_password())
        self.assertIsNone(authenticate(email="", password="anything"))
        with self.assertRaises(ValueError):
            User.objects.create_user(password="test-password")

    def test_superuser_validation(self):
        for field in ("is_active", "is_superuser", "is_staff"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                User.objects.create_superuser("admin@example.com", "test-password", **{field: False})

    def test_admin_login_and_user_management(self):
        admin = User.objects.create_superuser("admin@example.com", "test-password")
        login = self.client.post(reverse("admin:login"), {
            "username": admin.email, "password": "test-password",
        })
        self.assertRedirects(login, reverse("admin:index"))
        self.client.logout()
        login = self.client.post(reverse("admin:login"), {
            "username": admin.email, "password": "test-password",
            "next": reverse("admin:accounts_user_changelist"),
        })
        self.assertRedirects(login, reverse("admin:accounts_user_changelist"))
        self.assertEqual(self.client.get(reverse("admin:accounts_user_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:accounts_user_change", args=[admin.pk])).status_code, 200)
        response = self.client.post(reverse("admin:accounts_user_add"), {
            "email": "new@example.com", "usable_password": "false",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.get(email="new@example.com").has_usable_password())

    def test_nonstaff_cannot_access_admin(self):
        self.client.force_login(User.objects.create_user("seller@example.com"))
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
