import os
from uuid import NAMESPACE_DNS, uuid5

from django.conf import settings
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from accounts.models import User


ACCOUNTS = (
    ("seller1@stylemarket.test", "UrbanWear TZ", "seller"),
    ("seller2@stylemarket.test", "Classic Pants", "seller"),
    ("seller3@stylemarket.test", "ShoeZone", "seller"),
    ("pending@stylemarket.test", "Pending Seller", "applicant"),
)


class Command(BaseCommand):
    help = "Create verified local demo accounts without modifying existing users."

    def add_arguments(self, parser):
        parser.add_argument("--customer", action="store_true",
                            help="Include the verified local customer for following tests.")
        parser.add_argument("--catalog", action="store_true",
                            help="Add missing demo stores with sample products and photos.")

    def handle(self, *args, **options):
        if not settings.DEBUG or not settings.ENABLE_DEMO_DATA:
            raise CommandError("Requires DJANGO_DEBUG=true and ENABLE_DEMO_DATA=true.")
        if connection.settings_dict["HOST"] not in {"localhost", "127.0.0.1", "::1"}:
            raise CommandError("Demo data is restricted to local databases.")
        password = os.getenv("DEMO_SELLER_PASSWORD", "")
        if not password.strip() or len(password) > 256:
            raise CommandError("Set DEMO_SELLER_PASSWORD in backend/.env (maximum 256 characters).")
        with transaction.atomic():
            accounts = list(ACCOUNTS)
            if options["customer"]:
                accounts.append(("customer@stylemarket.test", "Demo Customer", "customer"))
            roles = {role for _, _, role in accounts}
            groups = Group.objects.in_bulk(roles, field_name="name")
            if len(groups) != len(roles):
                raise CommandError("Missing role groups. Apply the accounts migrations first.")
            created = 0
            for email, alias, role in accounts:
                # Stable IDs distinguish our fixtures from unrelated email collisions.
                pk = uuid5(NAMESPACE_DNS, email)
                existing = User.objects.filter(email__iexact=email).first()
                if existing and existing.pk == pk:
                    continue
                if existing or User.objects.filter(pk=pk).exists():
                    raise CommandError(f"Account conflict for {email}. No changes applied.")
                user = User(pk=pk, email=email, display_alias=alias, email_verified_at=timezone.now())
                try:
                    validate_password(password, user)
                except ValidationError as exc:
                    raise CommandError("DEMO_SELLER_PASSWORD: " + " ".join(exc.messages)) from exc
                user.set_password(password)
                user.save(force_insert=True)
                user.groups.add(groups[role])
                created += 1
            if options["catalog"]:
                from catalog.demo_data import create_demo_stores
                added = create_demo_stores(ACCOUNTS)
                self.stdout.write(f"Created {added} demo stores with sample catalogs.")
        self.stdout.write(self.style.SUCCESS(
            f"Created {created} demo accounts. Left {len(accounts) - created} unchanged."
        ))
