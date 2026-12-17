from datetime import timedelta
from hashlib import sha256
from secrets import compare_digest
from uuid import uuid4

import jwt
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .models import LoginSession

ACCESS_SECONDS = 300
SESSION_SECONDS = 7 * 86400
ISSUER = "stylemarket"
AUDIENCE = "stylemarket-web"
INVALID = "Session expired. Sign in again."


def digest(value):
    return sha256(value.encode()).hexdigest()


def encode(session, kind, expiry):
    return jwt.encode({
        "iss": ISSUER, "aud": AUDIENCE, "sub": str(session.user_id),
        "sid": str(session.pk), "jti": uuid4().hex, "type": kind,
        "iat": timezone.now(), "exp": expiry,
    }, settings.JWT_SIGNING_KEY, algorithm="HS256")


def resolve(token, kind, *, lock=False):
    try:
        claims = jwt.decode(
            token, settings.JWT_SIGNING_KEY, algorithms=["HS256"],
            issuer=ISSUER, audience=AUDIENCE,
            options={"require": ["exp", "iat", "sub", "sid", "jti", "type"]},
        )
    except jwt.InvalidTokenError:
        raise AuthenticationFailed(INVALID) from None
    if claims["type"] != kind:
        raise AuthenticationFailed(INVALID)
    sessions = LoginSession.objects.select_related("user")
    if lock:
        sessions = sessions.select_for_update(of=("self",))
    session = sessions.filter(
        pk=claims["sid"], user_id=claims["sub"], user__is_active=True,
        expires_at__gt=timezone.now(), revoked_at__isnull=True,
    ).first()
    if not session or not compare_digest(session.password_stamp, session.user.get_session_auth_hash()):
        raise AuthenticationFailed(INVALID)
    return session


def issue(session):
    refresh = encode(session, "refresh", session.expires_at)
    session.refresh_digest = digest(refresh)
    session.save()
    access = encode(session, "access", timezone.now() + timedelta(seconds=ACCESS_SECONDS))
    return access, refresh


def start_session(user):
    return issue(LoginSession(
        user=user, password_stamp=user.get_session_auth_hash(),
        expires_at=timezone.now() + timedelta(seconds=SESSION_SECONDS),
    ))


def rotate(token):
    with transaction.atomic():
        session = resolve(token, "refresh", lock=True)
        if compare_digest(session.refresh_digest, digest(token)):
            return issue(session)
        # Commit revocation before raising the authentication error.
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at"])
    raise AuthenticationFailed(INVALID)


class AccessAuthentication(BaseAuthentication):
    def authenticate_header(self, request):
        return "Bearer"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            raise AuthenticationFailed(INVALID)
        session = resolve(parts[1], "access")
        return session.user, session
