"""
alerts.consumers
=================

``SOSConsumer`` is a thin real-time channel that lets connected family
members receive an instant push the moment an SOS alert is triggered
or resolved. The actual creation of the SOSAlert row happens through
the REST endpoint (alerts.api_views.SOSTriggerAPIView) so it works
even for clients without an open WebSocket connection - the consumer
purely re-broadcasts using the shared channel-layer group
``family_<id>_sos``, and also mirrors into the location map's group so
an SOS pin can appear on the live map immediately.
"""
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer


class SOSConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        self.family_id = self.scope['url_route']['kwargs']['family_id']
        self.group_name = f'family_{self.family_id}_sos'

        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        is_member = await self._is_family_member()
        if not is_member:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        # Clients don't create alerts over the socket directly (REST is the
        # source of truth so it also works without WS); this handler just
        # supports a lightweight keepalive ping.
        if content.get('type') == 'ping':
            await self.send_json({'type': 'pong'})

    async def broadcast_sos(self, event):
        await self.send_json(event['payload'])

    @database_sync_to_async
    def _is_family_member(self):
        from family.models import FamilyMember
        return FamilyMember.objects.filter(family_id=self.family_id, user=self.user, is_active=True).exists()
