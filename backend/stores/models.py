import uuid

from django.conf import settings
from django.db import models


class Application(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    proposed_name = models.CharField(max_length=100)
    state = models.CharField(max_length=12, default="pending", choices=[
        ("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"),
    ])
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 null=True, related_name="reviews")
    reason = models.CharField(max_length=500, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["user"], condition=models.Q(state="pending"), name="one_pending_application"
        )]
        permissions = [("review_application", "Can approve or reject seller applications")]

    def __str__(self):
        return self.proposed_name


class Store(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=128, unique=True)
    description = models.TextField(blank=True, max_length=1500)
    public_contact = models.CharField(max_length=150, blank=True)
    active = models.BooleanField(default=True)
    logo = models.ForeignKey("Media", null=True, on_delete=models.PROTECT, related_name="logos")
    cover = models.ForeignKey("Media", null=True, on_delete=models.PROTECT, related_name="covers")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


def media_path(instance, filename):
    return f"stores/{instance.store_id}/{instance.id}.jpg"


class Media(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    file = models.FileField(upload_to=media_path, unique=True)
    alt = models.CharField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)
