"""
location.consumers
===================

``LiveLocationConsumer`` powers real-time GPS updates for a single
family. Each connected client (browser tab) joins the channel-layer
group ``family_<id>_location``. When a client sends a location update,
we validate consent + family membership, persist it, and broadcast the
new position to everyone else in the group - including the sender, so
every open tab stays in sync.

Message shape (client -> server):
    {"type": "location.update", "latitude": 24.7136, "longitude": 46.6753,
     "accuracy": 12.4, "battery": 78, "address": "Riyadh, SA"}

Message shape (server -> client), broadcast to the group:
    {"type": "location.update", "user_id": 5, "username": "sara",
     "full_name": "Sara Khan", "latitude": ..., "longitude": ...,
     "address": ..., "battery": 78, "updated_at": "...", "is_online": true}
"""
import json
from datetime import timedelta

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.utils import timezone


class LiveLocationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        self.family_id = self.scope['url_route']['kwargs']['family_id']
        self.group_name = f'family_{self.family_id}_location'

        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        is_member = await self._is_family_member()
        if not is_member:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Immediately push current snapshot of everyone's last-known location.
        snapshot = await self._get_family_snapshot()
        await self.send_json({'type': 'location.snapshot', 'members': snapshot})

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            # Mark sharing as paused for this connection's user if they
            # have no other open sockets is out of scope for this simple
            # implementation; the ONLINE_THRESHOLD_MINUTES staleness
            # check in models covers "went offline silently" cases.

    async def receive_json(self, content, **kwargs):
        msg_type = content.get('type')
        if msg_type == 'location.update':
            await self._handle_location_update(content)
        elif msg_type == 'ping':
            await self.send_json({'type': 'pong'})

    async def _handle_location_update(self, content):
        try:
            lat = float(content['latitude'])
            lng = float(content['longitude'])
        except (KeyError, TypeError, ValueError):
            await self.send_json({'type': 'error', 'detail': 'Invalid latitude/longitude.'})
            return

        has_consent = await self._has_consent()
        if not has_consent:
            await self.send_json({'type': 'error', 'detail': 'Location consent not granted.'})
            return

        accuracy = content.get('accuracy')
        battery = content.get('battery')
        address = content.get('address', '')

        payload = await self._save_location(lat, lng, accuracy, battery, address)

        # Check geofence transitions (enter/exit safe zones) after saving.
        await self._check_geofences(lat, lng)

        await self.channel_layer.group_send(self.group_name, {
            'type': 'broadcast_location',
            'payload': payload,
        })

    async def broadcast_location(self, event):
        await self.send_json(event['payload'])

    # -- SOS pass-through (allows the map screen to also show SOS pins) ----
    async def broadcast_sos(self, event):
        await self.send_json(event['payload'])

    # -- DB helpers ----------------------------------------------------------
    @database_sync_to_async
    def _is_family_member(self):
        from family.models import FamilyMember
        return FamilyMember.objects.filter(family_id=self.family_id, user=self.user, is_active=True).exists()

    @database_sync_to_async
    def _has_consent(self):
        return getattr(self.user.profile, 'location_consent', False)

    @database_sync_to_async
    def _save_location(self, lat, lng, accuracy, battery, address):
        from location.models import LiveLocation, LocationHistory

        live, _ = LiveLocation.objects.update_or_create(
            user=self.user,
            defaults={
                'family_id': self.family_id, 'latitude': lat, 'longitude': lng,
                'accuracy_meters': accuracy, 'address': address, 'battery_level': battery,
                'is_sharing': True,
            }
        )
        LocationHistory.objects.create(
            user=self.user, family_id=self.family_id, latitude=lat, longitude=lng,
            accuracy_meters=accuracy, address=address, battery_level=battery,
        )
        if battery is not None:
            profile = self.user.profile
            profile.battery_level = battery
            profile.save(update_fields=['battery_level'])

        return {
            'type': 'location.update',
            'user_id': self.user.id,
            'username': self.user.username,
            'full_name': self.user.get_full_name() or self.user.username,
            'avatar_url': profile_avatar_url(self.user),
            'latitude': lat,
            'longitude': lng,
            'accuracy': accuracy,
            'address': address,
            'battery': battery,
            'updated_at': timezone.now().isoformat(),
            'is_online': True,
        }

    @database_sync_to_async
    def _get_family_snapshot(self):
        from location.models import LiveLocation
        threshold = timezone.now() - timedelta(minutes=5)
        qs = LiveLocation.objects.filter(family_id=self.family_id).select_related('user', 'user__profile')
        results = []
        for loc in qs:
            results.append({
                'user_id': loc.user_id,
                'username': loc.user.username,
                'full_name': loc.user.get_full_name() or loc.user.username,
                'avatar_url': profile_avatar_url(loc.user),
                'latitude': float(loc.latitude),
                'longitude': float(loc.longitude),
                'accuracy': loc.accuracy_meters,
                'address': loc.address,
                'battery': loc.battery_level,
                'updated_at': loc.updated_at.isoformat(),
                'is_online': loc.is_sharing and loc.updated_at >= threshold,
            })
        return results

    @database_sync_to_async
    def _check_geofences(self, lat, lng):
        from geofence.utils import evaluate_geofences_for_user
        evaluate_geofences_for_user(self.user, self.family_id, lat, lng)


def profile_avatar_url(user):
    try:
        if user.profile.avatar:
            return user.profile.avatar.url
    except Exception:
        pass
    return ''
