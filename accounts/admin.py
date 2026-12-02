from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('full_name', 'email', 'role', 'student_id', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('full_name', 'email', 'student_id')
    fieldsets = UserAdmin.fieldsets + (
        ('Lost & Found info', {'fields': ('full_name', 'student_id', 'department', 'contact_number', 'role')}),
    )