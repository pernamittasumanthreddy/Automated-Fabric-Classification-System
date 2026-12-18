from django.contrib import admin
from datasets.models import FabricDataset


@admin.register(FabricDataset)
class FabricDatasetAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "total_images", "train_count", "validation_count", "test_count", "is_active")
    list_filter = ("status", "is_active")
    search_fields = ("name", "root_path")
