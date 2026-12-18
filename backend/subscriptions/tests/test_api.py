from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from stores.services import create_store
from subscriptions.models import Follow


class FollowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user("seller@example.org")
        self.seller.groups.add(Group.objects.get(name="seller"))
        self.store = create_store(self.seller, "Studio")
        self.user = User.objects.create_user("customer@example.org", email_verified_at=timezone.now())
        self.user.groups.add(Group.objects.get(name="customer"))
        self.user.contact_set.create(ciphertext=b"")
        self.base = "/api/v1/me/follows/"
        self.url = self.base + self.store.slug + "/"

    def test_private_membership_and_counts(self):
        self.client.force_authenticate(self.user)
        for _ in range(2):
            result = self.client.put(self.url, {}, format="json")
            self.assertEqual(result.status_code, 200)
            self.assertFalse(result.json()["alerts_enabled"])
        self.assertEqual(Follow.objects.count(), 1)
        listing = self.client.get(self.base).json()
        self.assertEqual(listing["results"][0]["follower_count"], 1)
        another = User.objects.create_user("another@example.org", email_verified_at=timezone.now())
        another.groups.add(Group.objects.get(name="customer"))
        another.contact_set.create(ciphertext=b"")
        self.client.force_authenticate(another)
        self.assertEqual(self.client.get(self.base).json()["count"], 0)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(Follow.objects.get().user, self.user)
        self.client.force_authenticate(self.user)
        for _ in range(2):
            self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertFalse(Follow.objects.exists())

    def test_guests_sellers_unverified_and_inactive_cannot_follow(self):
        self.assertEqual(self.client.put(self.url).status_code, 401)
        self.client.force_authenticate(self.seller)
        self.assertEqual(self.client.put(self.url).status_code, 403)
        self.client.force_authenticate(self.user)
        self.user.is_active = False
        self.assertEqual(self.client.put(self.url).status_code, 403)
        self.user.is_active = True
        self.user.contact_set.all().delete()
        self.assertEqual(self.client.put(self.url).status_code, 403)
        self.assertFalse(Follow.objects.exists())

    def test_no_consent_injection_and_suspended_store(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.put(self.url, {"alerts_enabled": True}, format="json").status_code, 400)
        self.client.put(self.url, {}, format="json")
        self.store.active = False
        self.store.save()
        self.assertEqual(self.client.get(self.base).json()["count"], 0)
        self.assertEqual(self.client.put(self.url, {}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertFalse(Follow.objects.exists())
