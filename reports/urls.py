from django.urls import path
from . import views

urlpatterns = [
    path('report/lost/', views.report_lost, name='report_lost'),
    path('report/found/', views.report_found, name='report_found'),
    path('', views.home, name='home'),
    path('items/<int:pk>/', views.item_detail, name='item_detail'),
    path('my-reports/', views.my_reports, name='my_reports'),
]