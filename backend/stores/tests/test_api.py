from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from stores.models import Application, Store


class SellerApplicationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("applicant@example.org", email_verified_at=timezone.now())
        self.owner.groups.add(Group.objects.get(name="applicant"))
        self.staff = User.objects.create_user("reviewer@example.org", is_staff=True, is_superuser=True)
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = "/api/v1/seller-applications/"

    def apply(self):
        return self.client.post(self.url, {"proposed_name": "Local style"}, format="json")

    def test_approval_is_atomic_and_unique(self):
        response = self.apply()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.apply().status_code, 409)
        review = f"/api/v1/admin/applications/{response.json()['id']}/decision/"
        self.assertEqual(self.client.post(review, {"decision": "approve"}).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/seller/store/").status_code, 403)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get("/api/v1/admin/applications/").json()["count"], 1)
        self.assertEqual(self.client.post(review, {"decision": "approve"}).status_code, 200)
        self.assertEqual(self.client.post(review, {"decision": "approve"}).status_code, 409)
        self.assertEqual(Store.objects.get().owner, self.owner)
        self.assertEqual(Application.objects.get().reviewer, self.staff)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get("/api/v1/seller/store/").status_code, 200)
        self.assertEqual(self.apply().status_code, 403)

    def test_rejection_allows_reapplication(self):
        pk = self.apply().json()["id"]
        url = f"/api/v1/admin/applications/{pk}/decision/"
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(url, {"decision": "reject"}).status_code, 400)
        self.client.post(url, {"decision": "reject", "reason": "Revise name."})
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get("/api/v1/me/seller-application/").json()["reason"], "Revise name.")
        self.assertEqual(self.apply().status_code, 201)
        self.assertFalse(Store.objects.exists())

    def test_unverified_and_staff_without_permission(self):
        self.owner.email_verified_at = None
        self.owner.is_staff = True
        self.owner.save()
        self.assertEqual(self.apply().status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/applications/").status_code, 403)
