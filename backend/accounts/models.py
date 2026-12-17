import uuid

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.core.validators import validate_email
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    @classmethod
    def normalize_email(cls, email):
        return email.strip().lower() if email and email.strip() else None

    def get_by_natural_key(self, email):
        email = self.normalize_email(email)
        if not email:
            raise self.model.DoesNotExist
        return self.get(email=email)

    async def aget_by_natural_key(self, email):
        email = self.normalize_email(email)
        if not email:
            raise self.model.DoesNotExist
        return await self.aget(email=email)

    def create_user(self, email=None, password=None, **extra_fields):
        email = self.normalize_email(email)
        if email:
            validate_email(email)
        elif password is not None or extra_fields.get("is_staff"):
            raise ValueError("Password and staff accounts require an email address.")
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        if not email or not password:
            raise ValueError("A superuser requires an email and password.")
        for field in ("is_staff", "is_superuser", "is_active"):
            if extra_fields.setdefault(field, True) is not True:
                raise ValueError(f"A superuser requires {field}=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None
    # Phone-only customers have no email. Their verified contact stays private.
    email = models.EmailField(unique=True, null=True, blank=True)
    display_alias = models.CharField(max_length=80, blank=True)
    email_verified_at = models.DateTimeField(null=True, blank=True, editable=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_email_ci_unique"),
            models.CheckConstraint(
                condition=models.Q(is_staff=False, is_superuser=False)
                | models.Q(email__isnull=False),
                name="accounts_privileged_email_required",
            ),
        ]

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email(self.email)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.display_alias or str(self.pk)


class LoginSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="login_sessions")
    refresh_digest = models.CharField(max_length=64)
    password_stamp = models.CharField(max_length=64)
    expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(null=True)


class EmailAction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_actions")
    digest = models.CharField(max_length=64, unique=True)
    purpose = models.CharField(max_length=12)
    email = models.EmailField()
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True)
