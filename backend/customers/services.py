import hashlib
import hmac
import secrets
from base64 import urlsafe_b64encode
from datetime import timedelta

from cryptography.fernet import Fernet
from django.conf import settings
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, Throttled

from accounts.models import User
from accounts.permissions import roles
from .models import Challenge, Contact


def local_provider():
    if not (settings.DEBUG and settings.ENABLE_DEMO_DATA and len(settings.CONTACT_SECRET) >= 32):
        raise PermissionDenied("Local phone verification is unavailable.")


def digest(value):
    return hmac.digest(settings.CONTACT_SECRET.encode(), value.encode(), hashlib.sha256)


def cipher():
    return Fernet(urlsafe_b64encode(digest("contact-encryption-v1")))


def outbox():
    path = settings.BASE_DIR / ".local-sms"
    path.mkdir(mode=0o700, exist_ok=True)
    return path


@transaction.atomic
def issue(phone, owner):
    local_provider()
    key = digest("phone:" + phone).hex()
    now = timezone.now()
    previous = Challenge.objects.filter(lookup=key)
    if previous.filter(created_at__gt=now - timedelta(minutes=10)).count() >= 5:
        raise Throttled(detail="Too many codes. Try again in ten minutes.")
    previous.update(consumed=True, ciphertext=b"", code_hash="")
    code = f"{secrets.randbelow(1000000):06d}"
    row = Challenge(owner=owner, lookup=key, ciphertext=cipher().encrypt(phone.encode()),
                    expires_at=now + timedelta(minutes=5))
    row.code_hash = digest(f"{row.pk}:{code}").hex()
    row.save()
    (outbox() / f"{row.pk}.txt").write_text(code, encoding="ascii")
    return row.pk


@transaction.atomic
def redeem(challenge_id, code, owner):
    local_provider()
    row = Challenge.objects.select_for_update().filter(
        pk=challenge_id, owner=owner, consumed=False, expires_at__gt=timezone.now(), attempts__lt=5
    ).first()
    if not row:
        return None
    if not hmac.compare_digest(row.code_hash, digest(f"{row.pk}:{code}").hex()):
        row.attempts += 1
        row.save(update_fields=["attempts"])
        return None
    Challenge.objects.filter(pk=row.pk).update(consumed=True, ciphertext=b"", code_hash="")
    existing = Contact.objects.filter(lookup=row.lookup).first()
    if owner:
        if existing:
            return None
        user = User.objects.select_for_update().get(pk=owner.pk)
        if roles(user) != ["customer"] or user.is_staff:
            return None
        current = Contact.objects.select_for_update().filter(user=user, retired_at=None).first()
        if current:
            from notifications.services import retire
            retire(current)
        user.login_sessions.filter(revoked_at=None).update(revoked_at=timezone.now())
        Challenge.objects.filter(owner=user).update(consumed=True, ciphertext=b"", code_hash="")
    elif existing:
        user = User.objects.select_for_update().get(pk=existing.user_id)
        if (roles(user) != ["customer"] or user.is_staff or
                not Contact.objects.filter(pk=existing.pk, retired_at=None).exists()):
            return None
        return user
    else:
        user = User.objects.create_user(display_alias="Customer")
        user.groups.add(Group.objects.get(name="customer"))
    Contact.objects.create(user=user, lookup=row.lookup, ciphertext=row.ciphertext)
    return user
