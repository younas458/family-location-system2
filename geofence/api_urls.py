from rest_framework.routers import DefaultRouter

from geofence.api_views import GeofenceViewSet, GeofenceEventViewSet

app_name = 'geofence_api'

router = DefaultRouter()
router.register('geofences', GeofenceViewSet, basename='geofence')
router.register('events', GeofenceEventViewSet, basename='geofence-event')

urlpatterns = router.urls
