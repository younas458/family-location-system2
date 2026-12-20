from django.urls import path

from location import views

app_name = 'location'

urlpatterns = [
    path('<int:family_id>/map/', views.live_map_view, name='map'),
    path('<int:family_id>/history/', views.history_view, name='history'),
]
