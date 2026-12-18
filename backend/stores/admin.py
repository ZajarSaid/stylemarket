from django.contrib import admin, messages
from rest_framework.exceptions import APIException

from .models import Application, Store, StoreRating
from .services import decide


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("proposed_name", "user", "state", "submitted_at", "reviewer")
    list_filter = ("state",)
    readonly_fields = ("user", "proposed_name", "state", "reason", "reviewer", "submitted_at", "decided_at")
    actions = ["approve", "reject"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_review_permission(self, request):
        return request.user.has_perm("stores.review_application")

    def review(self, request, rows, decision, reason=""):
        for row in rows:
            try:
                result = decide(request.user, row.pk, decision, reason)
                self.message_user(request, f"{row.proposed_name} — {result.state}")
            except APIException as exc:
                self.message_user(request, str(exc), messages.ERROR)

    @admin.action(permissions=["review"], description="Approve selected applications")
    def approve(self, request, queryset):
        self.review(request, queryset, "approve")

    @admin.action(permissions=["review"], description="Reject and request revised store name")
    def reject(self, request, queryset):
        self.review(request, queryset, "reject", "Please revise the store name and apply again.")


@admin.register(StoreRating)
class StoreRatingAdmin(admin.ModelAdmin):
    list_display = ("store", "score")
    fields = ("store", "customer", "score")
    raw_id_fields = ("store", "customer")

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "customer" in form.base_fields:
            field = form.base_fields["customer"]
            field.queryset = field.queryset.filter(groups__name="customer", is_active=True,
                                                   email_verified_at__isnull=False)
        return form


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "active")
    readonly_fields = ("name", "slug", "owner", "description", "public_contact")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
