from django.contrib import admin
from texture_analysis.models import TextureAnalysis


@admin.register(TextureAnalysis)
class TextureAnalysisAdmin(admin.ModelAdmin):
    list_display = ("id", "source_filename", "user", "glcm_contrast", "surface_regularity_score", "created_at")
    search_fields = ("source_filename", "appearance_hint", "user__username")
