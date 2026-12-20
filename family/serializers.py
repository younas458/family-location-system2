from django.utils import timezone
from datetime import timedelta
from rest_framework import serializers

from accounts.serializers import UserSerializer
from family.models import Family, FamilyMember, Invitation


class FamilyMemberSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = FamilyMember
        fields = (
            'id', 'user', 'role', 'can_view_all_locations', 'can_view_history',
            'can_manage_geofences', 'can_invite_members', 'can_remove_members',
            'is_active', 'joined_at', 'left_at',
        )
        read_only_fields = ('joined_at', 'left_at')


class FamilySerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(read_only=True)
    created_by = UserSerializer(read_only=True)

    class Meta:
        model = Family
        fields = ('id', 'name', 'description', 'created_by', 'member_count', 'created_at', 'updated_at')
        read_only_fields = ('created_by', 'created_at', 'updated_at')


class FamilyDetailSerializer(FamilySerializer):
    members = serializers.SerializerMethodField()

    class Meta(FamilySerializer.Meta):
        fields = FamilySerializer.Meta.fields + ('members',)

    def get_members(self, obj):
        qs = obj.memberships.filter(is_active=True).select_related('user', 'user__profile')
        return FamilyMemberSerializer(qs, many=True).data


class InvitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invitation
        fields = (
            'id', 'family', 'code', 'invited_email', 'invited_role', 'status',
            'max_uses', 'use_count', 'expires_at', 'created_at',
        )
        read_only_fields = ('code', 'status', 'use_count', 'created_at', 'family')

    def create(self, validated_data):
        validated_data.setdefault('expires_at', timezone.now() + timedelta(days=7))
        return super().create(validated_data)


class JoinFamilySerializer(serializers.Serializer):
    code = serializers.CharField(max_length=12)
