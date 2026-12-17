from rest_framework.permissions import BasePermission

from accounts.permissions import roles


class VerifiedCustomer(BasePermission):
    message = "Sign in with a verified customer account to follow stores."

    def has_permission(self, request, view):
        user = request.user
        return "customer" in roles(user) and bool(user.email_verified_at)
