from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.StudentLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('admin-portal/login/', views.AdminLoginView.as_view(), name='admin_login'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),
    path('admin-portal/profile/', views.admin_profile_view, name='admin_profile'),
    path('admin-portal/profile/edit/', views.admin_edit_profile_view, name='admin_edit_profile'),
]