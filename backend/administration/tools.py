from datetime import timedelta

from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.models import User
from accounts.views import validated
from catalog.models import Category
from catalog.public import paginate
from engagement.models import Comment, Inquiry
from stores.models import Store
from .serializers import AccountRow, AliasInput, CategoryInput
from .views import Staff, audit


class CategoryRow(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    products = serializers.IntegerField()


class Categories(Staff):
    permission = "manage_categories"

    def get(self, request):
        items = Category.objects.annotate(products=Count("product")).order_by("name")
        return paginate(request, items, CategoryRow)

    @transaction.atomic
    def post(self, request):
        return self.save(request, Category())

    def save(self, request, item):
        name = validated(CategoryInput, request)["name"]
        old = item.name
        if Category.objects.exclude(pk=item.pk).filter(name__iexact=name).exists():
            raise ValidationError({"name": ["This category already exists."]})
        if not item.slug:
            item.slug = slugify(name) or str(item.pk)
        item.name = name
        try:
            with transaction.atomic():
                item.save()
        except IntegrityError as exc:
            raise ValidationError({"name": ["This name or URL is already in use."]}) from exc
        LogEntry.objects.log_actions(user_id=request.user.pk, queryset=[item],
                                     action_flag=CHANGE if old else ADDITION,
                                     change_message=f"Renamed {old} to {name}" if old else f"Created {name}")
        return Response({"id": item.pk, "name": name, "slug": item.slug}, status=200 if old else 201)


class CategoryDetail(Categories):
    http_method_names = ["patch", "delete", "options"]

    @transaction.atomic
    def patch(self, request, pk):
        return self.save(request, get_object_or_404(Category.objects.select_for_update(), pk=pk))

    @transaction.atomic
    def delete(self, request, pk):
        item = get_object_or_404(Category.objects.select_for_update(), pk=pk)
        if item.product_set.exists():
            raise ValidationError({"name": ["This category is still used by products."]})
        LogEntry.objects.log_actions(user_id=request.user.pk, queryset=[item], action_flag=DELETION,
                                     change_message=f"Removed {item.name}")
        item.delete()
        return Response(status=204)


class Profile(Staff):
    permission = "manage_status"

    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk, is_staff=False, is_superuser=False)
        store = Store.objects.filter(owner=user).annotate(
            products=Count("product", filter=Q(product__deleted_at=None))
        ).values("name", "slug", "location", "specialty", "active", "products", "created_at").first()
        return Response({**AccountRow(user).data, "joined": user.date_joined,
                         "verified_email": bool(user.email_verified_at), "store": store,
                         "following": user.follows.count(), "comments": Comment.objects.filter(author=user).count(),
                         "inquiries": Inquiry.objects.filter(author=user).count()})


class MyProfile(Staff):
    permission = "view_statistics"

    @transaction.atomic
    def patch(self, request):
        user = request.user
        user.display_alias = validated(AliasInput, request)["display_alias"]
        user.save(update_fields=["display_alias"])
        audit(user, user, "Updated own display name")
        return Response({"display_alias": user.display_alias})


class HistoryRow(serializers.Serializer):
    id = serializers.IntegerField()
    actor = serializers.SerializerMethodField()
    action = serializers.CharField(source="get_action_flag_display")
    type = serializers.CharField(source="content_type.model")
    target = serializers.CharField(source="object_id")
    timestamp = serializers.DateTimeField(source="action_time")
    detail = serializers.SerializerMethodField()

    def get_actor(self, obj):
        return obj.user.display_alias or str(obj.user_id)[:8]

    def get_detail(self, obj):
        text = obj.change_message
        return "Django admin change" if text.startswith("[") else text


class History(Staff):
    permission = "view_history"

    def get(self, request):
        rows = LogEntry.objects.select_related("user", "content_type").filter(
            Q(content_type__app_label="accounts", content_type__model="user") |
            Q(content_type__app_label="catalog", content_type__model__in=["category", "product"]) |
            Q(content_type__app_label="stores", content_type__model__in=["store", "application", "storerating"]) |
            Q(content_type__app_label="engagement", content_type__model="comment") |
            Q(content_type__app_label="administration", content_type__model="platformsettings")
        ).order_by("-action_time", "-pk")
        if term := request.query_params.get("q", "").strip():
            rows = rows.filter(Q(user__display_alias__icontains=term) | Q(object_id__istartswith=term)
                               | Q(content_type__model__icontains=term))
        return paginate(request, rows, HistoryRow)


class Activity(Staff):
    permission = "view_statistics"

    def get(self, request):
        days = request.query_params.get("days", "7")
        if days not in {"7", "14", "30"}:
            raise ValidationError({"days": ["Choose 7, 14 or 30 days."]})
        first = timezone.localdate() - timedelta(days=int(days)-1)
        result = [{"date": first + timedelta(days=i)} for i in range(int(days))]
        for key, model in (("comments", Comment), ("inquiries", Inquiry), ("stores", Store)):
            counts = dict(model.objects.filter(created_at__date__gte=first).annotate(
                day=TruncDate("created_at")).values("day").annotate(total=Count("pk")).values_list("day", "total"))
            for day in result:
                day[key] = counts.get(day["date"], 0)
        return Response(result)
