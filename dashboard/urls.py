from django.urls import path
from . import views

urlpatterns = [
    path('admin-portal/', views.dashboard_home, name='admin_dashboard'),
    path('admin-portal/reports/', views.manage_reports, name='admin_reports'),
    path('admin-portal/lost/', views.manage_reports, {'report_type': 'lost'}, name='admin_lost'),
    path('admin-portal/found/', views.manage_reports, {'report_type': 'found'}, name='admin_found'),
    path('admin-portal/reports/<int:pk>/status/', views.change_status, name='report_status'),
    path('admin-portal/reports/<int:pk>/delete/', views.delete_report, name='report_delete'),
]