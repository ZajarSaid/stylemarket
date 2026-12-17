import uuid

from django.db import models
from django.db.models.functions import Lower

from stores.models import Media, Store


class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store = models.ForeignKey(Store, on_delete=models.PROTECT)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    title = models.CharField(max_length=140)
    description = models.TextField(max_length=3000, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="TZS")
    state = models.CharField(max_length=10, default="draft")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True)
    deleted_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(price__gt=0, currency="TZS"),
                                   name="positive_tzs_price"),
            models.CheckConstraint(condition=models.Q(state__in=["draft", "published", "archived"]),
                                   name="valid_listing_state"),
        ]
        indexes = [models.Index(fields=["store", "state", "-published_at", "id"])]


class Variant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    color = models.CharField(max_length=40, blank=True)
    size = models.CharField(max_length=30, blank=True)
    available = models.BooleanField(default=True)

    class Meta:
        ordering = ["size", "color"]
        constraints = [models.UniqueConstraint(
            "product", Lower("color"), Lower("size"), name="distinct_product_options"
        )]


class Image(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    media = models.ForeignKey(Media, on_delete=models.PROTECT)
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["product", "position"], name="unique_image_position"),
            models.UniqueConstraint(fields=["product", "media"], name="unique_product_media"),
        ]


class Collection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    name = models.CharField(max_length=90)
    slug = models.SlugField(max_length=100)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["store", "slug"], name="store_collection_slug")]


class CollectionItem(models.Model):
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["collection", "product"], name="distinct_members"),
            models.UniqueConstraint(fields=["collection", "position"], name="unique_member_position"),
        ]
