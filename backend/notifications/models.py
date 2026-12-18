import uuid
from django.db import models
from django.utils import timezone

PURPOSES = ("arrival", "restock")
POLICY = "local-v1"


class ConsentEvent(models.Model):
    contact = models.ForeignKey("customers.Contact", on_delete=models.CASCADE)
    purpose = models.CharField(max_length=12)
    granted = models.BooleanField()
    channel = models.CharField(default="sms", max_length=10)
    policy_version = models.CharField(default=POLICY, max_length=32)
    source = models.CharField(max_length=24)
    created_at = models.DateTimeField(auto_now_add=True)


class Preference(models.Model):
    follow = models.ForeignKey("subscriptions.Follow", on_delete=models.CASCADE)
    grant = models.ForeignKey(ConsentEvent, on_delete=models.CASCADE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["follow", "grant"], name="one_follow_grant")]


class Event(models.Model):
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE)
    purpose = models.CharField(max_length=12)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["product"], condition=models.Q(purpose="arrival"),
                                               name="first_publication_only")]


class Delivery(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    contact = models.ForeignKey("customers.Contact", on_delete=models.CASCADE)
    preference = models.ForeignKey(Preference, null=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=12, default="pending")
    attempts = models.PositiveSmallIntegerField(default=0)
    due = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["event", "contact"], name="one_sms_per_event")]
