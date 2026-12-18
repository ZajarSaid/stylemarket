from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from catalog.models import Category, Product
from stores.services import create_store
from engagement.models import Comment, Report


class InteractionTests(TestCase):
    def user(self, name, role):
        user = User.objects.create_user(name + "@example.org", email_verified_at=timezone.now(),
                                        display_alias=name)
        user.groups.add(Group.objects.get(name=role))
        if role == "customer":
            user.contact_set.create(ciphertext=b"")
        return user

    def setUp(self):
        self.customer = self.user("reader", "customer")
        self.other = self.user("other", "customer")
        self.seller = self.user("owner", "seller")
        self.staff = User.objects.create_superuser("staff@example.org", "Testing!7361")
        self.store = create_store(self.seller, "Studio")
        self.item = Product.objects.create(store=self.store, title="Shirt", price=500,
                                           category=Category.objects.first(), state="published",
                                           published_at=timezone.now())
        self.product = f"/api/v1/products/{self.item.pk}/"
        self.client = APIClient()

    def post(self, url, **data):
        return self.client.post(url, data, format="json")

    def patch(self, url, **data):
        return self.client.patch("/api/v1/admin/" + url + "/", data, format="json")

    def test_review_report_and_counts(self):
        url = self.product + "comments/"
        self.assertEqual(self.post(url, body="test").status_code, 401)
        self.client.force_authenticate(self.customer)
        self.assertEqual(self.post(url, body="x"*601).status_code, 400)
        self.assertEqual(self.post(url, body="ok", state="visible").status_code, 400)
        comment = self.post(url, body="<strong>Hello</strong>").json()
        self.assertEqual(comment["state"], "pending")
        self.assertEqual(self.client.get(url).json()["count"], 0)
        path = "comments/" + comment["id"]
        self.assertEqual(self.patch(path, state="visible", reason="ok").status_code, 403)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.patch(path, state="visible", reason="ok").status_code, 200)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.product).json()["comment_count"], 1)
        self.assertNotIn(self.customer.email, str(self.client.get(url).json()))
        self.client.force_authenticate(self.other)
        for _ in range(2):
            self.assertEqual(self.post("/api/v1/"+path+"/report/", reason="spam").status_code, 204)
        self.assertEqual(Report.objects.count(), 1)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get("/api/v1/admin/comments/?state=reported").json()["count"], 1)
        self.patch(path, state="hidden", reason="spam")
        self.assertTrue(Report.objects.get().resolved)
        self.assertEqual(self.client.get(url).json()["count"], 0)
        self.assertEqual(LogEntry.objects.count(), 2)

    def test_private_thread(self):
        self.client.force_authenticate(self.customer)
        thread = self.post(self.product+"inquiries/", body="Size?").json()
        url = "/api/v1/inquiries/"+thread["id"]+"/"
        other_seller = self.user("second", "seller")
        for outsider in (self.other, other_seller, self.staff):
            self.client.force_authenticate(outsider)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.post(url+"replies/", body="hey").status_code, 404)
        self.client.force_authenticate(self.seller)
        self.assertEqual(self.client.get("/api/v1/seller/inquiries/").json()["count"], 1)
        self.assertEqual(self.client.get("/api/v1/me/inquiries/").status_code, 403)
        self.assertEqual(self.post(url+"replies/", body="Medium").status_code, 201)
        self.client.force_authenticate(self.customer)
        self.assertEqual(self.client.get("/api/v1/me/inquiries/").json()["results"][0]["last_sender"], "seller")
        data = self.client.get(url).json()
        self.assertEqual([m["sender"] for m in data["messages"]], ["customer", "seller"])
        self.assertNotIn("@", str(data))
        self.item.state = "archived"
        self.item.save()
        self.assertEqual(self.post(url+"replies/", body="ok").status_code, 403)
        self.store.active = False
        self.store.save()
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_permissions_holds_and_preferences(self):
        self.client.force_authenticate(self.customer)
        self.assertEqual(self.client.get("/api/v1/admin/statistics/").status_code, 403)
        self.assertEqual(self.patch("settings", rating_filter=False).status_code, 403)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get("/api/v1/admin/statistics/").json()["products"], 1)
        path = f"products/{self.item.pk}"
        self.assertEqual(self.patch(path, hidden=True).status_code, 400)
        self.assertEqual(self.patch(path, hidden=True, reason="review").status_code, 200)
        self.item.save()
        self.assertEqual(self.client.get(self.product).status_code, 404)
        self.assertEqual(self.client.get("/api/v1/admin/products/?state=hidden").json()["count"], 1)
        self.patch(path, hidden=False, reason="cleared")
        self.assertEqual(self.client.get(self.product).status_code, 200)
        self.patch("settings", rating_filter=False)
        self.assertFalse(self.client.get("/api/v1/settings/").json()["rating_filter"])
        self.assertEqual(self.client.get("/api/v1/stores/?min_rating=4").json()["count"], 1)
        self.patch("stores/"+str(self.store.pk), active=False, reason="review")
        self.assertEqual(self.client.get(self.product).status_code, 404)

    def test_status_permission_is_limited(self):
        self.other.is_staff = True
        self.other.save()
        self.other.user_permissions.add(Permission.objects.get(codename="manage_status"))
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/v1/admin/users/?role=seller").json()["count"], 1)
        self.assertEqual(self.patch("users/"+str(self.staff.pk), active=False).status_code, 403)
        self.assertEqual(self.patch("users/"+str(self.customer.pk), active=False).status_code, 200)
        self.assertFalse(self.other.has_perm("accounts.change_user"))

    def test_write_limit(self):
        self.client.force_authenticate(self.customer)
        for _ in range(12):
            self.post(self.product+"comments/", body="hello")
        self.assertEqual(self.post(self.product+"comments/", body="hello").status_code, 429)
        self.assertEqual(Comment.objects.count(), 12)
