from django.contrib import admin
from comparison.models import ImageComparison


@admin.register(ImageComparison)
class ImageComparisonAdmin(admin.ModelAdmin):
    list_display = ("id", "image_a", "image_b", "overall_similarity_score", "user", "created_at")
