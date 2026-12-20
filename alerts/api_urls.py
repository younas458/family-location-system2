from django.urls import path

from alerts import api_views

app_name = 'alerts_api'

urlpatterns = [
    path('sos/trigger/', api_views.SOSTriggerAPIView.as_view(), name='sos_trigger'),
    path('sos/', api_views.SOSListAPIView.as_view(), name='sos_list'),
    path('sos/<int:pk>/resolve/', api_views.SOSResolveAPIView.as_view(), name='sos_resolve'),
]
