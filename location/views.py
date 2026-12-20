from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404

from family.models import FamilyMember


@login_required
def live_map_view(request, family_id):
    membership = get_object_or_404(FamilyMember, family_id=family_id, user=request.user, is_active=True)
    return render(request, 'location/map.html', {
        'family': membership.family,
        'membership': membership,
    })


@login_required
def history_view(request, family_id):
    membership = get_object_or_404(FamilyMember, family_id=family_id, user=request.user, is_active=True)
    members = membership.family.memberships.filter(is_active=True).select_related('user')
    return render(request, 'location/history.html', {
        'family': membership.family,
        'membership': membership,
        'members': members,
    })
