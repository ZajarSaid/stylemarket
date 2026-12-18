from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from catalog.models import Category, Product, Variant
from catalog.services import set_availability
from notifications.models import ConsentEvent, Delivery, Event
from notifications.services import dispatch
from stores.services import create_store
from subscriptions.models import Follow


@override_settings(DEBUG=True, ENABLE_DEMO_DATA=True, CONTACT_SECRET="x"*40)
class AlertTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(override_settings(BASE_DIR=self.root))
        owner = User.objects.create_user("owner@example.org")
        owner.groups.add(Group.objects.get(name="seller"))
        self.store = create_store(owner, "Studio")
        self.customer = User.objects.create_user()
        self.customer.groups.add(Group.objects.get(name="customer"))
        self.contact = self.customer.contact_set.create(ciphertext=b"")
        self.follow = Follow.objects.create(user=self.customer, store=self.store)
        self.product = Product.objects.create(store=self.store, title="Shirt", price=500,
            category=Category.objects.first(), state="published", published_at=timezone.now())
        self.variant = Variant.objects.create(product=self.product, available=False)
        self.client = APIClient()
        self.client.force_authenticate(self.customer)
        self.url = "/api/v1/me/consents/restock/"
        self.pref = f"/api/v1/me/follows/{self.store.slug}/alerts/restock/"

    def test_follow_consent_and_retry_after_withdrawal(self):
        self.follow.delete()
        url = self.pref.split("alerts/")[0]
        self.assertEqual(self.client.put(url, {"sms_consent":"old"}, format="json").status_code, 400)
        body = {"sms_consent":"local-v1"}
        self.assertEqual(self.client.put(url, body, format="json").status_code, 200)
        prefs = self.client.get("/api/v1/me/consents/").json()
        for purpose in ("arrival", "restock"):
            self.assertEqual(prefs[purpose]["stores"], [self.store.slug])
        self.client.put(self.url, {"granted":False, "channel":"sms"}, format="json")
        self.client.put(url, body, format="json")
        self.assertFalse(self.client.get("/api/v1/me/consents/").json()["restock"]["granted"])

    def allow(self, enabled=True):
        response = self.client.put(self.url, {"channel":"sms", "policy_version":"local-v1",
                                             "granted":enabled}, format="json")
        self.assertEqual(response.status_code, 200)

    def queue(self):
        self.allow()
        self.assertEqual(self.client.put(self.pref, {"enabled":True}, format="json").status_code, 200)
        for _ in range(2):
            set_availability(self.store, self.product.pk, self.variant.pk, True)
        self.assertEqual(Event.objects.count(), 1)
        return Delivery.objects.get()

    def test_deduplication_and_scoped_unsubscribe(self):
        self.assertEqual(self.client.put(self.pref, {"enabled":True}, format="json").status_code, 400)
        job = self.queue()
        for _ in range(2):
            dispatch(job.pk, self.contact.pk)
        path, = (self.root/".local-sms").glob("alert-*")
        token = path.read_text(encoding="utf8").split("#")[-1].strip()
        self.client.force_authenticate(None)
        for _ in range(2):
            self.assertEqual(self.client.post("/api/v1/unsubscribe/", {"token":token}, format="json").status_code, 204)
        self.assertEqual(ConsentEvent.objects.count(), 2)
        self.assertFalse(ConsentEvent.objects.last().granted)

    def test_retry_then_withdrawal(self):
        job = self.queue()
        with patch("notifications.services.simulate", side_effect=OSError):
            dispatch(job.pk, self.contact.pk)
        job.refresh_from_db()
        self.assertEqual(job.attempts, 1)
        self.assertGreater(job.due, timezone.now())
        self.allow(False)
        job.refresh_from_db()
        self.assertEqual(job.status, "cancelled")

    def test_unfollow_suppresses_queued_job_after_refollow(self):
        job = self.queue()
        self.follow.delete()
        Follow.objects.create(user=self.customer, store=self.store)
        dispatch(job.pk, self.contact.pk)
        job.refresh_from_db()
        self.assertEqual(job.status, "cancelled")
