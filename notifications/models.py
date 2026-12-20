from django.conf import settings
from django.db import models


class Notification(models.Model):
    class NotificationType(models.TextChoices):
        MEMBER_JOINED = 'member_joined', 'Member Joined'
        MEMBER_LEFT = 'member_left', 'Member Left'
        LOCATION_ENABLED = 'location_enabled', 'Location Sharing Enabled'
        LOCATION_DISABLED = 'location_disabled', 'Location Sharing Disabled'
        LOW_BATTERY = 'low_battery', 'Low Battery'
        GEOFENCE_ENTER = 'geofence_enter', 'Entered Safe Zone'
        GEOFENCE_EXIT = 'geofence_exit', 'Exited Safe Zone'
        SOS = 'sos', 'SOS Alert'

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    family = models.ForeignKey('family.Family', on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    notification_type = models.CharField(max_length=20, choices=NotificationType.choices)
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications_notification'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['recipient', 'is_read'])]

    def __str__(self):
        return f'{self.notification_type} -> {self.recipient}'
