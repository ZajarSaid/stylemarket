from django.contrib.admin.models import CHANGE, LogEntry
from django.db import transaction
from django.db.models import Exists, OuterRef, Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import User
from accounts.views import PrivateView, validated
from catalog.models import Product
from catalog.public import PublicRead, paginate
from engagement.models import Comment, Inquiry, Report
from stores.models import Application, Store
from stores.selectors import published, visible_stores
from .models import PlatformSettings, ProductHold
from . import serializers as forms


def audit(user, item, message):
    LogEntry.objects.log_actions(user_id=user.pk, queryset=[item], action_flag=CHANGE, change_message=message)


class Staff(PrivateView):
    permission = ""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not request.user.is_staff or not request.user.has_perm("administration." + self.permission):
            raise PermissionDenied()


class Statistics(Staff):
    permission = "view_statistics"

    def get(self, request):
        active = User.objects.filter(is_active=True)
        return Response({
            "sellers": active.filter(groups__name="seller").count(),
            "customers": active.filter(groups__name="customer").count(),
            "stores": visible_stores().count(),
            "products": published().filter(store__in=visible_stores()).count(),
            "applications": Application.objects.filter(state="pending").count(),
            "pending": Comment.objects.filter(state="pending").count(),
            "reports": Report.objects.filter(resolved=False).count(),
            "inquiries": Inquiry.objects.count(),
        })


class Users(Staff):
    permission = "manage_status"

    def get(self, request):
        rows = User.objects.filter(is_staff=False, is_superuser=False).prefetch_related("groups")
        if term := request.query_params.get("q", "").strip():
            rows = rows.filter(Q(display_alias__icontains=term) | Q(id__istartswith=term)
                               | Q(store__name__icontains=term))
        if role := request.query_params.get("role"):
            if role not in ("customer", "seller", "applicant"):
                raise ValidationError({"role": "Invalid role."})
            rows = rows.filter(groups__name=role)
        if value := request.query_params.get("active"):
            if value not in ("true", "false"):
                raise ValidationError({"active": "Use true or false."})
            rows = rows.filter(is_active=value == "true")
        return paginate(request, rows.order_by("-date_joined", "id"), forms.AccountRow)


class Queue(Staff):
    permission = "moderate_catalog"
    section = "stores"

    def get(self, request):
        state = request.query_params.get("state")
        if self.section == "stores":
            rows = Store.objects.order_by("name", "id")
            output = forms.StoreRow
            filters = {"active": {"active": True}, "suspended": {"active": False}}
        elif self.section == "products":
            rows = Product.objects.filter(deleted_at=None).select_related("store").annotate(
                hidden=Exists(ProductHold.objects.filter(product_id=OuterRef("pk")))
            ).order_by("-updated_at", "id")
            output = forms.ProductRow
            filters = {s: {"state": s} for s in ("draft", "published", "archived")}
            filters["hidden"] = {"hidden": True}
        else:
            reports = Report.objects.filter(resolved=False)
            rows = Comment.objects.select_related("product__store").prefetch_related(
                Prefetch("report_set", queryset=reports, to_attr="open_reports")
            ).annotate(reported=Exists(reports.filter(comment_id=OuterRef("pk")))).order_by("-created_at", "id")
            output = forms.CommentRow
            filters = {s: {"state": s} for s in ("pending", "visible", "hidden")}
            filters["reported"] = {"reported": True}
        if term := request.query_params.get("q", "").strip():
            fields = {"products": ["title", "store__name", "category__name"],
                      "stores": ["name", "location", "brands", "specialty"],
                      "comments": ["body", "product__title"]}[self.section]
            match = Q(id__istartswith=term)
            for field in fields:
                match |= Q(**{field + "__icontains": term})
            rows = rows.filter(match)
        if state:
            if state not in filters:
                raise ValidationError({"state": "Invalid queue filter."})
            rows = rows.filter(**filters[state])
        return paginate(request, rows, output)


class Moderate(Staff):
    permission = "moderate_catalog"
    section = "stores"

    @transaction.atomic
    def patch(self, request, pk):
        if self.section == "stores":
            data = validated(forms.StoreDecision, request)
            item = get_object_or_404(Store.objects.select_for_update(), pk=pk)
            item.active = data["active"]
            item.save(update_fields=["active"])
        elif self.section == "products":
            data = validated(forms.ProductDecision, request)
            item = get_object_or_404(Product.objects.select_for_update(), pk=pk, deleted_at=None)
            if data["hidden"]:
                ProductHold.objects.get_or_create(product=item)
            else:
                ProductHold.objects.filter(product=item).delete()
        else:
            data = validated(forms.CommentDecision, request)
            item = get_object_or_404(Comment.objects.select_for_update(), pk=pk)
            item.state = data["state"]
            item.save(update_fields=["state"])
            item.report_set.filter(resolved=False).update(resolved=True)
        reason = data.pop("reason")
        audit(request.user, item, f"{self.section} {data} — {reason}")
        return Response({"id": pk, **data})


class PublicSettings(PublicRead):
    def get(self, request):
        item = PlatformSettings.objects.filter(pk=1).first() or PlatformSettings()
        return Response({"rating_filter": item.rating_filter, "location_filter": item.location_filter})


class Settings(Staff):
    permission = "change_platformsettings"

    @transaction.atomic
    def patch(self, request):
        data = validated(forms.SettingsInput, request)
        item, _ = PlatformSettings.objects.update_or_create(pk=1, defaults=data)
        audit(request.user, item, f"Directory settings {data}")
        return Response(data)
