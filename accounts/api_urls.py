from django.urls import path

from accounts import api_views

app_name = 'accounts_api'

urlpatterns = [
    path('register/', api_views.RegisterAPIView.as_view(), name='register'),
    path('me/', api_views.MeAPIView.as_view(), name='me'),
    path('consent/', api_views.ConsentAPIView.as_view(), name='consent'),
]
