from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import User


@receiver(post_save, sender=User)
def revoke_inactive(sender, instance, **kwargs):
    if not instance.is_active:
        instance.login_sessions.filter(revoked_at=None).update(revoked_at=timezone.now())
        instance.email_actions.filter(used_at=None).update(used_at=timezone.now())
