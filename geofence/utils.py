"""
geofence.utils
==============

Pure-Python haversine distance calculation (no external geo library
required) plus the core "did the user just enter/exit a safe zone"
evaluator, called from both the WebSocket consumer and the REST
fallback endpoint every time a new GPS fix is accepted.
"""
import math

from geofence.models import Geofence, GeofenceMembership, GeofenceEvent


def haversine_meters(lat1, lon1, lat2, lon2):
    """Great-circle distance between two points in meters."""
    R = 6371000  # Earth radius in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def evaluate_geofences_for_user(user, family_id, lat, lng):
    """
    For every active geofence belonging to the family, determine whether
    the user is currently inside it, compare against their last known
    state, and fire an ENTER/EXIT event + notification on transition.

    Returns a list of GeofenceEvent instances created (may be empty).
    """
    from notifications.utils import notify_family

    created_events = []
    geofences = Geofence.objects.filter(family_id=family_id, is_active=True)

    for gf in geofences:
        distance = haversine_meters(lat, lng, float(gf.latitude), float(gf.longitude))
        currently_inside = distance <= gf.radius_meters

        state, _ = GeofenceMembership.objects.get_or_create(geofence=gf, user=user)
        was_inside = state.is_inside

        if currently_inside == was_inside:
            continue  # no transition

        state.is_inside = currently_inside
        state.save(update_fields=['is_inside', 'updated_at'])

        event_type = GeofenceEvent.EventType.ENTER if currently_inside else GeofenceEvent.EventType.EXIT
        event = GeofenceEvent.objects.create(
            geofence=gf, user=user, event_type=event_type, latitude=lat, longitude=lng,
        )
        created_events.append(event)

        should_notify = (currently_inside and gf.notify_on_enter) or (not currently_inside and gf.notify_on_exit)
        if should_notify:
            verb = 'entered' if currently_inside else 'left'
            name = user.get_full_name() or user.username
            notify_family(
                user, 'geofence_enter' if currently_inside else 'geofence_exit',
                f'{name} {verb} the "{gf.name}" zone.',
                family=gf.family,
            )

    return created_events
