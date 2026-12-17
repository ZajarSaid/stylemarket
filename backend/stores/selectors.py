from django.contrib.postgres.expressions import ArraySubquery
from django.db.models import Count, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce

from catalog.models import Product
from subscriptions.models import Follow
from .models import Store


def visible_stores():
    return Store.objects.filter(active=True, owner__is_active=True, owner__groups__name="seller")


def published():
    return Product.objects.filter(state="published", deleted_at=None, published_at__isnull=False)


def count_for_store(rows):
    counts = rows.order_by().values("store_id").annotate(n=Count("pk")).values("n")
    return Coalesce(Subquery(counts), Value(0))


def store_cards():
    products = published().filter(store_id=OuterRef("pk"))
    followers = Follow.objects.filter(store_id=OuterRef("pk"), user__is_active=True,
                                      user__email_verified_at__isnull=False, user__groups__name="customer")
    return visible_stores().annotate(
        follower_count=count_for_store(followers),
        product_count=count_for_store(products),
        categories=ArraySubquery(products.order_by("category__slug").values("category__slug").distinct()),
    )
