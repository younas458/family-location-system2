from rest_framework import serializers

from alerts.models import SOSAlert


class SOSAlertSerializer(serializers.ModelSerializer):
    triggered_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SOSAlert
        fields = (
            'id', 'family', 'triggered_by', 'triggered_by_name', 'latitude', 'longitude',
            'address', 'message', 'status', 'triggered_at', 'resolved_at', 'resolved_by',
        )
        read_only_fields = ('triggered_by', 'status', 'triggered_at', 'resolved_at', 'resolved_by')

    def get_triggered_by_name(self, obj):
        return obj.triggered_by.get_full_name() or obj.triggered_by.username


class SOSTriggerSerializer(serializers.Serializer):
    family = serializers.IntegerField()
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    address = serializers.CharField(required=False, allow_blank=True, max_length=255)
    message = serializers.CharField(required=False, allow_blank=True, max_length=255)


class SOSResolveSerializer(serializers.Serializer):
    false_alarm = serializers.BooleanField(default=False)
