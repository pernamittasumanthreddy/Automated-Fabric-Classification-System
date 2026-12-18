from django.conf import settings
from django.db import models
from classification.models import FabricImage


class ImageComparison(models.Model):
    """Side-by-side visual, embedding, texture, and color similarity record between two fabric images."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="fabric_comparisons",
        db_index=True,
    )
    image_a = models.ForeignKey(
        FabricImage,
        on_delete=models.CASCADE,
        related_name="comparisons_as_a",
    )
    image_b = models.ForeignKey(
        FabricImage,
        on_delete=models.CASCADE,
        related_name="comparisons_as_b",
    )
    embedding_similarity = models.FloatField(default=0.0)
    texture_similarity = models.FloatField(default=0.0)
    color_similarity = models.FloatField(default=0.0)
    overall_similarity_score = models.FloatField(default=0.0)
    comparison_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def overall_similarity_percent(self) -> float:
        return round(self.overall_similarity_score * 100.0, 2)

    def __str__(self) -> str:
        return f"Comparison #{self.pk}: {self.image_a.original_filename} vs {self.image_b.original_filename}"
