from django.contrib import admin
from classification.models import ClassificationResult, FabricImage, PredictionDetail


@admin.register(FabricImage)
class FabricImageAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "uploaded_by", "image_format", "quality_score", "uploaded_at")
    list_filter = ("image_format", "is_valid_fabric")
    search_fields = ("original_filename", "uploaded_by__username")


@admin.register(ClassificationResult)
class ClassificationResultAdmin(admin.ModelAdmin):
    list_display = ("predicted_label", "confidence_score", "user", "model_version", "is_uncertain_or_invalid", "created_at")
    list_filter = ("predicted_label", "is_uncertain_or_invalid", "model_version")
    search_fields = ("predicted_label", "fabric_image__original_filename", "user__username")


@admin.register(PredictionDetail)
class PredictionDetailAdmin(admin.ModelAdmin):
    list_display = ("classification", "rank", "label", "confidence")
