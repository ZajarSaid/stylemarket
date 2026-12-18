import os
from datetime import timedelta
from io import BytesIO, StringIO
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from accounts.models import User
from catalog.models import Product, Category, Collection, Variant
from stores.models import Store, Media
from stores.services import create_store


class CatalogTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("seller@example.org")
        self.other = User.objects.create_user("other@example.org")
        Group.objects.get(name="seller").user_set.add(self.owner, self.other)
        self.store = create_store(self.owner, "One")
        self.foreign = create_store(self.other, "Two")
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.base = "/api/v1/seller/"
        self.products = self.base + "products/"
        self.data = {
            "category_id": str(Category.objects.first().pk), "title": "Shirt", "price": "25000",
            "variants": [{"color": "Green", "size": "M", "available": True}],
        }

    def upload(self):
        buffer = BytesIO()
        Image.new("RGB", (32, 32)).save(buffer, "PNG")
        file = SimpleUploadedFile("photo.png", buffer.getvalue(), "image/png")
        response = self.client.post(self.base + "media/", {"file": file, "alt": "Green shirt"})
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()["id"]

    def create(self):
        result = self.client.post(self.products, self.data, format="json")
        self.assertEqual(result.status_code, 201, result.content)
        return self.products + result.json()["id"] + "/"

    def test_first_publication_only(self):
        from notifications.models import Event
        url = self.create()
        self.client.patch(url, {"image_ids": [self.upload()]}, format="json")
        for action in ["publish", "publish", "archive", "publish"]:
            self.assertEqual(self.client.post(url + action + "/").status_code, 200)
        self.assertEqual(Event.objects.get().purpose, "arrival")

    def test_lifecycle(self):
        url = self.create()
        self.assertEqual(self.client.post(url + "publish/").status_code, 409)
        ids = [self.upload(), self.upload()]
        update = self.client.patch(url, {"image_ids": ids}, format="json").json()
        self.assertEqual(update["image_ids"], ids)
        self.assertEqual(self.client.post(url + "publish/").json()["state"], "published")
        self.assertEqual(self.client.patch(url, {"image_ids": []}, format="json").status_code, 409)
        self.assertEqual(self.client.get(url).json()["image_ids"], ids)
        option = update["variants"][0]["id"]
        result = self.client.patch(url + f"variants/{option}/", {"available": False}, format="json")
        self.assertFalse(result.json()["available"])
        listing = self.client.get(self.products + "?q=shirt&available=false&state=published").json()
        self.assertEqual(listing["summary"]["sold_out"], 1)
        self.assertEqual(listing["count"], 1)
        self.assertEqual(self.client.post(url + "archive/").json()["state"], "archived")
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertIsNotNone(Product.objects.get().deleted_at)

    def test_cross_store_ids_and_suspension(self):
        mine = self.create()
        photo = self.upload()
        variant = Variant.objects.get()
        self.client.force_authenticate(self.other)
        theirs = self.create()
        self.assertEqual(self.client.get(self.base + f"media/{photo}/").status_code, 404)
        self.assertEqual(self.client.get(mine).status_code, 404)
        self.assertEqual(self.client.delete(mine).status_code, 404)
        self.assertEqual(self.client.post(mine + "publish/").status_code, 404)
        self.assertEqual(self.client.patch(mine, {"price": "12"}).status_code, 404)
        self.assertEqual(self.client.patch(theirs + f"variants/{variant.pk}/", {"available": False},
                                           format="json").status_code, 404)
        for data in ({"image_ids": [photo]}, {"variants": [{"id": str(variant.pk), "available": False}]}):
            self.assertEqual(self.client.patch(theirs, data, format="json").status_code, 400)
        self.assertEqual(self.client.patch(self.base + "store/", {"cover_id": photo}).status_code, 400)
        payload = {"name": "Cross", "product_ids": [str(variant.product_id)]}
        self.assertEqual(self.client.post(self.base + "collections/", payload, format="json").status_code, 400)
        self.assertFalse(Collection.objects.exists())
        self.foreign.active = False
        self.foreign.save()
        self.assertEqual(self.client.get(self.products).status_code, 404)

    def test_collection_and_profile(self):
        ids = [self.create().split("/")[-2] for _ in range(2)]
        collections = self.base + "collections/"
        result = self.client.post(collections, {"name": "Spring", "product_ids": ids}, format="json").json()
        self.assertEqual(result["product_ids"], ids)
        path = collections + result["id"] + "/"
        self.assertEqual(self.client.patch(path, {"product_ids": ids[::-1]}, format="json").json()["product_ids"], ids[::-1])
        photo = self.upload()
        update = self.client.patch(self.base + "store/", {"name": "One TZ", "logo_id": photo}, format="json")
        self.assertEqual(update.json()["logo_id"], photo)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(path, {"name": "Other"}).status_code, 404)

    def test_invalid_input(self):
        for data in ({"currency": "USD"}, {"price": 0}, {"state": "published"}, {"store": str(self.foreign.pk)},
                     {"variants": []}, {"variants": [{"available": True, "size": "S"},
                                                      {"available": False, "size": "s"}]}):
            self.assertEqual(self.client.post(self.products, self.data | data, format="json").status_code, 400)
        self.assertFalse(Product.objects.exists())
        fake = SimpleUploadedFile("fake.jpg", b"invalid", "image/jpeg")
        self.assertEqual(self.client.post(self.base + "media/", {"file": fake, "alt": "Bad"}).status_code, 400)
        self.assertFalse(Media.objects.exists())

    def test_prune_protects_recent_and_linked_uploads(self):
        old, linked, recent = self.upload(), self.upload(), self.upload()
        Media.objects.filter(pk__in=[old, linked]).update(created_at=timezone.now()-timedelta(days=2))
        self.store.logo_id = linked
        self.store.save()
        call_command("prune_media", stdout=StringIO())
        self.assertEqual(Media.objects.count(), 3)
        with self.captureOnCommitCallbacks(execute=True):
            call_command("prune_media", apply=True, stdout=StringIO())
        self.assertFalse(Media.objects.filter(pk=old).exists())
        self.assertEqual(Media.objects.filter(pk__in=[linked, recent]).count(), 2)

    @override_settings(DEBUG=True, ENABLE_DEMO_DATA=True)
    def test_repeat_demo(self):
        with patch.dict(os.environ, DEMO_SELLER_PASSWORD="Demo-only-random-485"):
            for _ in range(2):
                call_command("seed_demo", catalog=True, stdout=StringIO())
        self.assertEqual(Store.objects.count(), 5)
        self.assertEqual(Product.objects.count(), 9)
        self.assertEqual(Media.objects.count(), 9)
        self.assertEqual(Collection.objects.count(), 3)
