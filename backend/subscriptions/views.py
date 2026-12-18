from django.db import transaction
from rest_framework import serializers
from customers.models import Contact
from customers.services import local_provider
from notifications.models import POLICY, PURPOSES, Preference
from notifications.services import decide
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


class FollowInput(Input):
    sms_consent = serializers.ChoiceField(choices=[POLICY], required=False)


class Membership(PrivateView):
    permission_classes = [VerifiedCustomer]

    @transaction.atomic
    def put(self, request, slug):
        data = validated(FollowInput, request)
        if "sms_consent" in data:
            local_provider()
            contact = get_object_or_404(Contact.objects.select_for_update(), user=request.user, retired_at=None)
        store = get_object_or_404(visible_stores(), slug=slug)
        follow, created = Follow.objects.get_or_create(user=request.user, store=store)
        # A retried PUT must never undo later opt-outs.
        if created and "sms_consent" in data:
            for purpose in PURPOSES:
                grant = decide(contact, purpose, True, source="follow")
                Preference.objects.create(follow=follow, grant=grant)
        return Response({"slug": slug, "following": True, "alerts_enabled": Follow.objects.filter(user=request.user, store=store, preference__isnull=False).exists()})

    def delete(self, request, slug):
        Follow.objects.filter(user=request.user, store__slug=slug).delete()
        return Response(status=204)
