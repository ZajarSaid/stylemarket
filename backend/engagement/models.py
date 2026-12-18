import uuid

from django.conf import settings
from django.db import models


class Entry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class Comment(Entry):
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT)
    body = models.CharField(max_length=600)
    state = models.CharField(max_length=10, default="pending")

    class Meta:
        indexes = [models.Index(fields=["product", "state", "-created_at"])]
        constraints = [models.CheckConstraint(condition=models.Q(state__in=["pending", "visible", "hidden"]),
                                              name="comment_review_state")]


class Report(Entry):
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE)
    reason = models.CharField(max_length=300)
    resolved = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["author", "comment"], name="one_report_per_comment")]


class Inquiry(Entry):
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)


class Message(Entry):
    read_at = models.DateTimeField(null=True)
    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name="messages")
    body = models.CharField(max_length=1500)

    class Meta:
        ordering = ["created_at", "id"]
