from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordResetConfirmView
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.utils import timezone

from accounts.forms import RegistrationForm, ProfileForm, LocationConsentForm
from notifications.utils import notify_family


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome, {user.first_name or user.username}! Your account has been created.')
            return redirect('accounts:consent')
    else:
        form = RegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


class FamilyLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:login')


@login_required
def profile_view(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=profile, user=request.user)
    return render(request, 'accounts/profile.html', {'form': form, 'profile': profile})


@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully.')
            return redirect('accounts:profile')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form})


@login_required
def consent_view(request):
    """Dedicated, explicit GDPR-style consent screen shown after signup
    and reachable any time from the profile page to revoke consent."""
    profile = request.user.profile
    if request.method == 'POST':
        form = LocationConsentForm(request.POST)
        if form.is_valid():
            if form.cleaned_data['consent']:
                was_off = not profile.location_consent
                profile.grant_location_consent()
                if was_off:
                    notify_family(request.user, 'location_enabled',
                                  f'{request.user.get_full_name() or request.user.username} enabled location sharing.')
                messages.success(request, 'Location sharing enabled. Thank you for consenting.')
            else:
                if profile.location_consent:
                    profile.revoke_location_consent()
                    notify_family(request.user, 'location_disabled',
                                  f'{request.user.get_full_name() or request.user.username} disabled location sharing.')
                messages.info(request, 'Location sharing disabled.')
            return redirect('dashboard:index')
    else:
        form = LocationConsentForm(initial={'consent': profile.location_consent})
    return render(request, 'accounts/consent.html', {'form': form, 'profile': profile})


class FamilyPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/password_reset_email.html'
    success_url = reverse_lazy('accounts:password_reset_done')


class FamilyPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:login')
