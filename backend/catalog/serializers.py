from decimal import Decimal

from rest_framework import serializers

from accounts.serializers import Input
from .models import Category, Collection, Product, Variant


class CategoryOutput(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug")


class VariantOutput(serializers.ModelSerializer):
    class Meta:
        model = Variant
        fields = ("id", "color", "size", "available")


class ProductOutput(serializers.ModelSerializer):
    category = CategoryOutput()
    variants = VariantOutput(many=True)
    image_ids = serializers.SerializerMethodField()
    available = serializers.SerializerMethodField()

    def get_image_ids(self, obj):
        return [str(image.media_id) for image in obj.images.all()]

    def get_available(self, obj):
        return any(variant.available for variant in obj.variants.all())

    class Meta:
        model = Product
        fields = ("id", "title", "description", "category", "price", "currency", "state",
                  "image_ids", "variants", "available", "published_at", "updated_at")


class Availability(Input):
    available = serializers.BooleanField()


class VariantInput(Availability):
    id = serializers.UUIDField(required=False)
    color = serializers.CharField(max_length=40, allow_blank=True, default="")
    size = serializers.CharField(max_length=30, allow_blank=True, default="")


class ProductInput(Input):
    title = serializers.CharField(max_length=140)
    description = serializers.CharField(max_length=3000, allow_blank=True, required=False)
    category_id = serializers.PrimaryKeyRelatedField(source="category", queryset=Category.objects.all(),
                                                   pk_field=serializers.UUIDField())
    price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    currency = serializers.ChoiceField(choices=["TZS"], default="TZS")
    image_ids = serializers.ListField(child=serializers.UUIDField(), max_length=8, required=False)
    variants = VariantInput(many=True, allow_empty=False, max_length=100)

    def validate_variants(self, rows):
        options = set()
        for row in rows:
            if "available" not in row:
                raise serializers.ValidationError("Select availability for each option.")
            key = (row.get("size", "").casefold(), row.get("color", "").casefold())
            if key in options:
                raise serializers.ValidationError("Each size and color combination must be unique.")
            options.add(key)
        return rows


class CollectionInput(Input):
    name = serializers.CharField(max_length=90)
    product_ids = serializers.ListField(child=serializers.UUIDField(), max_length=500)


class CollectionOutput(serializers.ModelSerializer):
    product_ids = serializers.SerializerMethodField()

    def get_product_ids(self, obj):
        return [str(item.product_id) for item in obj.items.all()]

    class Meta:
        model = Collection
        fields = ("id", "name", "slug", "product_ids")
