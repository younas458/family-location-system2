"""
Central WebSocket URL routing. Each app defines its own consumer(s);
we import and combine them here so family_location_system.asgi stays thin.
"""
from location.consumers import LiveLocationConsumer
from alerts.consumers import SOSConsumer
from notifications.consumers import NotificationConsumer
from django.urls import re_path

websocket_urlpatterns = [
    # ws://host/ws/location/<family_id>/
    re_path(r'^ws/location/(?P<family_id>\d+)/$', LiveLocationConsumer.as_asgi()),
    # ws://host/ws/sos/<family_id>/
    re_path(r'^ws/sos/(?P<family_id>\d+)/$', SOSConsumer.as_asgi()),
    # ws://host/ws/notifications/
    re_path(r'^ws/notifications/$', NotificationConsumer.as_asgi()),
]
