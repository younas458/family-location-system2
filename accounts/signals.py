from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import User, UserProfile


@receiver(post_save, sender=User)
def create_or_save_user_profile(sender, instance, created, **kwargs):
    """Ensure every User always has a matching UserProfile."""
    if created:
        UserProfile.objects.create(user=instance)
    else:
        # Keep it defensive: some legacy/imported users might lack a profile.
        UserProfile.objects.get_or_create(user=instance)
