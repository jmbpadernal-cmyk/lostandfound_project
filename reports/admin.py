from django.contrib import admin
from .models import ItemReport


@admin.register(ItemReport)
class ItemReportAdmin(admin.ModelAdmin):
    list_display = ('item_name', 'report_type', 'category', 'status', 'user', 'date_submitted')
    list_filter = ('report_type', 'status', 'category')
    search_fields = ('item_name', 'location', 'user__full_name', 'user__email')
    list_editable = ('status',)