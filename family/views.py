from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import timedelta

from family.forms import FamilyCreateForm, InvitationCreateForm, JoinFamilyForm, MemberPermissionForm
from family.models import Family, FamilyMember, Invitation
from notifications.utils import notify_family


def _get_membership_or_403(user, family_id):
    return get_object_or_404(FamilyMember, family_id=family_id, user=user, is_active=True)


@login_required
def family_list_view(request):
    memberships = FamilyMember.objects.filter(user=request.user, is_active=True).select_related('family')
    return render(request, 'family/family_list.html', {'memberships': memberships})


@login_required
def family_create_view(request):
    if request.method == 'POST':
        form = FamilyCreateForm(request.POST)
        if form.is_valid():
            fam = form.save(commit=False)
            fam.created_by = request.user
            fam.save()
            FamilyMember.objects.create(
                family=fam, user=request.user, role=FamilyMember.FamilyRole.OWNER,
                can_manage_geofences=True, can_invite_members=True, can_remove_members=True,
            )
            messages.success(request, f'Family "{fam.name}" created successfully.')
            return redirect('family:detail', family_id=fam.id)
    else:
        form = FamilyCreateForm()
    return render(request, 'family/family_create.html', {'form': form})


@login_required
def family_detail_view(request, family_id):
    membership = _get_membership_or_403(request.user, family_id)
    family = membership.family
    members = family.memberships.filter(is_active=True).select_related('user', 'user__profile')
    invitations = family.invitations.filter(status=Invitation.Status.PENDING).order_by('-created_at')
    return render(request, 'family/family_detail.html', {
        'family': family, 'membership': membership, 'members': members, 'invitations': invitations,
    })


@login_required
def invite_create_view(request, family_id):
    membership = _get_membership_or_403(request.user, family_id)
    if not (membership.can_invite_members or membership.is_owner_or_parent):
        messages.error(request, "You don't have permission to invite members.")
        return redirect('family:detail', family_id=family_id)

    if request.method == 'POST':
        form = InvitationCreateForm(request.POST)
        if form.is_valid():
            invite = form.save(commit=False)
            invite.family = membership.family
            invite.created_by = request.user
            invite.expires_at = timezone.now() + timedelta(days=7)
            invite.save()
            messages.success(request, f'Invitation created: {invite.code}')
            return redirect('family:detail', family_id=family_id)
    else:
        form = InvitationCreateForm()
    return render(request, 'family/invite_create.html', {'form': form, 'family': membership.family})


@login_required
def join_family_view(request):
    if request.method == 'POST':
        form = JoinFamilyForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code'].strip().upper()
            try:
                invite = Invitation.objects.select_related('family').get(code=code)
            except Invitation.DoesNotExist:
                messages.error(request, 'Invalid invitation code.')
                return render(request, 'family/join.html', {'form': form})

            if not invite.is_valid:
                messages.error(request, 'This invitation code has expired or already been used.')
                return render(request, 'family/join.html', {'form': form})

            if invite.invited_email and invite.invited_email.lower() != request.user.email.lower():
                messages.error(request, 'This invitation was issued for a different email address.')
                return render(request, 'family/join.html', {'form': form})

            membership, created = FamilyMember.objects.get_or_create(
                family=invite.family, user=request.user,
                defaults={'role': invite.invited_role},
            )
            if not created:
                membership.is_active = True
                membership.left_at = None
                membership.save(update_fields=['is_active', 'left_at'])

            invite.mark_used(request.user)
            notify_family(request.user, 'member_joined',
                           f'{request.user.get_full_name() or request.user.username} joined {invite.family.name}.',
                           family=invite.family)
            messages.success(request, f'You joined "{invite.family.name}"!')
            return redirect('family:detail', family_id=invite.family.id)
    else:
        form = JoinFamilyForm()
    return render(request, 'family/join.html', {'form': form})


@login_required
def member_permissions_view(request, family_id, member_id):
    membership = _get_membership_or_403(request.user, family_id)
    if not membership.is_owner_or_parent:
        messages.error(request, "You don't have permission to manage members.")
        return redirect('family:detail', family_id=family_id)

    target = get_object_or_404(FamilyMember, id=member_id, family_id=family_id)
    if request.method == 'POST':
        form = MemberPermissionForm(request.POST, instance=target)
        if form.is_valid():
            form.save()
            messages.success(request, f'Permissions updated for {target.user}.')
            return redirect('family:detail', family_id=family_id)
    else:
        form = MemberPermissionForm(instance=target)
    return render(request, 'family/member_permissions.html', {'form': form, 'target': target, 'family': membership.family})


@login_required
def remove_member_view(request, family_id, member_id):
    membership = _get_membership_or_403(request.user, family_id)
    if not (membership.can_remove_members or membership.is_owner_or_parent):
        messages.error(request, "You don't have permission to remove members.")
        return redirect('family:detail', family_id=family_id)

    target = get_object_or_404(FamilyMember, id=member_id, family_id=family_id)
    if target.role == FamilyMember.FamilyRole.OWNER:
        messages.error(request, 'The family owner cannot be removed.')
        return redirect('family:detail', family_id=family_id)

    if request.method == 'POST':
        target.deactivate()
        notify_family(target.user, 'member_left',
                       f'{target.user.get_full_name() or target.user.username} left {membership.family.name}.',
                       family=membership.family)
        messages.success(request, f'{target.user} removed from the family.')
        return redirect('family:detail', family_id=family_id)
    return render(request, 'family/remove_member_confirm.html', {'target': target, 'family': membership.family})
