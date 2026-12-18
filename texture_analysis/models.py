from django.conf import settings
from django.db import models
from classification.models import FabricImage


class TextureAnalysis(models.Model):
    """Computer-vision surface texture and visual pattern observations (GLCM, LBP, edges, color)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="texture_analyses",
        db_index=True,
    )
    fabric_image = models.ForeignKey(
        FabricImage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="texture_analyses",
    )
    uploaded_image = models.ImageField(upload_to="uploads/texture/%Y/%m/", null=True, blank=True)
    edge_preview = models.ImageField(upload_to="uploads/texture_previews/%Y/%m/", null=True, blank=True)
    lbp_preview = models.ImageField(upload_to="uploads/texture_previews/%Y/%m/", null=True, blank=True)
    source_filename = models.CharField(max_length=255, blank=True)

    # GLCM metrics
    glcm_contrast = models.FloatField(default=0.0)
    glcm_dissimilarity = models.FloatField(default=0.0)
    glcm_homogeneity = models.FloatField(default=0.0)
    glcm_energy = models.FloatField(default=0.0)
    glcm_correlation = models.FloatField(default=0.0)

    # LBP & Edge metrics
    lbp_uniformity = models.FloatField(default=0.0)
    lbp_entropy = models.FloatField(default=0.0)
    edge_density = models.FloatField(default=0.0)
    dominant_orientation_deg = models.FloatField(default=0.0)
    surface_regularity_score = models.FloatField(default=0.0)

    appearance_hint = models.CharField(max_length=160, blank=True)
    color_distribution = models.JSONField(default=dict, blank=True)
    observations = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Texture Analyses"

    def __str__(self) -> str:
        return f"Texture #{self.pk} ({self.source_filename or 'Image'})"
