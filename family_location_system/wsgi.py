"""
WSGI config. Provided for compatibility with hosts that don't support
ASGI/WebSockets. When using WSGI, live-location updates will fall back
to REST polling instead of WebSocket push (see static/js/websocket.js).
"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'family_location_system.settings')

application = get_wsgi_application()
