from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from stores.models import Media


class Command(BaseCommand):
    help = "Report unused uploads older than 24 hours. Pass --apply to remove them."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        unused = Media.objects.filter(
            created_at__lt=timezone.now() - timedelta(days=1),
            logos__isnull=True, covers__isnull=True, image__isnull=True,
        )
        if not options["apply"]:
            self.stdout.write(f"Unused uploads: {unused.count()}. No files changed.")
            return
        removed = 0
        for pk in unused.values_list("pk", flat=True).iterator():
            with transaction.atomic():
                photo = unused.select_for_update(of=("self",)).filter(pk=pk).first()
                if photo:
                    photo.delete()
                    transaction.on_commit(lambda file=photo.file: file.delete(save=False))
                    removed += 1
        self.stdout.write(f"Removed {removed} unused uploads.")
