from django.urls import path

from geofence import views

app_name = 'geofence'

urlpatterns = [
    path('<int:family_id>/', views.geofence_list_view, name='list'),
    path('<int:family_id>/create/', views.geofence_create_view, name='create'),
    path('<int:family_id>/<int:geofence_id>/delete/', views.geofence_delete_view, name='delete'),
]
