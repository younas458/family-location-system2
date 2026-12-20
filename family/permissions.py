from rest_framework.permissions import BasePermission

from family.models import FamilyMember


class IsFamilyMember(BasePermission):
    """Grants access only to active members of the family referenced by
    the view's `family_id` URL kwarg (or `.family` attribute on the object)."""
    message = 'You are not an active member of this family.'

    def has_permission(self, request, view):
        family_id = view.kwargs.get('family_id') or request.data.get('family')
        if not family_id:
            return True  # fall back to object-level check
        return FamilyMember.objects.filter(
            family_id=family_id, user=request.user, is_active=True
        ).exists()

    def has_object_permission(self, request, view, obj):
        family = getattr(obj, 'family', obj)
        return FamilyMember.objects.filter(family=family, user=request.user, is_active=True).exists()


class IsOwnerOrParent(BasePermission):
    message = 'Only family owners/parents can perform this action.'

    def has_permission(self, request, view):
        family_id = view.kwargs.get('family_id') or request.data.get('family')
        if not family_id:
            return True
        membership = FamilyMember.objects.filter(family_id=family_id, user=request.user, is_active=True).first()
        return bool(membership and membership.is_owner_or_parent)
