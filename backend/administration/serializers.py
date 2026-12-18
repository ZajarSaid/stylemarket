from rest_framework import serializers

from accounts.serializers import Input


class Decision(Input):
    reason = serializers.CharField(max_length=400)


class ProductDecision(Decision):
    hidden = serializers.BooleanField()


class StoreDecision(Decision):
    active = serializers.BooleanField()


class CommentDecision(Decision):
    state = serializers.ChoiceField(choices=["visible", "hidden"])


class SettingsInput(Input):
    rating_filter = serializers.BooleanField(required=False)
    location_filter = serializers.BooleanField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Choose a setting.")
        return attrs


class CategoryInput(Input):
    name = serializers.CharField(max_length=80)


class AliasInput(Input):
    display_alias = serializers.CharField(max_length=80)


class AccountRow(serializers.Serializer):
    id = serializers.UUIDField()
    display_alias = serializers.CharField()
    active = serializers.BooleanField(source="is_active")
    roles = serializers.SerializerMethodField()

    def get_roles(self, obj):
        return [group.name for group in obj.groups.all() if group.name in ("customer", "seller", "applicant")]


class StoreRow(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    active = serializers.BooleanField()
    description = serializers.CharField()


class ProductRow(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    store = serializers.CharField(source="store.name")
    state = serializers.CharField()
    description = serializers.CharField()
    hidden = serializers.BooleanField()


class CommentRow(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField(source="product.title")
    store = serializers.CharField(source="product.store.name")
    body = serializers.CharField()
    state = serializers.CharField()
    created_at = serializers.DateTimeField()
    reports = serializers.SerializerMethodField()

    def get_reports(self, obj):
        return [report.reason for report in obj.open_reports]
