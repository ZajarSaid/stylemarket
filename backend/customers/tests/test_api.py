from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from customers.models import Challenge, Contact


@override_settings(DEBUG=True, ENABLE_DEMO_DATA=True, CONTACT_SECRET="x" * 40)
class PhoneTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(override_settings(BASE_DIR=self.root))
        self.client = APIClient()
        self.auth = "/api/v1/auth/customer/"
        self.change = "/api/v1/me/contact/"

    def post(self, url, **data):
        return self.client.post(url, data, format="json")

    def challenge(self, phone="+255712345678", change=False):
        result = self.post((self.change if change else self.auth) + "challenges/", phone=phone)
        self.assertEqual(result.status_code, 202)
        self.assertNotIn(phone, str(result.data))
        key = result.json()["challenge_id"]
        return {"challenge_id": key, "code": (self.root / ".local-sms" / (key + ".txt")).read_text()}

    def test_passwordless_login_replay_deactivation_and_change(self):
        proof = self.challenge()
        url = self.auth + "verify/"
        self.assertEqual(self.post(url, **proof).status_code, 200)
        self.assertEqual(self.post(url, **proof).status_code, 400)
        self.assertEqual(self.post(url, **self.challenge()).status_code, 200)
        contact = Contact.objects.get()
        self.assertNotIn(b"712345678", bytes(contact.ciphertext))
        self.assertFalse(contact.user.has_usable_password())
        self.client.force_authenticate(contact.user)
        self.assertFalse(self.client.get("/api/v1/me/consents/").json()["arrival"]["granted"])
        self.client.put("/api/v1/me/consents/arrival/", {"channel":"sms","policy_version":"local-v1",
                                                         "granted":True}, format="json")
        change = self.challenge("+255612345678", True)
        self.assertEqual(self.post(url, **change).status_code, 400)
        self.assertEqual(self.post(self.change + "verify/", **change).status_code, 200)
        self.assertFalse(self.client.get("/api/v1/me/consents/").json()["arrival"]["granted"])
        contact.refresh_from_db()
        self.assertIsNone(contact.lookup)
        self.assertTrue(contact.retired_at)
        contact.user.is_active = False
        contact.user.save()
        self.client.force_authenticate(None)
        self.assertEqual(self.post(url, **self.challenge("+255612345678")).status_code, 400)

    def test_expiry_attempt_cap_supersession_and_csrf(self):
        url = self.auth + "verify/"
        self.assertEqual(APIClient(enforce_csrf_checks=True).post(self.auth+"challenges/").status_code, 403)
        self.assertEqual(self.post(self.auth+"challenges/", phone="123").status_code, 400)
        expired = self.challenge()
        Challenge.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.post(url, **expired).status_code, 400)
        old = self.challenge()
        proof = self.challenge()
        self.assertEqual(self.post(url, **old).status_code, 400)
        for _ in range(5):
            wrong = "111111" if proof["code"] != "111111" else "222222"
            self.assertEqual(self.post(url, **{**proof, "code": wrong}).status_code, 400)
        self.assertEqual(self.post(url, **proof).status_code, 400)
        self.assertFalse(Contact.objects.exists())

    @override_settings(DEBUG=False)
    def test_no_production_simulator(self):
        self.assertEqual(self.post(self.auth+"challenges/", phone="+255712345678").status_code, 403)
