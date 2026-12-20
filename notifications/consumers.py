"""
notifications.consumers
========================

Each authenticated user joins a personal group ``user_<id>_notifications``
the moment they open any page with a live connection, so
notifications.utils.notify_family can push instantly regardless of
which family/page they're currently viewing.
"""
from channels.generic.websocket import AsyncJsonWebsocketConsumer


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        self.group_name = f'user_{self.user.id}_notifications'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if content.get('type') == 'ping':
            await self.send_json({'type': 'pong'})

    async def broadcast_notification(self, event):
        await self.send_json(event['payload'])
