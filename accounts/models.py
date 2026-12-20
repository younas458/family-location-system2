"""
accounts.models
================

We deliberately model identity in two layers:

* ``User`` - the authentication entity (extends AbstractUser). Adds a
  coarse-grained ``role`` used for admin-panel style permissions
  (Administrator / Parent / Family Member). This role is global, and is
  separate from a member's role *within* a specific family (see
  family.models.FamilyMember.role) because a person could theoretically
  be a Parent in one family and just a Member in another.

* ``UserProfile`` - everything else: avatar, GDPR-style consent flags,
  and non-authentication contact info. Phone number is stored only as
  optional contact metadata and is NEVER used to derive or infer
  location - it exists purely so relatives can call each other.

IMPORTANT (privacy-by-design): location sharing is opt-in per user via
``UserProfile.location_consent`` and can be revoked at any time. No
location data is ever written unless this flag is True at the time of
the write (enforced in location.api_views).
"""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Administrator'
        PARENT = 'parent', 'Parent'
        MEMBER = 'member', 'Family Member'

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    email = models.EmailField(unique=True)
    email_verified = models.BooleanField(default=False)
    is_active_session = models.BooleanField(
        default=False,
        help_text='True while the user is actively sharing GPS in at least one browser tab.'
    )

    class Meta:
        db_table = 'accounts_user'
        indexes = [models.Index(fields=['role'])]

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_administrator(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_parent(self):
        return self.role == self.Role.PARENT


def avatar_upload_path(instance, filename):
    return f'avatars/user_{instance.user_id}/{filename}'


class UserProfile(models.Model):
    """One-to-one extension of User holding profile + consent data."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to=avatar_upload_path, blank=True, null=True)
    phone_number = models.CharField(
        max_length=20, blank=True,
        help_text='Optional, for contact purposes only. Never used for location tracking.'
    )
    bio = models.CharField(max_length=255, blank=True)

    # --- GDPR-style consent -------------------------------------------------
    location_consent = models.BooleanField(
        default=False,
        help_text='User has explicitly agreed to share live GPS location with their family.'
    )
    location_consent_given_at = models.DateTimeField(null=True, blank=True)
    location_consent_revoked_at = models.DateTimeField(null=True, blank=True)

    # --- Preferences ---------------------------------------------------------
    theme_preference = models.CharField(
        max_length=10,
        choices=[('light', 'Light'), ('dark', 'Dark'), ('auto', 'Auto')],
        default='auto',
    )
    battery_level = models.PositiveSmallIntegerField(null=True, blank=True)
    low_battery_notified_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'accounts_userprofile'

    def __str__(self):
        return f'Profile<{self.user.username}>'

    def grant_location_consent(self):
        self.location_consent = True
        self.location_consent_given_at = timezone.now()
        self.location_consent_revoked_at = None
        self.save(update_fields=['location_consent', 'location_consent_given_at', 'location_consent_revoked_at'])

    def revoke_location_consent(self):
        self.location_consent = False
        self.location_consent_revoked_at = timezone.now()
        self.save(update_fields=['location_consent', 'location_consent_revoked_at'])
