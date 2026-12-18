import uuid

from django.conf import settings
from django.db import models
from django.contrib.postgres.fields import ArrayField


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
    audiences = ArrayField(models.CharField(max_length=5, choices=[("men","Men"), ("women","Women"), ("kids","Kids")]), default=list, blank=True)
    brands = models.CharField(max_length=250, blank=True)
    verified = models.BooleanField(default=False, editable=False)
    specialty = models.CharField(max_length=80, blank=True)
    location = models.CharField(max_length=100, blank=True)
    public_contact = models.CharField(max_length=150, blank=True)
    active = models.BooleanField(default=True)
    logo = models.ForeignKey("Media", null=True, on_delete=models.PROTECT, related_name="logos")
    cover = models.ForeignKey("Media", null=True, on_delete=models.PROTECT, related_name="covers")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class StoreRating(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.CharField(max_length=600, blank=True)
    state = models.CharField(max_length=10, default="visible", choices=[
        ("pending", "Pending"), ("visible", "Visible"), ("hidden", "Hidden")])
    submitted_at = models.DateTimeField(auto_now=True)
    score = models.PositiveSmallIntegerField(choices=[(n, str(n)) for n in range(1, 6)])

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["store", "customer"], name="one_store_rating_per_customer"),
            models.CheckConstraint(condition=models.Q(score__range=(1, 5)), name="valid_store_score"),
        ]


def media_path(instance, filename):
    return f"stores/{instance.store_id}/{instance.id}.jpg"


class Media(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    file = models.FileField(upload_to=media_path, unique=True)
    alt = models.CharField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)
