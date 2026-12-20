from rest_framework import serializers

from location.models import LiveLocation, LocationHistory


class LiveLocationSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    full_name = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    is_online = serializers.BooleanField(read_only=True)

    class Meta:
        model = LiveLocation
        fields = (
            'id', 'user', 'username', 'full_name', 'avatar_url', 'family', 'latitude', 'longitude',
            'accuracy_meters', 'address', 'battery_level', 'is_sharing', 'is_online', 'updated_at',
        )
        read_only_fields = ('id', 'user', 'updated_at')

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username

    def get_avatar_url(self, obj):
        try:
            return obj.user.profile.avatar.url if obj.user.profile.avatar else None
        except Exception:
            return None


class LocationUpdateSerializer(serializers.Serializer):
    """Input serializer for POST /api/v1/location/update/"""
    family = serializers.IntegerField()
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    accuracy = serializers.FloatField(required=False, allow_null=True)
    battery = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=100)
    address = serializers.CharField(required=False, allow_blank=True, max_length=255)


class LocationHistorySerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = LocationHistory
        fields = (
            'id', 'user', 'username', 'family', 'latitude', 'longitude',
            'accuracy_meters', 'address', 'battery_level', 'recorded_at',
        )
        read_only_fields = fields
