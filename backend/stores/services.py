from django.contrib.admin.models import LogEntry, CHANGE
from django.contrib.auth.models import Group
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from accounts.models import User
from accounts.permissions import roles

from .models import Application, Media, Store


class Conflict(APIException):
    status_code = 409
    default_code = "conflict"


def owned_media(store, ids):
    files = Media.objects.filter(store=store).in_bulk(ids)
    if len(files) != len(ids):
        raise ValidationError({"images": ["Choose distinct photos uploaded to this store."]})
    return [files[key] for key in ids]


def create_store(owner, name):
    store = Store(owner=owner, name=name)
    store.slug = (slugify(name)[:95] or "store") + "-" + store.pk.hex[:12]
    store.save(force_insert=True)
    return store


@transaction.atomic
def submit(user, proposed_name):
    applicant = User.objects.select_for_update().get(pk=user.pk)
    if "applicant" not in roles(applicant) or not applicant.email_verified_at:
        raise PermissionDenied("Verify your seller email first.")
    if Store.objects.filter(owner=user).exists() or Application.objects.filter(user=user, state="pending").exists():
        raise Conflict("You already have a store or pending application.")
    return Application.objects.create(user=user, proposed_name=proposed_name)


@transaction.atomic
def decide(reviewer, pk, decision, reason=""):
    if not reviewer.is_active or not reviewer.has_perm("stores.review_application"):
        raise PermissionDenied()
    application = get_object_or_404(Application.objects.select_for_update(), pk=pk)
    if application.user_id == reviewer.pk:
        raise PermissionDenied("You cannot review your own application.")
    if application.state != "pending":
        raise Conflict("This application has already been reviewed.")
    user = User.objects.select_for_update().get(pk=application.user_id)
    if decision == "approve":
        if ("applicant" not in roles(user) or not user.email_verified_at
                or Store.objects.filter(owner=user).exists()):
            raise Conflict("This applicant is no longer eligible.")
        create_store(user, application.proposed_name)
        user.groups.remove(Group.objects.get(name="applicant"))
        user.groups.add(Group.objects.get(name="seller"))
        application.state = "approved"
    elif decision == "reject" and reason.strip():
        application.state = "rejected"
    else:
        raise ValidationError({"reason": ["Explain why the application was rejected."]})
    application.reviewer = reviewer
    application.decided_at = timezone.now()
    application.reason = reason
    application.save()
    LogEntry.objects.log_actions(user_id=reviewer.pk, queryset=[application], action_flag=CHANGE,
                                 change_message=f"Seller application {application.state}")
    return application
