from django.conf import settings
from django.contrib.auth import authenticate
from django.middleware.csrf import get_token
from django.utils import timezone
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from . import services
from .authentication import ACCESS_SECONDS, SESSION_SECONDS, digest, resolve, rotate, start_session
from .permissions import CanManageAccounts
from .serializers import (
    ActionInput, ChangeInput, EmailInput, LoginInput, Profile, StatusInput, VerifyInput,
)

COOKIE = "sm_refresh"
COOKIE_PATH = "/api/v1/auth/"


class AuthThrottle(SimpleRateThrottle):
    rate = "60/min"

    def get_cache_key(self, request, view):
        return "auth-ip-" + self.get_ident(request)


class EmailThrottle(SimpleRateThrottle):
    rate = "6/min"

    def get_cache_key(self, request, view):
        if not isinstance(request.data, dict) or not request.data.get("email"):
            return None
        return "auth-email-" + digest(str(request.data["email"]).strip().lower())


class PrivateView(APIView):
    def finalize_response(self, *args, **kwargs):
        response = super().finalize_response(*args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response


class CredentialView(PrivateView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthThrottle, EmailThrottle]

    def get_authenticate_header(self, request):
        return "Bearer"

    def initial(self, request, *args, **kwargs):
        SessionAuthentication().enforce_csrf(request)
        super().initial(request, *args, **kwargs)


def validated(serializer, request):
    data = serializer(data=request.data)
    data.is_valid(raise_exception=True)
    return data.validated_data


def tokens(pair):
    access, refresh = pair
    response = Response({"access_token": access, "expires_in": ACCESS_SECONDS})
    response.set_cookie(COOKIE, refresh, max_age=SESSION_SECONDS, path=COOKIE_PATH,
                        httponly=True, secure=not settings.DEBUG, samesite="Lax")
    return response


def signed_out():
    response = Response(status=204)
    response.delete_cookie(COOKIE, path=COOKIE_PATH, samesite="Lax")
    return response


class Csrf(CredentialView):
    throttle_classes = []

    def get(self, request):
        return Response({"csrf_token": get_token(request), "has_session": bool(request.COOKIES.get(COOKIE))})


class RequestEmail(CredentialView):
    purpose = "verify"

    def post(self, request):
        services.send_action(validated(EmailInput, request)["email"], self.purpose)
        return Response({"message": "If eligible, you will receive an email."}, status=202)


class ConfirmEmail(CredentialView):
    purpose = "verify"

    def post(self, request):
        serializer = VerifyInput if self.purpose == "verify" else ActionInput
        services.complete_action(self.purpose, **validated(serializer, request))
        return Response(status=204)


class Login(CredentialView):
    def post(self, request):
        user = authenticate(request, **validated(LoginInput, request))
        if not user:
            raise AuthenticationFailed("Check your email and password or verify your email first.")
        return tokens(start_session(user))


class Refresh(CredentialView):
    def post(self, request):
        return tokens(rotate(request.COOKIES.get(COOKIE, "")))


class Logout(CredentialView):
    def post(self, request):
        try:
            session = resolve(request.COOKIES.get(COOKIE, ""), "refresh")
        except AuthenticationFailed:
            return signed_out()
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at"])
        return signed_out()


class Me(PrivateView):
    def get(self, request):
        return Response(Profile(request.user).data)


class ChangePassword(PrivateView):
    throttle_classes = [AuthThrottle]

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        services.change_password(request.user, **validated(ChangeInput, request))
        return signed_out()


class AccountStatus(PrivateView):
    permission_classes = [CanManageAccounts]

    def patch(self, request, user_id):
        user = services.set_active(request.user, user_id, **validated(StatusInput, request))
        return Response({"id": user.pk, "active": user.is_active})
