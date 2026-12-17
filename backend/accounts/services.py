import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth.models import Group
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as PasswordError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from .authentication import digest
from .models import EmailAction, User


def send_action(email, purpose):
    if purpose == "verify":
        user, created = User.objects.get_or_create(
            email=email, defaults={"password": make_password(None)}
        )
        if not created and (user.has_usable_password() or user.email_verified_at or user.is_staff
                            or not user.email_actions.filter(purpose="verify").exists()):
            return
    else:
        user = User.objects.filter(email=email).first()
        if not user or not user.has_usable_password():
            return
    if not user.is_active:
        return
    raw = secrets.token_urlsafe(32)
    EmailAction.objects.create(
        user=user, purpose=purpose, email=email, digest=digest(raw),
        expires_at=timezone.now() + timedelta(minutes=30),
    )
    subject = "Verify your seller email" if purpose == "verify" else "Reset your password"
    link = f"{settings.FRONTEND_ORIGIN}/login#{purpose}={raw}"
    try:
        send_mail(subject, f"{subject} on StyleMarket. This link expires in 30 minutes.\n\n"
                  f"{link}\n\nIf you did not request this, ignore this message.",
                  settings.DEFAULT_FROM_EMAIL, [email])
    except OSError as exc:
        # Keep the same public response for registered and unknown addresses.
        # SMTP replies may contain private recipient information.
        logging.getLogger(__name__).error(
            "Account email delivery failed (%s). Check mail settings and provider logs.",
            type(exc).__name__,
        )


def update_password(user, new_password):
    try:
        validate_password(new_password, user)
    except PasswordError as exc:
        raise ValidationError({"new_password": exc.messages}) from exc
    user.set_password(new_password)
    user.save()
    user.login_sessions.filter(revoked_at=None).update(revoked_at=timezone.now())
    user.email_actions.filter(used_at=None).update(used_at=timezone.now())


@transaction.atomic
def complete_action(purpose, token, new_password, display_alias=None):
    invalid = ValidationError({"token": ["This link is invalid or expired. Request a new one."]})
    action = EmailAction.objects.filter(digest=digest(token), purpose=purpose).first()
    if not action:
        raise invalid
    user = User.objects.select_for_update().get(pk=action.user_id)
    action.refresh_from_db()
    if (not user.is_active or action.used_at or action.expires_at <= timezone.now()
            or action.email != user.email):
        raise invalid
    if purpose == "verify":
        if user.has_usable_password() or user.is_staff or user.email_verified_at:
            raise invalid
        user.email_verified_at = timezone.now()
        user.display_alias = display_alias
        user.groups.add(Group.objects.get(name="applicant"))
    update_password(user, new_password)


@transaction.atomic
def change_password(user, current_password, new_password):
    current = User.objects.select_for_update().get(pk=user.pk, is_active=True)
    if not current.check_password(current_password):
        raise ValidationError({"current_password": ["Check your current password."]})
    update_password(current, new_password)


@transaction.atomic
def set_active(actor, user_id, active):
    target = get_object_or_404(User.objects.select_for_update(), pk=user_id)
    if target.pk == actor.pk or target.is_staff or target.is_superuser:
        raise PermissionDenied("Only other non-staff accounts may be changed here.")
    target.is_active = active
    target.save(update_fields=["is_active"])
    LogEntry.objects.log_actions(
        user_id=actor.pk, queryset=[target], action_flag=CHANGE,
        change_message="Account activated" if active else "Account deactivated",
    )
    return target
