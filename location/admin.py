from django.contrib import admin

from location.models import LiveLocation, LocationHistory


@admin.register(LiveLocation)
class LiveLocationAdmin(admin.ModelAdmin):
    list_display = ('user', 'family', 'latitude', 'longitude', 'is_sharing', 'battery_level', 'updated_at')
    list_filter = ('is_sharing', 'family')
    search_fields = ('user__username', 'address')


@admin.register(LocationHistory)
class LocationHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'family', 'latitude', 'longitude', 'battery_level', 'recorded_at')
    list_filter = ('family',)
    search_fields = ('user__username', 'address')
    date_hierarchy = 'recorded_at'
