from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from customers.services import local_provider
from notifications.models import Delivery
from notifications.services import dispatch


class Command(BaseCommand):
    help = "Process up to 250 due simulated SMS alerts and report queue totals."

    def handle(self, **options):
        try:
            local_provider()
        except PermissionDenied as exc:
            raise CommandError(str(exc))
        jobs = Delivery.objects.filter(status="pending", due__lte=timezone.now()).order_by("due")
        for pk, contact in list(jobs.values_list("pk", "contact_id")[:250]):
            dispatch(pk, contact)
        totals = Delivery.objects.values("status").annotate(total=Count("id"))
        self.stdout.write(str({row["status"]: row["total"] for row in totals}))
