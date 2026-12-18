from django.contrib.postgres.expressions import ArraySubquery
from django.db.models import Avg, Count, F, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce

from catalog.models import Product
from subscriptions.models import Follow
from .models import Store, StoreRating


def visible_stores():
    return Store.objects.filter(active=True, owner__is_active=True, owner__groups__name="seller")


def published():
    return Product.objects.filter(producthold__isnull=True, state="published", deleted_at=None, published_at__isnull=False)


def count_for_store(rows):
    counts = rows.order_by().values("store_id").annotate(n=Count("pk")).values("n")
    return Coalesce(Subquery(counts), Value(0))


def store_cards():
    products = published().filter(store_id=OuterRef("pk"))
    followers = Follow.objects.filter(store_id=OuterRef("pk"), user__is_active=True,
                                      user__contact__retired_at=None, user__contact__isnull=False, user__groups__name="customer")
    ratings = StoreRating.objects.filter(store_id=OuterRef("pk"), customer__is_active=True, state="visible",
                                         customer__groups__name="customer", customer__email_verified_at__isnull=False
                                         ).exclude(customer_id=F("store__owner_id"))
    return visible_stores().annotate(
        rating=Subquery(ratings.values("store_id").annotate(mean=Avg("score")).values("mean")),
        rating_count=count_for_store(ratings),
        follower_count=count_for_store(followers),
        product_count=count_for_store(products),
        categories=ArraySubquery(products.order_by("category__slug").values("category__slug").distinct()),
    )
