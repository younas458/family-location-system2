"""
Root URL configuration.

Web (server-rendered) views live under normal paths; all JSON REST APIs
are namespaced under /api/ so the same backend can serve a future mobile
app.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # Server-rendered app pages
    path('', include('dashboard.urls')),
    path('accounts/', include('accounts.urls')),
    path('family/', include('family.urls')),
    path('location/', include('location.urls')),
    path('geofence/', include('geofence.urls')),
    path('alerts/', include('alerts.urls')),
    path('notifications/', include('notifications.urls')),

    # REST API v1
    path('api/v1/accounts/', include('accounts.api_urls')),
    path('api/v1/family/', include('family.api_urls')),
    path('api/v1/location/', include('location.api_urls')),
    path('api/v1/geofence/', include('geofence.api_urls')),
    path('api/v1/alerts/', include('alerts.api_urls')),
    path('api/v1/notifications/', include('notifications.api_urls')),

    # JWT auth endpoints for API clients
    path('api/v1/token/', include('accounts.token_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
