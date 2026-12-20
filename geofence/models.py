"""
geofence.models
===============

A ``Geofence`` is a named circular safe zone (Home, School, Office...)
defined by a center point and radius. ``GeofenceEvent`` logs every
ENTER/EXIT transition so the notification/dashboard layers have an
audit trail, and so we don't spam duplicate notifications for a user
who is already inside a zone.
"""
from django.conf import settings
from django.db import models


class Geofence(models.Model):
    class ZoneType(models.TextChoices):
        HOME = 'home', 'Home'
        SCHOOL = 'school', 'School'
        OFFICE = 'office', 'Office'
        CUSTOM = 'custom', 'Custom'

    family = models.ForeignKey('family.Family', on_delete=models.CASCADE, related_name='geofences')
    name = models.CharField(max_length=100)
    zone_type = models.CharField(max_length=10, choices=ZoneType.choices, default=ZoneType.CUSTOM)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    radius_meters = models.PositiveIntegerField(default=150)
    notify_on_enter = models.BooleanField(default=True)
    notify_on_exit = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_geofences')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'geofence_geofence'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.family.name})'


class GeofenceMembership(models.Model):
    """Tracks whether a given user is currently considered 'inside' a
    given geofence, so we can detect ENTER/EXIT transitions instead of
    re-notifying on every single GPS ping."""
    geofence = models.ForeignKey(Geofence, on_delete=models.CASCADE, related_name='member_states')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='geofence_states')
    is_inside = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'geofence_membership'
        unique_together = ('geofence', 'user')


class GeofenceEvent(models.Model):
    class EventType(models.TextChoices):
        ENTER = 'enter', 'Entered'
        EXIT = 'exit', 'Exited'

    geofence = models.ForeignKey(Geofence, on_delete=models.CASCADE, related_name='events')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='geofence_events')
    event_type = models.CharField(max_length=5, choices=EventType.choices)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'geofence_geofenceevent'
        ordering = ['-occurred_at']

    def __str__(self):
        return f'{self.user} {self.event_type} {self.geofence.name}'
