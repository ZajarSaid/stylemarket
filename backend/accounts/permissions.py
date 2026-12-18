from rest_framework.permissions import BasePermission


def roles(user):
    if not user.is_authenticated or not user.is_active:
        return []
    assigned = set(user.groups.values_list("name", flat=True))
    if user.is_superuser:
        assigned.add("administrator")
    return sorted(assigned.intersection({"customer", "seller", "applicant", "administrator"}))


class CanManageAccounts(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return user.is_active and user.is_staff and (user.has_perm("accounts.change_user") or
                                                     user.has_perm("administration.manage_status"))


class IsSeller(BasePermission):
    def has_permission(self, request, view):
        return "seller" in roles(request.user)
