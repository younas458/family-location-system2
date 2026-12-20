"""
alerts.models
=============

An ``SOSAlert`` is triggered by a single tap of the SOS button in the
UI. It always carries the user's current GPS fix (pulled from
LiveLocation at trigger-time) so responders instantly see where the
person was when they raised the alarm. Alerts stay ``active`` until a
family member (often the triggering user themselves, once safe)
resolves it.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class SOSAlert(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        RESOLVED = 'resolved', 'Resolved'
        FALSE_ALARM = 'false_alarm', 'False Alarm'

    family = models.ForeignKey('family.Family', on_delete=models.CASCADE, related_name='sos_alerts')
    triggered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sos_alerts')

    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    address = models.CharField(max_length=255, blank=True)
    message = models.CharField(max_length=255, blank=True, help_text='Optional note sent along with the alert.')

    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE)
    triggered_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_sos_alerts'
    )

    class Meta:
        db_table = 'alerts_sosalert'
        ordering = ['-triggered_at']

    def __str__(self):
        return f'SOS from {self.triggered_by} @ {self.triggered_at:%Y-%m-%d %H:%M}'

    def resolve(self, user, false_alarm=False):
        self.status = self.Status.FALSE_ALARM if false_alarm else self.Status.RESOLVED
        self.resolved_at = timezone.now()
        self.resolved_by = user
        self.save(update_fields=['status', 'resolved_at', 'resolved_by'])
