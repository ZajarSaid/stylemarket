from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIRequestFactory

from accounts.models import User
from accounts.permissions import IsSeller


class SellerTests(TestCase):
    def test_live_group_checks(self):
        request = APIRequestFactory().get("/")
        request.user = User.objects.create_user("test@example.com")
        seller = Group.objects.get(name="seller")
        request.user.groups.add(Group.objects.get(name="applicant"))
        self.assertFalse(IsSeller().has_permission(request, None))
        request.user.groups.add(seller)
        self.assertTrue(IsSeller().has_permission(request, None))
        request.user.groups.remove(seller)
        self.assertFalse(IsSeller().has_permission(request, None))
