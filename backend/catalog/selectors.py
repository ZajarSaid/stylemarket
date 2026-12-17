from django.db.models import Count, Exists, OuterRef, Q
from rest_framework.exceptions import ValidationError

from .models import Product, Variant


def seller_products(store):
    available = Variant.objects.filter(product_id=OuterRef("pk"), available=True)
    return Product.objects.filter(store=store, deleted_at=None).annotate(
        in_stock=Exists(available)
    ).select_related("category").prefetch_related("images", "variants")


def summary(rows):
    return rows.aggregate(
        total=Count("id"), published=Count("id", filter=Q(state="published")),
        drafts=Count("id", filter=Q(state="draft")), sold_out=Count("id", filter=Q(in_stock=False)),
    )


def filtered(rows, query):
    if query.get("q"):
        rows = rows.filter(Q(title__icontains=query["q"]) | Q(description__icontains=query["q"]))
    if query.get("state"):
        rows = rows.filter(state=query["state"])
    if query.get("category"):
        rows = rows.filter(category__slug=query["category"])
    if query.get("available") in ("true", "false"):
        rows = rows.filter(in_stock=query["available"] == "true")
    sorts = {"newest": "-created_at", "price_asc": "price", "price_desc": "-price", "title": "title"}
    sort = query.get("sort", "newest")
    if sort not in sorts:
        raise ValidationError({"sort": ["Choose a valid sort order."]})
    return rows.order_by(sorts[sort], "id")
