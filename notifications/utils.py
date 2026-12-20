"""
notifications.utils
====================

``notify_family`` is the single fan-out point used by accounts, family,
location(geofence), and alerts to create in-app Notification rows for
every *other* active member of a family, and push them in real time
over the /ws/notifications/ WebSocket to whoever is currently online.
"""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def notify_family(actor, notification_type, message, family=None, family_id=None, exclude_actor=True):
    """
    Create a Notification for every active member of the given family
    (or every family the actor belongs to, if family isn't specified)
    and push it live over WebSocket to connected recipients.
    """
    from family.models import FamilyMember
    from notifications.models import Notification

    if family is None and family_id is not None:
        from family.models import Family
        family = Family.objects.filter(id=family_id).first()

    if family is not None:
        memberships = FamilyMember.objects.filter(family=family, is_active=True).select_related('user')
    else:
        memberships = FamilyMember.objects.filter(user__family_memberships__user=actor, is_active=True).select_related('user')

    channel_layer = get_channel_layer()
    created = []

    for membership in memberships:
        recipient = membership.user
        if exclude_actor and recipient_id_equals(recipient, actor):
            continue
        notif = Notification.objects.create(
            recipient=recipient, actor=actor, family=family,
            notification_type=notification_type, message=message,
        )
        created.append(notif)

        if channel_layer is not None:
            async_to_sync(channel_layer.group_send)(f'user_{recipient.id}_notifications', {
                'type': 'broadcast_notification',
                'payload': {
                    'type': 'notification.new',
                    'id': notif.id,
                    'notification_type': notif.notification_type,
                    'message': notif.message,
                    'created_at': notif.created_at.isoformat(),
                    'is_read': False,
                },
            })

    return created


def recipient_id_equals(recipient, actor):
    return actor is not None and recipient.id == actor.id
