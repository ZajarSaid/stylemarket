from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import ValidationError

from notifications.services import record, restock
from stores.models import Store
from stores.services import Conflict, owned_media
from .models import Collection, CollectionItem, Image, Product, Variant


def lock_store(store):
    return get_object_or_404(Store.objects.select_for_update(), pk=store.pk, active=True)


def current_product(store, pk):
    return get_object_or_404(Product, store=store, pk=pk, deleted_at=None)


def replace_variants(product, rows):
    ids = [row["id"] for row in rows if "id" in row]
    existing = set(product.variants.values_list("id", flat=True))
    if len(ids) != len(set(ids)) or not set(ids).issubset(existing):
        raise ValidationError({"variants": ["Choose options from this product only."]})
    product.variants.all().delete()
    Variant.objects.bulk_create([Variant(product=product, **row) for row in rows])


def check_publication(product):
    if not product.images.exists() or not product.variants.exists():
        raise Conflict("Add at least one photo and one option before publishing.")


@transaction.atomic
def save_product(store, data, pk=None):
    lock_store(store)
    product = current_product(store, pk) if pk else Product(store=store)
    was_available = bool(pk and product.variants.filter(available=True).exists())
    variants = data.pop("variants", None)
    image_ids = data.pop("image_ids", None)
    for key, value in data.items():
        setattr(product, key, value)
    product.save()
    if variants is not None:
        replace_variants(product, variants)
    if image_ids is not None:
        files = owned_media(store, image_ids)
        product.images.all().delete()
        Image.objects.bulk_create([
            Image(product=product, media=media, position=i) for i, media in enumerate(files)
        ])
    if product.state == "published":
        check_publication(product)
        restock(product, was_available)
    return product


@transaction.atomic
def transition(store, pk, action):
    lock_store(store)
    product = current_product(store, pk)
    first = product.published_at is None
    if action == "delete":
        product.deleted_at = timezone.now()
        product.collectionitem_set.all().delete()
    elif action == "publish":
        check_publication(product)
        if product.state == "published":
            return product
        product.state = "published"
        product.published_at = timezone.now()
    elif action == "archive":
        if product.state == "archived":
            return product
        product.state = "archived"
    else:
        raise ValueError("Unsupported product action")
    product.save()
    if first and action == "publish":
        record(product, "arrival")
    return product


@transaction.atomic
def set_availability(store, pk, variant_id, available):
    lock_store(store)
    product = current_product(store, pk)
    was_available = product.variants.filter(available=True).exists()
    option = get_object_or_404(product.variants, pk=variant_id)
    option.available = available
    option.save(update_fields=["available"])
    product.save(update_fields=["updated_at"])
    restock(product, was_available)
    return product


@transaction.atomic
def save_collection(store, data, pk=None):
    lock_store(store)
    collection = get_object_or_404(Collection, store=store, pk=pk) if pk else Collection(store=store)
    if "name" in data:
        collection.name = data["name"]
        collection.slug = slugify(collection.name) or collection.pk.hex
        if Collection.objects.filter(store=store, slug=collection.slug).exclude(pk=pk).exists():
            raise Conflict("Choose a different collection name.")
    collection.save()
    if "product_ids" in data:
        ids = data["product_ids"]
        if Product.objects.filter(store=store, deleted_at=None, pk__in=ids).count() != len(ids):
            raise ValidationError({"product_ids": ["Choose distinct products from this store."]})
        collection.items.all().delete()
        CollectionItem.objects.bulk_create([
            CollectionItem(collection=collection, product_id=key, position=i) for i, key in enumerate(ids)
        ])
    return collection
