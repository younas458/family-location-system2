from django.urls import path
from rest_framework.routers import DefaultRouter

from family.api_views import FamilyViewSet, JoinFamilyAPIView

app_name = 'family_api'

router = DefaultRouter()
router.register('families', FamilyViewSet, basename='family')

urlpatterns = [
    path('join/', JoinFamilyAPIView.as_view({'post': 'create'}), name='join'),
] + router.urls
