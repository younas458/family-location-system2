from django.urls import path

from alerts import views

app_name = 'alerts'

urlpatterns = [
    path('<int:family_id>/', views.sos_list_view, name='sos_list'),
    path('<int:family_id>/<int:alert_id>/resolve/', views.sos_resolve_view, name='sos_resolve'),
]
