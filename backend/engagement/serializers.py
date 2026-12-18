from rest_framework import serializers

from accounts.serializers import Input


class CommentInput(Input):
    body = serializers.CharField(max_length=600)


class MessageInput(Input):
    body = serializers.CharField(max_length=1500)


class ReportInput(Input):
    reason = serializers.CharField(max_length=300)


class CommentOutput(serializers.Serializer):
    id = serializers.UUIDField()
    display_alias = serializers.SerializerMethodField()
    body = serializers.CharField()
    state = serializers.CharField()
    created_at = serializers.DateTimeField()

    def get_display_alias(self, obj):
        return obj.author.display_alias or "Customer"


class MessageOutput(serializers.Serializer):
    id = serializers.UUIDField()
    body = serializers.CharField()
    created_at = serializers.DateTimeField()
    sender = serializers.SerializerMethodField()

    def get_sender(self, obj):
        return "customer" if obj.author_id == obj.inquiry.author_id else "seller"


class ReadInput(Input):
    through = serializers.UUIDField()


class ThreadOutput(serializers.Serializer):
    unread = serializers.BooleanField()
    id = serializers.UUIDField()
    product_id = serializers.UUIDField()
    title = serializers.CharField(source="product.title")
    store = serializers.CharField(source="product.store.name")
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    state = serializers.SerializerMethodField()
    last_sender = serializers.SerializerMethodField()

    def get_state(self, obj):
        return "open" if obj.can_reply else "closed"

    def get_last_sender(self, obj):
        return "customer" if obj.last_author == obj.author_id else "seller"
