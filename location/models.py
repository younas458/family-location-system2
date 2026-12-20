"""
location.models
================

Two models intentionally kept separate:

* ``LiveLocation`` - exactly one row per user; holds only the LATEST
  known GPS fix. This is what map views and dashboards read/subscribe
  to, so it stays a small, fast table.

* ``LocationHistory`` - an append-only log of every accepted GPS fix,
  used for route playback, date filtering, and CSV/PDF export. Rows
  older than ``settings.LOCATION_HISTORY_RETENTION_DAYS`` should be
  purged by the ``cleanup_old_history`` management command (see
  location/management/commands/cleanup_old_history.py).

Every write to either model MUST be preceded by a check of
``user.profile.location_consent`` - this is enforced in
location/api_views.py and location/consumers.py, not here, so that the
"never write without consent" rule is enforced at every entry point.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class LiveLocation(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='live_location')
    family = models.ForeignKey('family.Family', on_delete=models.CASCADE, related_name='live_locations')

    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    accuracy_meters = models.FloatField(null=True, blank=True)
    address = models.CharField(max_length=255, blank=True, help_text='Reverse-geocoded address, if available.')

    battery_level = models.PositiveSmallIntegerField(null=True, blank=True)
    is_sharing = models.BooleanField(default=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'location_livelocation'

    def __str__(self):
        return f'{self.user} @ ({self.latitude}, {self.longitude})'

    @property
    def is_online(self):
        threshold = timezone.now() - timezone.timedelta(minutes=settings.ONLINE_THRESHOLD_MINUTES)
        return self.is_sharing and self.updated_at >= threshold


class LocationHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='location_history')
    family = models.ForeignKey('family.Family', on_delete=models.CASCADE, related_name='location_history')

    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    accuracy_meters = models.FloatField(null=True, blank=True)
    address = models.CharField(max_length=255, blank=True)
    battery_level = models.PositiveSmallIntegerField(null=True, blank=True)

    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = 'location_locationhistory'
        ordering = ['-recorded_at']
        indexes = [
            models.Index(fields=['user', 'recorded_at']),
            models.Index(fields=['family', 'recorded_at']),
        ]

    def __str__(self):
        return f'{self.user} @ {self.recorded_at:%Y-%m-%d %H:%M}'
