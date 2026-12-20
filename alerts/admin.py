from django.contrib import admin

from alerts.models import SOSAlert


@admin.register(SOSAlert)
class SOSAlertAdmin(admin.ModelAdmin):
    list_display = ('triggered_by', 'family', 'status', 'triggered_at', 'resolved_at')
    list_filter = ('status', 'family')
    search_fields = ('triggered_by__username', 'family__name')
    date_hierarchy = 'triggered_at'
