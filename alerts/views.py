from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from alerts.models import SOSAlert
from family.models import FamilyMember


@login_required
def sos_list_view(request, family_id):
    membership = get_object_or_404(FamilyMember, family_id=family_id, user=request.user, is_active=True)
    alerts = membership.family.sos_alerts.select_related('triggered_by').all()[:100]
    return render(request, 'alerts/sos_list.html', {'family': membership.family, 'alerts': alerts, 'membership': membership})


@login_required
def sos_resolve_view(request, family_id, alert_id):
    membership = get_object_or_404(FamilyMember, family_id=family_id, user=request.user, is_active=True)
    alert = get_object_or_404(SOSAlert, id=alert_id, family_id=family_id)
    if request.method == 'POST':
        false_alarm = request.POST.get('false_alarm') == 'on'
        alert.resolve(request.user, false_alarm=false_alarm)
        messages.success(request, 'Alert marked as resolved.')
        return redirect('alerts:sos_list', family_id=family_id)
    return render(request, 'alerts/sos_resolve_confirm.html', {'alert': alert, 'family': membership.family})
