from io import BytesIO

from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.test import TestCase
from PIL import Image
from rest_framework.test import APIClient

from accounts.models import User
from catalog.models import Category
from catalog.services import save_collection, save_product, transition
from stores.models import Media
from stores.services import create_store


class DiscoveryTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user("never-public@example.org")
        self.owner.groups.add(Group.objects.get(name="seller"))
        self.store = create_store(self.owner, "Demo Studio")
        self.store.public_contact = "sales@example.org"
        self.store.save()
        self.category = Category.objects.get(slug="shirts")
        self.live = self.add("Shirt", 30000)
        self.draft = self.add("Draft", 5000, publish=False)
        self.shop = f"/api/v1/stores/{self.store.slug}/"
        self.url = "/api/v1/products/"

    def test_directory_search_filters_and_rating_privacy(self):
        from django.utils import timezone
        from stores.models import StoreRating
        url = "/api/v1/stores/?"
        self.client.force_authenticate(self.owner)
        data = {"audiences": ["men", "kids"], "brands": "Cloud", "location": "Arusha"}
        profile = "/api/v1/seller/store/"
        self.assertEqual(self.client.patch(profile, data, format="json").status_code, 200)
        self.assertEqual(self.client.patch(profile, {"rating": 5}, format="json").status_code, 400)
        self.client.force_authenticate(None)
        for query, count in (("q=Cloud&audience=men&location=Arusha", 1), ("q=Draft", 0),
                             ("q=Shirt&category=bags&category=shirts", 1), ("audience=women", 0),
                             ("min_rating=3.5", 0), ("location=Moshi", 0)):
            self.assertEqual(self.client.get(url+query).json()["count"], count, query)
        for query in ("min_rating=nan", "sort=bad", "audience=bad"):
            self.assertEqual(self.client.get(url+query).status_code, 400)
        customer = User.objects.create_user("reviewer@example.org", email_verified_at=timezone.now())
        customer.groups.add(Group.objects.get(name="customer"))
        StoreRating.objects.create(store=self.store, customer=customer, score=4)
        row = self.client.get(url+"min_rating=4").json()["results"][0]
        self.assertEqual(row["rating"], 4)
        self.assertEqual(row["rating_count"], 1)
        self.assertNotIn(customer.email, str(row))
        self.assertEqual(self.client.get(url+"min_rating=4.5").json()["count"], 0)
        filters = "/api/v1/store-filters/"
        self.assertEqual(self.client.get(filters).json()["locations"][0]["location"], "Arusha")
        self.store.active = False
        self.store.save()
        self.assertEqual(self.client.get(filters).json(), {"locations": [], "categories": []})

    def test_optional_store_identity(self):
        url = "/api/v1/seller/store/"
        self.assertEqual(self.client.get(self.shop).json()["specialty"], "")
        self.client.force_authenticate(self.owner)
        fields = {"specialty": "Menswear", "location": "Dar es Salaam, TZ"}
        self.assertEqual(self.client.patch(url, fields, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url, {"location": "x" * 101}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(url, {"specialty": "x" * 81}, format="json").status_code, 400)
        for key, value in fields.items():
            self.assertEqual(self.client.get(self.shop).json()[key], value)
        self.assertEqual(self.client.patch(url, {"location": ""}, format="json").json()["location"], "")

    def add(self, title, price, publish=True):
        buffer = BytesIO()
        Image.new("RGB", (12, 12)).save(buffer, "JPEG")
        photo = Media.objects.create(store=self.store, alt=title,
                                     file=ContentFile(buffer.getvalue(), name="image.jpg"))
        product = save_product(self.store, {
            "title": title, "price": price, "category": self.category, "image_ids": [photo.pk],
            "variants": [{"size": "S", "color": "red", "available": True},
                         {"size": "L", "color": "blue", "available": False}],
        })
        if publish:
            transition(self.store, product.pk, "publish")
        return product

    def test_listing_detail_and_media_visibility(self):
        result = self.client.get(self.url).json()
        self.assertEqual(result["count"], 1)
        detail = self.client.get(self.url + str(self.live.pk) + "/").json()
        self.assertNotIn(self.owner.email, str(detail))
        self.assertEqual(detail["public_contact"], self.store.public_contact)
        self.assertEqual(len(detail["variants"]), 2)
        url = detail["images"][0]["url"]
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(self.url + str(self.draft.pk) + "/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/media/{self.draft.images.get().media_id}/").status_code, 404)
        transition(self.store, self.live.pk, "archive")
        self.assertEqual(self.client.get(url).status_code, 404)
        transition(self.store, self.live.pk, "publish")
        transition(self.store, self.live.pk, "delete")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(self.url).json()["count"], 0)

    def test_filters_must_match_one_variant(self):
        for filters, expected in (
            ("size=S&color=Blue", 0), ("color=blue&available=true", 0),
            ("size=L&available=false", 1), ("available=false", 0),
            ("size=s&color=RED&available=true", 1), ("min_price=31000", 0),
            ("q=studio&category=shirts&max_price=30000", 1), ("store=unknown", 0),
        ):
            self.assertEqual(self.client.get(self.url + "?" + filters).json()["count"], expected, filters)
        for filters in ("collection=xyz", "min_price=9&max_price=2", "sort=nope", "available=bad"):
            self.assertEqual(self.client.get(self.url + "?" + filters).status_code, 400)

    def test_store_and_collection_visibility(self):
        other = self.add("Second", 10000)
        show = save_collection(self.store, {"name": "Featured", "product_ids": [self.live.pk, other.pk]})
        save_collection(self.store, {"name": "Secret", "product_ids": [self.draft.pk]})
        data = self.client.get(self.shop).json()
        self.assertEqual(data["product_count"], 2)
        self.assertEqual(data["categories"], ["shirts"])
        self.assertNotIn(self.owner.email, str(data))
        self.assertEqual([c["name"] for c in data["collections"]], ["Featured"])
        rows = self.client.get(self.url + f"?collection={show.pk}").json()["results"]
        self.assertEqual([p["title"] for p in rows], ["Shirt", "Second"])
        self.assertEqual(self.client.get("/api/v1/stores/?category=bags").json()["count"], 0)
        self.assertEqual(self.client.get("/api/v1/stores/?category=shirts&q=studio").json()["count"], 1)

    def test_hidden_store_and_inactive_owner(self):
        self.store.cover_id = self.draft.images.get().media_id
        self.store.save()
        url = self.client.get(self.shop).json()["cover_url"]
        self.assertEqual(self.client.get(url).status_code, 200)
        for store_active, owner_active in ((False, True), (True, False)):
            self.store.active = store_active
            self.store.save()
            self.owner.is_active = owner_active
            self.owner.save()
            self.assertEqual(self.client.get(self.shop).status_code, 404)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.get(self.url).json()["count"], 0)

    def test_pagination_and_constant_queries(self):
        self.add("Cheaper", 10000)
        self.add("Pricier", 90000)
        with self.assertNumQueries(4):
            result = self.client.get(self.url + "?sort=price_asc&page_size=2").json()
        self.assertEqual(result["count"], 3)
        self.assertEqual([p["title"] for p in result["results"]], ["Cheaper", "Shirt"])
        self.assertTrue(result["next"])
        with self.assertNumQueries(2):
            self.assertEqual(self.client.get("/api/v1/stores/").status_code, 200)
        self.assertEqual(self.client.get(self.url + "?sort=price_desc").json()["results"][0]["title"], "Pricier")
