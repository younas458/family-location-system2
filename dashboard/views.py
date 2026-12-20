from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils import timezone

from alerts.models import SOSAlert
from family.models import FamilyMember
from location.models import LocationHistory


@login_required
def index_view(request):
    memberships = FamilyMember.objects.filter(user=request.user, is_active=True).select_related('family')

    if not memberships.exists():
        return render(request, 'dashboard/no_family.html')

    # Default to the first family the user belongs to; a family switcher
    # in the nav lets them jump between families if they belong to several.
    family_id = request.GET.get('family') or memberships.first().family_id
    membership = memberships.filter(family_id=family_id).first() or memberships.first()
    family = membership.family

    today = timezone.now().date()
    all_members = family.memberships.filter(is_active=True).select_related('user', 'user__profile', 'user__live_location')

    online_count = sum(1 for m in all_members if hasattr(m.user, 'live_location') and m.user.live_location.is_online)
    sharing_count = sum(1 for m in all_members if getattr(m.user.profile, 'location_consent', False))
    todays_updates = LocationHistory.objects.filter(family=family, recorded_at__date=today).count()
    recent_alerts = family.sos_alerts.select_related('triggered_by').all()[:5]

    context = {
        'memberships': memberships,
        'family': family,
        'membership': membership,
        'total_members': all_members.count(),
        'online_count': online_count,
        'sharing_count': sharing_count,
        'todays_updates': todays_updates,
        'recent_alerts': recent_alerts,
        'active_sos_count': family.sos_alerts.filter(status=SOSAlert.Status.ACTIVE).count(),
    }
    return render(request, 'dashboard/dashboard.html', context)
