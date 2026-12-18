import secrets
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone

from customers.models import Contact
from customers.services import outbox
from stores.selectors import published, visible_stores
from .models import ConsentEvent, Preference, Event, Delivery, PURPOSES, POLICY


def latest(contact, purpose):
    return ConsentEvent.objects.filter(contact=contact, purpose=purpose).order_by("-id").first()


def active(grant):
    return bool(grant and grant.granted and grant.policy_version == POLICY)


def decide(contact, purpose, granted, source="settings"):
    # Caller locks the current contact, serializing withdrawals and dispatch.
    previous = latest(contact, purpose)
    if previous and previous.granted == granted and previous.policy_version == POLICY:
        return previous
    Preference.objects.filter(grant__contact=contact, grant__purpose=purpose).delete()
    Delivery.objects.filter(contact=contact, event__purpose=purpose, status="pending").update(status="cancelled")
    return ConsentEvent.objects.create(contact=contact, purpose=purpose, granted=granted, source=source)


def retire(contact):
    for purpose in PURPOSES:
        if active(latest(contact, purpose)):
            decide(contact, purpose, False, "number-change")
    contact.retired_at = timezone.now()
    contact.ciphertext = b""
    contact.lookup = None
    contact.save()


def record(product, purpose):
    if not published().filter(pk=product.pk, store__in=visible_stores()).exists():
        return
    event = Event.objects.create(product=product, purpose=purpose)
    audience = Preference.objects.filter(follow__store=product.store, grant__purpose=purpose,
                                         grant__granted=True, grant__contact__retired_at=None,
                                         grant__policy_version=POLICY, follow__user__is_active=True)
    Delivery.objects.bulk_create([
        Delivery(event=event, contact_id=contact, preference_id=pk)
        for pk, contact in audience.values_list("pk", "grant__contact_id")
    ], ignore_conflicts=True)


def restock(product, was_available):
    if not was_available and product.state == "published" and product.variants.filter(available=True).exists():
        record(product, "restock")


def simulate(job, grant):
    token = signing.dumps(grant.pk, salt="sms-unsubscribe")
    product = job.event.product
    link = settings.FRONTEND_ORIGIN
    message = (f"{job.event.purpose} · {product.store.name} · {product.title}\n"
               f"{link}/products/{product.pk}\nUnsubscribe: {link}/unsubscribe#{token}\n")
    target = outbox() / f"alert-{job.pk}.txt"
    if not target.exists():
        temp = target.with_suffix("." + secrets.token_hex(8))
        temp.write_text(message, encoding="utf8")
        temp.replace(target)


@transaction.atomic
def dispatch(pk, contact_id):
    contact = Contact.objects.select_for_update().select_related("user").get(pk=contact_id)
    job = Delivery.objects.select_for_update(skip_locked=True).filter(
        pk=pk, contact=contact, status="pending", due__lte=timezone.now()).first()
    if not job:
        return
    event = job.event
    grant = latest(contact, event.purpose)
    products = published().filter(pk=event.product_id, store__in=visible_stores())
    if event.purpose == "restock":
        products = products.filter(variants__available=True)
    if (contact.retired_at or not contact.user.is_active or not contact.user.groups.filter(name="customer").exists()
            or not active(grant) or not products.exists() or not Preference.objects.select_for_update().filter(
                pk=job.preference_id, grant=grant, follow__user=contact.user,
                follow__store_id=event.product.store_id).exists()):
        job.status = "cancelled"
    else:
        job.attempts += 1
        try:
            simulate(job, grant)
            job.status = "sent"
        except OSError:
            if job.attempts >= 3:
                job.status = "failed"
            job.due = timezone.now() + timedelta(minutes=job.attempts)
    job.save()
