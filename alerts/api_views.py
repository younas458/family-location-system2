from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from alerts.models import SOSAlert
from alerts.serializers import SOSAlertSerializer, SOSTriggerSerializer, SOSResolveSerializer
from family.models import FamilyMember
from notifications.utils import notify_family


class SOSTriggerAPIView(APIView):
    """
    POST /api/v1/alerts/sos/trigger/

    The single most safety-critical endpoint in the system: fires an
    emergency alert to every family member, carrying the triggering
    user's current location. Heavily throttled ('sos' scope) to absorb
    accidental repeated taps without silently dropping a genuine
    emergency (the throttle is generous - 10/minute).
    """
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'sos'

    def post(self, request):
        serializer = SOSTriggerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        family_id = data['family']

        if not FamilyMember.objects.filter(family_id=family_id, user=request.user, is_active=True).exists():
            return Response({'detail': 'You are not a member of this family.'}, status=status.HTTP_403_FORBIDDEN)

        alert = SOSAlert.objects.create(
            family_id=family_id, triggered_by=request.user,
            latitude=data['latitude'], longitude=data['longitude'],
            address=data.get('address', ''), message=data.get('message', ''),
        )

        name = request.user.get_full_name() or request.user.username
        notify_family(
            request.user, 'sos', f'🚨 SOS ALERT from {name}! Immediate attention needed.',
            family_id=family_id,
        )

        payload = SOSAlertSerializer(alert).data
        payload = {**payload, 'type': 'sos.alert'}

        channel_layer = get_channel_layer()
        if channel_layer is not None:
            async_to_sync(channel_layer.group_send)(f'family_{family_id}_sos', {
                'type': 'broadcast_sos', 'payload': payload,
            })
            # Also push onto the live-map socket group so a pin appears immediately.
            async_to_sync(channel_layer.group_send)(f'family_{family_id}_location', {
                'type': 'broadcast_sos', 'payload': payload,
            })

        return Response(SOSAlertSerializer(alert).data, status=status.HTTP_201_CREATED)


class SOSListAPIView(generics.ListAPIView):
    """GET /api/v1/alerts/sos/?family=<id>&status=active"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SOSAlertSerializer

    def get_queryset(self):
        family_ids = FamilyMember.objects.filter(
            user=self.request.user, is_active=True
        ).values_list('family_id', flat=True)
        qs = SOSAlert.objects.filter(family_id__in=family_ids).select_related('triggered_by')

        family_id = self.request.query_params.get('family')
        if family_id:
            qs = qs.filter(family_id=family_id)
        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        return qs


class SOSResolveAPIView(APIView):
    """POST /api/v1/alerts/sos/<id>/resolve/ {"false_alarm": false}"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            alert = SOSAlert.objects.get(pk=pk)
        except SOSAlert.DoesNotExist:
            return Response({'detail': 'Alert not found.'}, status=status.HTTP_404_NOT_FOUND)

        if not FamilyMember.objects.filter(family=alert.family, user=request.user, is_active=True).exists():
            return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)

        serializer = SOSResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        alert.resolve(request.user, false_alarm=serializer.validated_data['false_alarm'])

        channel_layer = get_channel_layer()
        if channel_layer is not None:
            async_to_sync(channel_layer.group_send)(f'family_{alert.family_id}_sos', {
                'type': 'broadcast_sos',
                'payload': {'type': 'sos.resolved', 'id': alert.id, 'status': alert.status},
            })

        return Response(SOSAlertSerializer(alert).data)
