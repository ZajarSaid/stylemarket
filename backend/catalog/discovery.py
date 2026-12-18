from decimal import Decimal

from django.db.models import Count, Exists, F, OuterRef, Prefetch, Q
from rest_framework import serializers

from engagement.selectors import visible_comments
from stores.selectors import published, visible_stores
from .models import Image, Variant


class ProductFilters(serializers.Serializer):
    q = serializers.CharField(required=False, max_length=120)
    store = serializers.SlugField(required=False, max_length=128)
    category = serializers.SlugField(required=False, max_length=90)
    collection = serializers.UUIDField(required=False)
    size = serializers.CharField(required=False, max_length=30)
    color = serializers.CharField(required=False, max_length=40)
    available = serializers.BooleanField(required=False)
    min_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False)
    max_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False)
    sort = serializers.ChoiceField(choices=["newest", "price_asc", "price_desc"], required=False)

    def validate(self, attrs):
        if "max_price" in attrs and attrs.get("min_price", 0) > attrs["max_price"]:
            raise serializers.ValidationError({"max_price": ["Maximum must be at least the minimum."]})
        return attrs


def public_products():
    images = Image.objects.filter(media__store_id=F("product__store_id")).select_related("media")
    return published().filter(store__in=visible_stores()).annotate(
        comment_count=Count("comment", filter=Q(comment__in=visible_comments()))
    ).select_related("store", "category").prefetch_related(
        Prefetch("images", queryset=images), "variants"
    )


def search_products(query):
    data = ProductFilters(data=query.dict())
    data.is_valid(raise_exception=True)
    params = data.validated_data
    rows = public_products()
    if term := params.get("q"):
        rows = rows.filter(Q(title__icontains=term) | Q(description__icontains=term)
                           | Q(store__name__icontains=term) | Q(category__name__icontains=term))
    for field, lookup in (("store", "store__slug"), ("category", "category__slug"),
                          ("min_price", "price__gte"), ("max_price", "price__lte")):
        if field in params:
            rows = rows.filter(**{lookup: params[field]})
    if collection := params.get("collection"):
        rows = rows.filter(collectionitem__collection_id=collection,
                           collectionitem__collection__store_id=F("store_id"))
    options = Variant.objects.filter(product_id=OuterRef("pk"))
    for field in ("size", "color"):
        if field in params:
            options = options.filter(**{field + "__iexact": params[field]})
    if "size" in params or "color" in params:
        rows = rows.filter(Exists(options))
    if "available" in params:
        available = Exists(options.filter(available=True))
        rows = rows.filter(available if params["available"] else ~available)
    if collection and "sort" not in params:
        return rows.order_by("collectionitem__position", "id")
    sort = {"newest": "-published_at", "price_asc": "price", "price_desc": "-price"}
    return rows.order_by(sort[params.get("sort", "newest")], "id")

