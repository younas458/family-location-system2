from django.urls import path

from location import api_views

app_name = 'location_api'

urlpatterns = [
    path('update/', api_views.LocationUpdateAPIView.as_view(), name='update'),
    path('current/', api_views.CurrentLocationsAPIView.as_view(), name='current'),
    path('history/', api_views.LocationHistoryAPIView.as_view(), name='history'),
    path('history/export/', api_views.LocationHistoryExportAPIView.as_view(), name='history_export'),
]
