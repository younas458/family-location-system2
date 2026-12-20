"""
family.models
=============

A "Family" is the top-level sharing group. Membership is mediated by
``FamilyMember`` (a through-model) so we can attach per-family role and
granular sharing permissions to each person, independent of their
global ``accounts.User.role``.

Joining happens exclusively via a time-limited, single/multi-use
``Invitation`` code - never automatically by phone number or contact
list matching.
"""
import random
import string

from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_invite_code():
    alphabet = string.ascii_uppercase + string.digits
    # Exclude visually ambiguous characters
    alphabet = alphabet.translate(str.maketrans('', '', 'O0I1'))
    return ''.join(random.choices(alphabet, k=8))


class Family(models.Model):
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_families'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through='FamilyMember', related_name='families'
    )

    class Meta:
        db_table = 'family_family'
        verbose_name_plural = 'families'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def member_count(self):
        return self.memberships.filter(is_active=True).count()

    @property
    def online_member_count(self):
        from django.conf import settings as dj_settings
        threshold = timezone.now() - timezone.timedelta(minutes=dj_settings.ONLINE_THRESHOLD_MINUTES)
        return self.memberships.filter(
            is_active=True, user__last_login__isnull=False,
            user__profile__updated_at__gte=threshold,
        ).count()


class FamilyMember(models.Model):
    class FamilyRole(models.TextChoices):
        OWNER = 'owner', 'Owner / Admin'
        PARENT = 'parent', 'Parent'
        MEMBER = 'member', 'Member'

    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='family_memberships')
    role = models.CharField(max_length=10, choices=FamilyRole.choices, default=FamilyRole.MEMBER)

    # Granular permissions, editable by an Owner/Parent
    can_view_all_locations = models.BooleanField(default=True)
    can_view_history = models.BooleanField(default=True)
    can_manage_geofences = models.BooleanField(default=False)
    can_invite_members = models.BooleanField(default=False)
    can_remove_members = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'family_familymember'
        unique_together = ('family', 'user')
        ordering = ['role', 'joined_at']

    def __str__(self):
        return f'{self.user} in {self.family} ({self.role})'

    def deactivate(self):
        self.is_active = False
        self.left_at = timezone.now()
        self.save(update_fields=['is_active', 'left_at'])

    @property
    def is_owner_or_parent(self):
        return self.role in (self.FamilyRole.OWNER, self.FamilyRole.PARENT)


class Invitation(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        EXPIRED = 'expired', 'Expired'
        REVOKED = 'revoked', 'Revoked'

    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='invitations')
    code = models.CharField(max_length=12, unique=True, default=generate_invite_code)
    invited_email = models.EmailField(blank=True, help_text='Optional: restrict this code to one email address.')
    invited_role = models.CharField(max_length=10, choices=FamilyMember.FamilyRole.choices,
                                     default=FamilyMember.FamilyRole.MEMBER)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_invitations')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    max_uses = models.PositiveSmallIntegerField(default=1)
    use_count = models.PositiveSmallIntegerField(default=0)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='accepted_invitations'
    )

    class Meta:
        db_table = 'family_invitation'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.code} -> {self.family.name}'

    @property
    def is_valid(self):
        return (
            self.status == self.Status.PENDING
            and self.use_count < self.max_uses
            and timezone.now() < self.expires_at
        )

    def mark_used(self, user):
        self.use_count += 1
        self.accepted_by = user
        if self.use_count >= self.max_uses:
            self.status = self.Status.ACCEPTED
        self.save(update_fields=['use_count', 'accepted_by', 'status'])
