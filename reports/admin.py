from django.contrib import admin
from reports.models import ClassificationReport


@admin.register(ClassificationReport)
class ClassificationReportAdmin(admin.ModelAdmin):
    list_display = ("title", "report_type", "report_format", "record_count", "user", "created_at")
    list_filter = ("report_type", "report_format")
