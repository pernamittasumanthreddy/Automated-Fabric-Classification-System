from django.contrib import admin
from django.contrib import messages
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


@admin.register(FabricCategory)
class FabricCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "weave_type", "is_supported_by_model", "display_order")
    list_filter = ("is_supported_by_model",)
    search_fields = ("name", "weave_type", "description")
    prepopulated_fields = {"slug": ("name",)}

    def delete_model(self, request, obj):
        if ModelVersion.objects.filter(is_active=True, class_names__icontains=obj.slug).exists():
            messages.error(request, f"Cannot delete '{obj.name}' while an active model depends on its class mapping.")
            return
        super().delete_model(request, obj)
