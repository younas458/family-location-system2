from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

from notifications.models import Notification


@login_required
def notification_list_view(request):
    notifications = request.user.notifications.all()[:50]
    return render(request, 'notifications/notification_list.html', {'notifications': notifications})


@login_required
@require_POST
def mark_all_read_view(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect('notifications:list')
