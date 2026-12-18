from django.contrib import admin
from model_management.models import ModelTrainingRun, ModelVersion


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ("version_tag", "architecture", "is_active", "test_accuracy", "test_f1", "created_at")
    list_filter = ("architecture", "is_active")
    search_fields = ("name", "version_tag")


@admin.register(ModelTrainingRun)
class ModelTrainingRunAdmin(admin.ModelAdmin):
    list_display = ("id", "architecture", "dataset", "status", "epochs_completed", "started_at")
    list_filter = ("status", "architecture")
