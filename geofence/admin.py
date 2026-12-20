from django.contrib import admin

from geofence.models import Geofence, GeofenceMembership, GeofenceEvent


@admin.register(Geofence)
class GeofenceAdmin(admin.ModelAdmin):
    list_display = ('name', 'family', 'zone_type', 'radius_meters', 'is_active', 'created_at')
    list_filter = ('zone_type', 'is_active')
    search_fields = ('name', 'family__name')


@admin.register(GeofenceEvent)
class GeofenceEventAdmin(admin.ModelAdmin):
    list_display = ('user', 'geofence', 'event_type', 'occurred_at')
    list_filter = ('event_type',)
    search_fields = ('user__username', 'geofence__name')
    date_hierarchy = 'occurred_at'


admin.site.register(GeofenceMembership)
