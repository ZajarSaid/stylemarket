from rest_framework import serializers

from accounts.serializers import Input
from .models import Application, Store
from .services import owned_media


class Apply(Input):
    proposed_name = serializers.CharField(max_length=100)


class Decision(Input):
    decision = serializers.ChoiceField(choices=["approve", "reject"])
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ApplicationOutput(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ("id", "proposed_name", "state", "reason", "submitted_at", "decided_at")


class StoreOutput(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = ("id", "name", "slug", "description", "specialty", "audiences", "brands", "location", "public_contact", "logo_id", "cover_id", "active")


class StoreEdit(Input):
    name = serializers.CharField(max_length=100, required=False)
    description = serializers.CharField(max_length=1500, required=False, allow_blank=True)
    audiences = serializers.ListField(child=serializers.ChoiceField(choices=["men", "women", "kids"]),
                                      max_length=3, required=False)
    brands = serializers.CharField(max_length=250, required=False, allow_blank=True)
    specialty = serializers.CharField(max_length=80, required=False, allow_blank=True)
    location = serializers.CharField(max_length=100, required=False, allow_blank=True)
    public_contact = serializers.CharField(max_length=150, required=False, allow_blank=True)
    logo_id = serializers.UUIDField(required=False, allow_null=True)
    cover_id = serializers.UUIDField(required=False, allow_null=True)

    def update(self, instance, validated_data):
        for key, value in validated_data.items():
            if key in ("logo_id", "cover_id") and value:
                owned_media(instance, [value])
            setattr(instance, key, value)
        instance.save(update_fields=["name", "description", "specialty", "audiences", "brands", "location", "public_contact", "logo", "cover"])
        return instance


class PhotoInput(Input):
    file = serializers.FileField()
    alt = serializers.CharField(max_length=160)
