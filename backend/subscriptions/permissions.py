from rest_framework.permissions import BasePermission

from accounts.permissions import roles


class VerifiedCustomer(BasePermission):
    message = "Sign in with a verified customer account."

    def has_permission(self, request, view):
        user = request.user
        return "customer" in roles(user) and user.contact_set.filter(retired_at=None).exists()
