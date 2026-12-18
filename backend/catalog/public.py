from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.db.models import Case, Count, Exists, F, OuterRef, Q, Value, When
from rest_framework import serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from administration.models import PlatformSettings
from accounts.views import PrivateView
from stores.models import Media, Store
from stores.selectors import published, store_cards, visible_stores
from .discovery import public_products, search_products
from .models import Category, Collection, Product
from .serializers import CategoryOutput, VariantOutput


def media_url(pk):
    return f"/api/v1/media/{pk}/" if pk else None


class StoreCard(serializers.ModelSerializer):
    rating = serializers.FloatField(allow_null=True)
    rating_count = serializers.IntegerField()
    product_count = serializers.IntegerField()
    follower_count = serializers.IntegerField()
    categories = serializers.ListField(child=serializers.CharField())
    logo_url = serializers.SerializerMethodField()
    cover_url = serializers.SerializerMethodField()

    def get_logo_url(self, obj):
        return media_url(obj.logo_id)

    def get_cover_url(self, obj):
        return media_url(obj.cover_id)

    class Meta:
        model = Store
        fields = ("id", "name", "slug", "description", "specialty", "location", "brands", "audiences", "rating", "rating_count", "product_count", "follower_count",
                  "categories", "logo_url", "cover_url")


class ProductCard(serializers.ModelSerializer):
    comment_count = serializers.IntegerField()
    category = CategoryOutput()
    thumbnail = serializers.SerializerMethodField()
    store = serializers.SerializerMethodField()
    available = serializers.SerializerMethodField()

    def get_store(self, obj):
        return {"name": obj.store.name, "slug": obj.store.slug}

    def get_available(self, obj):
        return any(v.available for v in obj.variants.all())

    def get_thumbnail(self, obj):
        images = list(obj.images.all())
        return media_url(images[0].media_id) if images else None

    class Meta:
        model = Product
        fields = ("id", "title", "category", "price", "currency", "store", "thumbnail",
                  "available", "comment_count", "published_at")


class ProductDetail(ProductCard):
    variants = VariantOutput(many=True)
    images = serializers.SerializerMethodField()
    public_contact = serializers.CharField(source="store.public_contact")

    def get_images(self, obj):
        return [{"url": media_url(image.media_id), "alt": image.media.alt} for image in obj.images.all()]

    class Meta(ProductCard.Meta):
        fields = ProductCard.Meta.fields + ("images", "description", "variants", "public_contact")


class DiscoveryPagination(PageNumberPagination):
    page_size = 24
    page_size_query_param = "page_size"
    max_page_size = 60


def paginate(request, rows, serializer):
    pager = DiscoveryPagination()
    items = pager.paginate_queryset(rows, request)
    return pager.get_paginated_response(serializer(items, many=True).data)


class PublicRead(PrivateView):
    authentication_classes = []
    permission_classes = [AllowAny]


class Categories(PublicRead):
    def get(self, request):
        return paginate(request, Category.objects.order_by("name", "id"), CategoryOutput)


class Products(PublicRead):
    def get(self, request):
        return paginate(request, search_products(request.query_params), ProductCard)


class ProductPage(PublicRead):
    def get(self, request, pk):
        return Response(ProductDetail(get_object_or_404(public_products(), pk=pk)).data)


class StoreFilters(PublicRead):
    def get(self, request):
        stores = visible_stores()
        categories = published().filter(store__in=stores).values(
            slug=F("category__slug"), name=F("category__name")
        ).annotate(count=Count("store_id", distinct=True)).order_by("-count", "name")
        locations = stores.exclude(location="").values("location").annotate(count=Count("id")).order_by("location")
        return Response({"categories": list(categories), "locations": list(locations)})


class Stores(PublicRead):
    def get(self, request):
        rows = store_cards()
        query = request.query_params
        products = published().filter(store_id=OuterRef("pk"))
        if categories := query.getlist("category"):
            products = products.filter(category__slug__in=categories)
            rows = rows.filter(Exists(products))
        if (locations := query.getlist("location")) and not PlatformSettings.objects.filter(pk=1, location_filter=False).exists():
            rows = rows.filter(location__in=locations)
        if audience := query.get("audience"):
            if audience not in ("men", "women", "kids"):
                raise serializers.ValidationError({"audience": ["Choose men, women or kids."]})
            rows = rows.filter(audiences__contains=[audience])
        if (rating := query.get("min_rating")) and PlatformSettings.rating_enabled():
            if rating not in ("3.5", "4", "4.0", "4.5"):
                raise serializers.ValidationError({"min_rating": ["Choose 3.5, 4 or 4.5."]})
            rows = rows.filter(rating__gte=float(rating))
        sort = query.get("sort", "relevant")
        if sort not in ("relevant", "name", "newest"):
            raise serializers.ValidationError({"sort": ["Choose relevant, name or newest."]})
        order = {"name": ["name"], "newest": ["-created_at"],
                 "relevant": ["-product_count", "-follower_count", "name"]}[sort]
        if term := query.get("q", "").strip():
            if len(term) > 120:
                raise serializers.ValidationError({"q": ["Use at most 120 characters."]})
            direct = Q(name__icontains=term) | Q(brands__icontains=term)
            matches = products.filter(Q(title__icontains=term) | Q(description__icontains=term)
                                      | Q(category__name__icontains=term))
            rows = rows.filter(direct | Q(specialty__icontains=term) | Q(description__icontains=term)
                               | Exists(matches))
            if sort == "relevant":
                rows = rows.annotate(rank=Case(When(name__iexact=term, then=Value(2)),
                                               When(direct, then=Value(1)), default=Value(0)))
                order.insert(0, "-rank")
        return paginate(request, rows.order_by(*order, "id"), StoreCard)


class StorePage(PublicRead):
    def get(self, request, slug):
        store = get_object_or_404(store_cards(), slug=slug)
        visible = published().filter(store=store, collectionitem__collection_id=OuterRef("pk"))
        collections = Collection.objects.filter(store=store).filter(Exists(visible)).order_by("name")
        return Response({
            **StoreCard(store).data, "public_contact": store.public_contact,
            "collections": list(collections.values("id", "slug", "name")),
        })


class PublicPhoto(PublicRead):
    def get(self, request, pk):
        attached = published().filter(store_id=OuterRef("store_id"), images__media_id=OuterRef("pk"))
        photos = Media.objects.filter(store__in=visible_stores()).filter(
            Q(pk=F("store__logo_id")) | Q(pk=F("store__cover_id")) | Exists(attached)
        )
        photo = get_object_or_404(photos, pk=pk)
        try:
            return FileResponse(photo.file.open("rb"), content_type="image/jpeg")
        except FileNotFoundError as exc:
            raise Http404 from exc
