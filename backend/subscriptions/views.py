from django.shortcuts import get_object_or_404
from rest_framework.response import Response

from accounts.serializers import Input
from accounts.views import PrivateView, validated
from catalog.public import StoreCard, paginate
from stores.selectors import store_cards, visible_stores
from .models import Follow
from .permissions import VerifiedCustomer


class Following(PrivateView):
    permission_classes = [VerifiedCustomer]

    def get(self, request):
        rows = store_cards().filter(followers__user=request.user).order_by("-followers__created_at", "id")
        return paginate(request, rows, StoreCard)


class Membership(PrivateView):
    permission_classes = [VerifiedCustomer]

    def put(self, request, slug):
        validated(Input, request)
        store = get_object_or_404(visible_stores(), slug=slug)
        Follow.objects.get_or_create(user=request.user, store=store)
        return Response({"slug": slug, "following": True, "alerts_enabled": False})

    def delete(self, request, slug):
        Follow.objects.filter(user=request.user, store__slug=slug).delete()
        return Response(status=204)
