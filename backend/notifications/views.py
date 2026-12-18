from django.core import signing
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.serializers import Input
from accounts.views import PrivateView, CredentialView, validated
from customers.models import Contact
from customers.services import cipher, local_provider
from subscriptions.models import Follow
from subscriptions.permissions import VerifiedCustomer
from .models import ConsentEvent, Preference, POLICY, PURPOSES
from .services import latest, active, decide


class Decision(Input):
    granted = serializers.BooleanField(required=True)
    policy_version = serializers.CharField(required=False)
    channel = serializers.ChoiceField(choices=["sms"])


class Selection(Input):
    enabled = serializers.BooleanField(required=True)


class Token(Input):
    token = serializers.CharField(max_length=256)


class Preferences(PrivateView):
    permission_classes = [VerifiedCustomer]

    def get(self, request, **kwargs):
        if kwargs:
            from rest_framework.exceptions import MethodNotAllowed
            raise MethodNotAllowed("GET")
        contact = get_object_or_404(Contact, user=request.user, retired_at=None)
        results = {}
        for purpose in PURPOSES:
            grant = latest(contact, purpose)
            stores = Preference.objects.filter(grant=grant).values_list("follow__store__slug", flat=True)
            results[purpose] = {"granted": active(grant), "stores": list(stores) if active(grant) else [],
                                "changed_at": grant.created_at if grant else None}
        masked = None
        if contact.ciphertext:
            masked = "+255 ••• ••• " + cipher().decrypt(bytes(contact.ciphertext)).decode()[-3:]
        return Response({"channel": "sms", "policy_version": POLICY, "masked_phone": masked, **results})

    @transaction.atomic
    def put(self, request, purpose=None, slug=None):
        if purpose not in PURPOSES:
            raise ValidationError("Unknown alert type.")
        contact = get_object_or_404(Contact.objects.select_for_update(), user=request.user, retired_at=None)
        if slug is None:
            data = validated(Decision, request)
            if data["granted"]:
                local_provider()
                if data.get("policy_version") != POLICY:
                    raise ValidationError("Review the latest alert terms.")
            decide(contact, purpose, data["granted"])
        else:
            enabled = validated(Selection, request)["enabled"]
            follow = get_object_or_404(Follow.objects.select_for_update(), user=request.user, store__slug=slug)
            grant = latest(contact, purpose)
            if enabled:
                local_provider()
                if not active(grant):
                    raise ValidationError("Allow this alert type first.")
                Preference.objects.get_or_create(follow=follow, grant=grant)
            else:
                Preference.objects.filter(follow=follow, grant__purpose=purpose).delete()
        return self.get(request)


class Unsubscribe(CredentialView):
    @transaction.atomic
    def post(self, request):
        try:
            pk = signing.loads(validated(Token, request)["token"], salt="sms-unsubscribe")
        except signing.BadSignature:
            raise ValidationError("Invalid unsubscribe link.")
        grant = get_object_or_404(ConsentEvent, pk=pk, granted=True)
        contact = Contact.objects.select_for_update().get(pk=grant.contact_id)
        if latest(contact, grant.purpose) == grant:
            decide(contact, grant.purpose, False, "unsubscribe")
        return Response(status=204)
