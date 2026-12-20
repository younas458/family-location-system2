from rest_framework import serializers

from geofence.models import Geofence, GeofenceEvent


class GeofenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Geofence
        fields = (
            'id', 'family', 'name', 'zone_type', 'latitude', 'longitude',
            'radius_meters', 'notify_on_enter', 'notify_on_exit', 'is_active',
            'created_by', 'created_at',
        )
        read_only_fields = ('created_by', 'created_at')


class GeofenceEventSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    geofence_name = serializers.CharField(source='geofence.name', read_only=True)

    class Meta:
        model = GeofenceEvent
        fields = ('id', 'geofence', 'geofence_name', 'user', 'username', 'event_type', 'latitude', 'longitude', 'occurred_at')
        read_only_fields = fields
