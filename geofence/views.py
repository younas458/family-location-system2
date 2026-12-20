from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from family.models import FamilyMember
from geofence.forms import GeofenceForm
from geofence.models import Geofence


@login_required
def geofence_list_view(request, family_id):
    membership = get_object_or_404(FamilyMember, family_id=family_id, user=request.user, is_active=True)
    geofences = membership.family.geofences.filter(is_active=True)
    return render(request, 'geofence/geofence_list.html', {'family': membership.family, 'geofences': geofences, 'membership': membership})


@login_required
def geofence_create_view(request, family_id):
    membership = get_object_or_404(FamilyMember, family_id=family_id, user=request.user, is_active=True)
    if not (membership.can_manage_geofences or membership.is_owner_or_parent):
        messages.error(request, "You don't have permission to manage safe zones.")
        return redirect('geofence:list', family_id=family_id)

    if request.method == 'POST':
        form = GeofenceForm(request.POST)
        if form.is_valid():
            gf = form.save(commit=False)
            gf.family = membership.family
            gf.created_by = request.user
            gf.save()
            messages.success(request, f'Safe zone "{gf.name}" created.')
            return redirect('geofence:list', family_id=family_id)
    else:
        form = GeofenceForm()
    return render(request, 'geofence/geofence_form.html', {'form': form, 'family': membership.family})


@login_required
def geofence_delete_view(request, family_id, geofence_id):
    membership = get_object_or_404(FamilyMember, family_id=family_id, user=request.user, is_active=True)
    gf = get_object_or_404(Geofence, id=geofence_id, family_id=family_id)
    if not (membership.can_manage_geofences or membership.is_owner_or_parent):
        messages.error(request, "You don't have permission to manage safe zones.")
        return redirect('geofence:list', family_id=family_id)
    if request.method == 'POST':
        gf.is_active = False
        gf.save(update_fields=['is_active'])
        messages.success(request, f'Safe zone "{gf.name}" removed.')
        return redirect('geofence:list', family_id=family_id)
    return render(request, 'geofence/geofence_delete_confirm.html', {'geofence': gf, 'family': membership.family})
