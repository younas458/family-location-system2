from django.urls import path

from notifications import api_views

app_name = 'notifications_api'

urlpatterns = [
    path('', api_views.NotificationListAPIView.as_view(), name='list'),
    path('<int:pk>/read/', api_views.NotificationMarkReadAPIView.as_view(), name='mark_read'),
    path('read-all/', api_views.NotificationMarkAllReadAPIView.as_view(), name='mark_all_read'),
]
