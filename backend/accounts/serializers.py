from rest_framework import serializers

from .permissions import roles


class Input(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError({"non_field_errors": ["Unexpected fields."]})
        return super().to_internal_value(data)


class EmailInput(Input):
    email = serializers.EmailField(max_length=254)

    def validate_email(self, value):
        return value.lower()


class LoginInput(EmailInput):
    password = serializers.CharField(trim_whitespace=False, max_length=256)


class ActionInput(Input):
    token = serializers.CharField(max_length=128)
    new_password = serializers.CharField(trim_whitespace=False, max_length=256)


class VerifyInput(ActionInput):
    display_alias = serializers.CharField(max_length=80)


class ChangeInput(Input):
    current_password = serializers.CharField(trim_whitespace=False, max_length=256)
    new_password = serializers.CharField(trim_whitespace=False, max_length=256)


class StatusInput(Input):
    active = serializers.BooleanField(required=True)


class Profile(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField(allow_null=True)
    display_alias = serializers.CharField()
    roles = serializers.SerializerMethodField()

    def get_roles(self, user):
        return roles(user)
