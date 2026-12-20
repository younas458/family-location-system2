def unread_notifications(request):
    """Injects `unread_notification_count` into every template context
    so the base layout's bell icon badge always stays current."""
    if request.user.is_authenticated:
        count = request.user.notifications.filter(is_read=False).count()
        return {'unread_notification_count': count}
    return {'unread_notification_count': 0}
