from django.contrib import admin
from core.models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "category", "action", "user", "ip_address")
    list_filter = ("category", "created_at")
    search_fields = ("action", "description", "user__username")
    readonly_fields = ("created_at",)
