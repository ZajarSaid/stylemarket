from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from catalog.models import Category, Product
from stores.services import create_store


class ToolTests(TestCase):
    base = "/api/v1/admin/"

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser("staff@example.org", "Example-test!523")
        self.owner = User.objects.create_user("seller@example.org", display_alias="Studio seller")
        self.owner.groups.add(Group.objects.get(name="seller"))
        self.customer = User.objects.create_user("reader@example.org", email_verified_at=timezone.now())
        self.customer.groups.add(Group.objects.get(name="customer"))
        self.customer.contact_set.create(ciphertext=b"")
        self.store = create_store(self.owner, "Studio")
        self.url = "/api/v1/stores/" + self.store.slug + "/"
        self.item = Product.objects.create(store=self.store, category=Category.objects.first(), title="Blazer",
                                           price=2000, state="published", published_at=timezone.now())
        self.client.force_authenticate(self.admin)

    def test_category_history_and_limits(self):
        url = self.base + "categories/"
        data = self.client.post(url, {"name": "New hats"}, format="json").json()
        detail = url + data["id"] + "/"
        self.assertEqual(self.client.patch(detail, {"name": "Caps"}, format="json").json()["slug"], "new-hats")
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertEqual(self.client.delete(url + str(self.item.category_id) + "/").status_code, 400)
        self.assertEqual(self.client.get(self.base+"history/").json()["count"], 3)
        self.client.force_authenticate(self.customer)
        for page in ("history", "categories", "activity", "users"):
            self.assertEqual(self.client.get(self.base+page+"/").status_code, 403)

    def test_search_profiles_activity_and_settings(self):
        for path in ("users/?q=studio", "products/?q=blaz", "stores/?q=Studio"):
            self.assertEqual(self.client.get(self.base+path).json()["count"], 1)
        data = self.client.get(self.base+f"users/{self.owner.pk}/profile/").json()
        self.assertNotIn(self.owner.email, str(data))
        self.assertEqual(data["store"]["products"], 1)
        self.assertEqual(len(self.client.get(self.base+"activity/?days=14").json()), 14)
        self.assertEqual(self.client.get(self.base+"activity/?days=0").status_code, 400)
        self.assertEqual(self.client.patch(self.base+"profile/", {"display_alias": "Staff"}, format="json").status_code, 200)
        self.assertEqual(self.client.patch(self.base+"profile/", {"is_staff": True}, format="json").status_code, 400)
        self.client.patch(self.base+"settings/", {"location_filter": False}, format="json")
        self.assertEqual(self.client.get("/api/v1/stores/?location=Unknown").json()["count"], 1)

    def test_deferred_features_are_unavailable(self):
        for flag in ("reviews", "badges"):
            self.assertEqual(self.client.patch(self.base+"settings/", {flag: True}, format="json").status_code, 400)
        self.assertNotIn("badge", self.client.get(self.url).json())
        self.client.force_authenticate(self.customer)
        self.assertEqual(self.client.post(self.url+"reviews/", {"score": 5}, format="json").status_code, 404)

    def test_read_receipts(self):
        self.client.force_authenticate(self.customer)
        thread = self.client.post(f"/api/v1/products/{self.item.id}/inquiries/", {"body":"hello"}, format="json").json()
        path = f"/api/v1/inquiries/{thread['id']}/"
        self.assertFalse(thread["unread"])
        self.client.force_authenticate(self.owner)
        data = self.client.get(path).json()
        self.assertTrue(data["unread"])
        read = {"through": data["messages"][0]["id"]}
        self.assertEqual(self.client.post(path+"read/", read, format="json").status_code, 204)
        self.assertFalse(self.client.get(path).json()["unread"])
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(path+"read/", read, format="json").status_code, 404)
