from rest_framework import viewsets, permissions

from family.models import FamilyMember
from family.permissions import IsFamilyMember
from geofence.models import Geofence, GeofenceEvent
from geofence.serializers import GeofenceSerializer, GeofenceEventSerializer


class GeofenceViewSet(viewsets.ModelViewSet):
    """
    /api/v1/geofence/geofences/?family=<id>
    Full CRUD for safe zones. Only members who can_manage_geofences
    (or owners/parents) may create/update/delete.
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = GeofenceSerializer

    def get_queryset(self):
        family_ids = FamilyMember.objects.filter(
            user=self.request.user, is_active=True
        ).values_list('family_id', flat=True)
        qs = Geofence.objects.filter(family_id__in=family_ids)
        family_id = self.request.query_params.get('family')
        if family_id:
            qs = qs.filter(family_id=family_id)
        return qs

    def perform_create(self, serializer):
        family = serializer.validated_data['family']
        membership = FamilyMember.objects.filter(family=family, user=self.request.user, is_active=True).first()
        if not membership or not (membership.can_manage_geofences or membership.is_owner_or_parent):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You don't have permission to manage geofences for this family.")
        serializer.save(created_by=self.request.user)


class GeofenceEventViewSet(viewsets.ReadOnlyModelViewSet):
    """/api/v1/geofence/events/?family=<id> - audit log of enter/exit events."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = GeofenceEventSerializer

    def get_queryset(self):
        family_ids = FamilyMember.objects.filter(
            user=self.request.user, is_active=True
        ).values_list('family_id', flat=True)
        qs = GeofenceEvent.objects.filter(geofence__family_id__in=family_ids).select_related('geofence', 'user')
        family_id = self.request.query_params.get('family')
        if family_id:
            qs = qs.filter(geofence__family_id=family_id)
        return qs.order_by('-occurred_at')[:500]
