from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from family.models import Family, FamilyMember, Invitation
from family.permissions import IsFamilyMember, IsOwnerOrParent
from family.serializers import (
    FamilySerializer, FamilyDetailSerializer, FamilyMemberSerializer,
    InvitationSerializer, JoinFamilySerializer,
)
from notifications.utils import notify_family


class FamilyViewSet(viewsets.ModelViewSet):
    """
    /api/v1/family/families/            list (mine) / create
    /api/v1/family/families/{id}/       retrieve / update / delete
    /api/v1/family/families/{id}/members/   list members
    /api/v1/family/families/{id}/invite/    create invitation
    /api/v1/family/families/{id}/remove_member/  remove a member
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = FamilySerializer

    def get_queryset(self):
        return Family.objects.filter(members=self.request.user).annotate(
            member_count_annotated=Count('memberships', filter=Q(memberships__is_active=True))
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FamilyDetailSerializer
        return FamilySerializer

    def perform_create(self, serializer):
        family = serializer.save(created_by=self.request.user)
        FamilyMember.objects.create(
            family=family, user=self.request.user, role=FamilyMember.FamilyRole.OWNER,
            can_manage_geofences=True, can_invite_members=True, can_remove_members=True,
        )

    @action(detail=True, methods=['get'])
    def members(self, request, pk=None):
        family = self.get_object()
        qs = family.memberships.filter(is_active=True).select_related('user', 'user__profile')
        return Response(FamilyMemberSerializer(qs, many=True).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsOwnerOrParent])
    def invite(self, request, pk=None):
        family = self.get_object()
        serializer = InvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invite = serializer.save(
            family=family, created_by=request.user,
            expires_at=timezone.now() + timedelta(days=7),
        )
        return Response(InvitationSerializer(invite).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='remove-member/(?P<member_id>[^/.]+)',
            permission_classes=[permissions.IsAuthenticated, IsOwnerOrParent])
    def remove_member(self, request, pk=None, member_id=None):
        family = self.get_object()
        member = family.memberships.filter(id=member_id).first()
        if not member:
            return Response({'detail': 'Member not found.'}, status=status.HTTP_404_NOT_FOUND)
        if member.role == FamilyMember.FamilyRole.OWNER:
            return Response({'detail': 'Cannot remove the family owner.'}, status=status.HTTP_400_BAD_REQUEST)
        member.deactivate()
        notify_family(member.user, 'member_left',
                       f'{member.user.get_full_name() or member.user.username} left {family.name}.', family=family)
        return Response({'detail': 'Member removed.'})


class JoinFamilyAPIView(viewsets.ViewSet):
    """POST /api/v1/family/join/ {"code": "ABC123"}"""
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request):
        serializer = JoinFamilySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data['code'].strip().upper()

        try:
            invite = Invitation.objects.select_related('family').get(code=code)
        except Invitation.DoesNotExist:
            return Response({'detail': 'Invalid invitation code.'}, status=status.HTTP_404_NOT_FOUND)

        if not invite.is_valid:
            return Response({'detail': 'This invitation has expired or been fully used.'},
                             status=status.HTTP_400_BAD_REQUEST)

        if invite.invited_email and invite.invited_email.lower() != request.user.email.lower():
            return Response({'detail': 'This invitation was issued for a different email.'},
                             status=status.HTTP_403_FORBIDDEN)

        membership, created = FamilyMember.objects.get_or_create(
            family=invite.family, user=request.user, defaults={'role': invite.invited_role},
        )
        if not created:
            membership.is_active = True
            membership.left_at = None
            membership.save(update_fields=['is_active', 'left_at'])

        invite.mark_used(request.user)
        notify_family(request.user, 'member_joined',
                       f'{request.user.get_full_name() or request.user.username} joined {invite.family.name}.',
                       family=invite.family)
        return Response(FamilyDetailSerializer(invite.family).data, status=status.HTTP_201_CREATED)
