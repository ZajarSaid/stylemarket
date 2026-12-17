from smtplib import SMTPAuthenticationError
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.contrib.admin.models import LogEntry
from django.utils import timezone
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import User


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AccessTests(TestCase):
    email = "seller@example.org"
    password = "Maple!Window234"

    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.csrf = self.client.get("/api/v1/auth/csrf/").json()["csrf_token"]

    def post(self, action, **data):
        return self.client.post(f"/api/v1/auth/{action}/", data, format="json",
                                HTTP_X_CSRFTOKEN=self.csrf)

    def login(self):
        self.user = User.objects.create_user(self.email, self.password)
        result = self.post("login", email=self.email, password=self.password)
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.cookies["sm_refresh"]["httponly"])
        self.access = result.json()["access_token"]
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + self.access)

    def me(self):
        return self.client.get("/api/v1/me/")

    def test_register_verify_login(self):
        self.assertEqual(self.post("register", email=self.email, is_staff=True).status_code, 400)
        self.assertEqual(self.post("register", email=self.email).status_code, 202)
        self.assertEqual(self.post("login", email=self.email, password=self.password).status_code, 401)
        code = mail.outbox[0].body.split("#verify=")[1].split()[0]
        data = dict(token=code, display_alias="Example", new_password=self.password)
        self.assertEqual(self.post("verify", **data).status_code, 204)
        self.assertEqual(self.post("verify", **data).status_code, 400)
        login = self.post("login", email=self.email, password=self.password)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + login.json()["access_token"])
        self.assertEqual(self.me().json()["roles"], ["applicant"])
        self.assertNotIn("password", self.me().json())

    def test_mail_failure_keeps_credentials_and_recipient_private(self):
        failure = SMTPAuthenticationError(535, b"private provider reply")
        with patch("accounts.services.send_mail", side_effect=failure), self.assertLogs(
            "accounts.services", level="ERROR"
        ) as logs:
            result = self.post("register", email=self.email)
        self.assertEqual(result.status_code, 202)
        self.assertNotIn("private provider reply", str(logs.output))
        self.assertNotIn(self.email, str(logs.output))
        self.assertEqual(self.post("register", email=self.email).status_code, 202)
        self.assertEqual(len(mail.outbox), 1)

    def test_csrf_and_missing_access(self):
        self.assertEqual(self.me().status_code, 401)
        for action in ("login", "logout", "refresh", "register", "password/reset"):
            self.assertEqual(self.client.post(f"/api/v1/auth/{action}/").status_code, 403)

    def test_refresh_replay_revokes_session(self):
        self.login()
        old = self.client.cookies["sm_refresh"].value
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + old)
        self.assertEqual(self.me().status_code, 401)
        fresh = self.post("refresh").json()["access_token"]
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + fresh)
        self.assertEqual(self.me().status_code, 200)
        self.client.cookies["sm_refresh"] = old
        self.assertEqual(self.post("refresh").status_code, 401)
        self.assertEqual(self.me().status_code, 401)

    def test_logout(self):
        self.login()
        self.assertEqual(self.post("logout").status_code, 204)
        self.assertEqual(self.me().status_code, 401)
        self.assertEqual(self.post("refresh").status_code, 401)

    def test_expired_reset_does_not_change_password(self):
        self.login()
        self.post("password/reset", email=self.email)
        code = mail.outbox[0].body.split("#reset=")[1].split()[0]
        self.user.email_actions.update(expires_at=timezone.now())
        response = self.post("password/reset/confirm", token=code, new_password="Expired-Peach-123")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.me().status_code, 200)

    def test_invalid_token_and_wrong_origin(self):
        self.login()
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid")
        self.assertEqual(self.me().status_code, 401)
        response = self.client.post("/api/v1/auth/refresh/", HTTP_X_CSRFTOKEN=self.csrf,
                                    HTTP_ORIGIN="https://example.invalid")
        self.assertEqual(response.status_code, 403)

    def test_password_reset(self):
        self.login()
        self.post("password/reset", email=self.email)
        code = mail.outbox[0].body.split("#reset=")[1].split()[0]
        data = dict(token=code, new_password="Summer-Window!5")
        self.assertEqual(self.post("password/reset/confirm", **data).status_code, 204)
        self.assertEqual(self.post("password/reset/confirm", **data).status_code, 400)
        self.assertEqual(self.me().status_code, 401)
        self.assertEqual(self.post("login", email=self.email, password=data["new_password"]).status_code, 200)

    def test_password_change(self):
        self.login()
        data = dict(current_password=self.password, new_password="123")
        self.assertEqual(self.post("password/change", **data).status_code, 400)
        data["new_password"] = "Secure-Peach-938"
        self.assertEqual(self.post("password/change", **data).status_code, 204)
        self.assertEqual(self.post("refresh").status_code, 401)

    def test_admin_deactivation_and_no_session_resurrection(self):
        self.login()
        url = f"/api/v1/admin/users/{self.user.pk}/"
        self.assertEqual(self.client.patch(url, {"active": False}, format="json").status_code, 403)
        admin = APIClient()
        admin.force_authenticate(User.objects.create_superuser("owner@example.org", self.password))
        for active in (False, True):
            self.assertEqual(admin.patch(url, {"active": active}, format="json").status_code, 200)
            self.assertEqual(self.me().status_code, 401)
        self.assertEqual(LogEntry.objects.filter(object_id=str(self.user.pk)).count(), 2)
