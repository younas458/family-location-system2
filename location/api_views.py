import csv
import io

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from family.models import FamilyMember
from family.permissions import IsFamilyMember
from geofence.utils import evaluate_geofences_for_user
from location.models import LiveLocation, LocationHistory
from location.serializers import LiveLocationSerializer, LocationUpdateSerializer, LocationHistorySerializer


class LocationUpdateAPIView(APIView):
    """
    POST /api/v1/location/update/

    HTTP fallback for pushing a GPS fix (used when WebSockets aren't
    available). Enforces the same consent + membership + throttle rules
    as the WebSocket path, and broadcasts to the same channel-layer group
    so connected map clients stay in sync regardless of which transport
    was used to submit the update.
    """
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'location_update'

    def post(self, request):
        serializer = LocationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        family_id = data['family']

        if not FamilyMember.objects.filter(family_id=family_id, user=request.user, is_active=True).exists():
            return Response({'detail': 'You are not a member of this family.'}, status=status.HTTP_403_FORBIDDEN)

        profile = request.user.profile
        if not profile.location_consent:
            return Response(
                {'detail': 'Location sharing consent has not been granted. Enable it in your profile first.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        lat, lng = data['latitude'], data['longitude']
        accuracy = data.get('accuracy')
        battery = data.get('battery')
        address = data.get('address', '')

        live, _ = LiveLocation.objects.update_or_create(
            user=request.user,
            defaults={
                'family_id': family_id, 'latitude': lat, 'longitude': lng, 'accuracy_meters': accuracy,
                'address': address, 'battery_level': battery, 'is_sharing': True,
            }
        )
        LocationHistory.objects.create(
            user=request.user, family_id=family_id, latitude=lat, longitude=lng,
            accuracy_meters=accuracy, address=address, battery_level=battery,
        )
        if battery is not None:
            profile.battery_level = battery
            profile.save(update_fields=['battery_level'])

        evaluate_geofences_for_user(request.user, family_id, float(lat), float(lng))

        # Push to WebSocket-connected clients too.
        channel_layer = get_channel_layer()
        if channel_layer is not None:
            async_to_sync(channel_layer.group_send)(f'family_{family_id}_location', {
                'type': 'broadcast_location',
                'payload': {
                    'type': 'location.update',
                    'user_id': request.user.id,
                    'username': request.user.username,
                    'full_name': request.user.get_full_name() or request.user.username,
                    'latitude': float(lat), 'longitude': float(lng),
                    'accuracy': accuracy, 'address': address, 'battery': battery,
                    'updated_at': timezone.now().isoformat(), 'is_online': True,
                },
            })

        return Response(LiveLocationSerializer(live).data, status=status.HTTP_200_OK)


class CurrentLocationsAPIView(generics.ListAPIView):
    """GET /api/v1/location/current/?family=<id> - live positions of all members."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LiveLocationSerializer

    def get_queryset(self):
        family_id = self.request.query_params.get('family')
        qs = LiveLocation.objects.select_related('user', 'user__profile')
        if family_id:
            if not FamilyMember.objects.filter(family_id=family_id, user=self.request.user, is_active=True).exists():
                return LiveLocation.objects.none()
            qs = qs.filter(family_id=family_id)
        else:
            member_family_ids = FamilyMember.objects.filter(
                user=self.request.user, is_active=True
            ).values_list('family_id', flat=True)
            qs = qs.filter(family_id__in=member_family_ids)
        return qs


class LocationHistoryAPIView(generics.ListAPIView):
    """
    GET /api/v1/location/history/?family=<id>&user=<id>&date_from=YYYY-MM-DD&date_to=YYYY-MM-DD
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LocationHistorySerializer

    def get_queryset(self):
        family_id = self.request.query_params.get('family')
        if not family_id or not FamilyMember.objects.filter(
            family_id=family_id, user=self.request.user, is_active=True
        ).exists():
            return LocationHistory.objects.none()

        qs = LocationHistory.objects.filter(family_id=family_id)

        user_id = self.request.query_params.get('user')
        if user_id:
            qs = qs.filter(user_id=user_id)

        date_from = parse_date(self.request.query_params.get('date_from', '') or '')
        date_to = parse_date(self.request.query_params.get('date_to', '') or '')
        if date_from:
            qs = qs.filter(recorded_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(recorded_at__date__lte=date_to)

        return qs.order_by('-recorded_at')[:5000]


class LocationHistoryExportAPIView(APIView):
    """
    GET /api/v1/location/history/export/?family=<id>&user=<id>&format=csv|pdf
        &date_from=YYYY-MM-DD&date_to=YYYY-MM-DD
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        family_id = request.query_params.get('family')
        if not family_id or not FamilyMember.objects.filter(
            family_id=family_id, user=request.user, is_active=True
        ).exists():
            return Response({'detail': 'Not authorized for this family.'}, status=status.HTTP_403_FORBIDDEN)

        qs = LocationHistory.objects.filter(family_id=family_id).select_related('user')
        user_id = request.query_params.get('user')
        if user_id:
            qs = qs.filter(user_id=user_id)
        date_from = parse_date(request.query_params.get('date_from', '') or '')
        date_to = parse_date(request.query_params.get('date_to', '') or '')
        if date_from:
            qs = qs.filter(recorded_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(recorded_at__date__lte=date_to)
        qs = qs.order_by('-recorded_at')[:20000]

        fmt = request.query_params.get('format', 'csv').lower()
        if fmt == 'pdf':
            return self._export_pdf(qs)
        return self._export_csv(qs)

    @staticmethod
    def _export_csv(qs):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="location_history.csv"'
        writer = csv.writer(response)
        writer.writerow(['User', 'Latitude', 'Longitude', 'Accuracy (m)', 'Address', 'Battery %', 'Recorded At'])
        for row in qs:
            writer.writerow([
                row.user.get_full_name() or row.user.username, row.latitude, row.longitude,
                row.accuracy_meters or '', row.address, row.battery_level or '', row.recorded_at.isoformat(),
            ])
        return response

    @staticmethod
    def _export_pdf(qs):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        elements = [Paragraph('Family Location History', styles['Title'])]

        data = [['User', 'Latitude', 'Longitude', 'Address', 'Battery %', 'Recorded At']]
        for row in qs:
            data.append([
                row.user.get_full_name() or row.user.username, str(row.latitude), str(row.longitude),
                row.address or '-', str(row.battery_level or '-'), row.recorded_at.strftime('%Y-%m-%d %H:%M'),
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f2f2')]),
        ]))
        elements.append(table)
        doc.build(elements)

        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="location_history.pdf"'
        return response
