from django.urls import path

from family import views

app_name = 'family'

urlpatterns = [
    path('', views.family_list_view, name='list'),
    path('create/', views.family_create_view, name='create'),
    path('join/', views.join_family_view, name='join'),
    path('<int:family_id>/', views.family_detail_view, name='detail'),
    path('<int:family_id>/invite/', views.invite_create_view, name='invite_create'),
    path('<int:family_id>/members/<int:member_id>/permissions/', views.member_permissions_view, name='member_permissions'),
    path('<int:family_id>/members/<int:member_id>/remove/', views.remove_member_view, name='remove_member'),
]
