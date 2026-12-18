from django.conf import settings
from django.db import models
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


class FabricImage(models.Model):
    """Stores an uploaded fabric swatch image and its preprocessing preview metadata."""

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="uploaded_fabric_images",
        db_index=True,
    )
    image = models.ImageField(upload_to="uploads/fabrics/%Y/%m/")
    preprocessed_image = models.ImageField(upload_to="uploads/preprocessed/%Y/%m/", null=True, blank=True)
    original_filename = models.CharField(max_length=255, db_index=True)
    file_size_bytes = models.PositiveBigIntegerField(default=0)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    image_format = models.CharField(max_length=16, blank=True)
    quality_score = models.FloatField(default=0.0)
    quality_notes = models.JSONField(default=list, blank=True)
    is_valid_fabric = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["uploaded_by", "-uploaded_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.uploaded_by.username})"


class ClassificationResult(models.Model):
    """Stores CNN inference output, top prediction summary, and feature embedding."""

    fabric_image = models.OneToOneField(
        FabricImage,
        on_delete=models.CASCADE,
        related_name="classification",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="classifications",
        db_index=True,
    )
    model_version = models.ForeignKey(
        ModelVersion,
        on_delete=models.PROTECT,
        related_name="classifications",
    )
    predicted_category = models.ForeignKey(
        FabricCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="classification_results",
    )
    predicted_label = models.CharField(max_length=80, db_index=True)
    confidence_score = models.FloatField(db_index=True)
    is_uncertain_or_invalid = models.BooleanField(default=False)
    warning_message = models.TextField(blank=True)
    processing_time_ms = models.FloatField(default=0.0)
    embedding_vector = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["predicted_label", "-created_at"]),
        ]

    @property
    def confidence_percent(self) -> float:
        return round(self.confidence_score * 100.0, 2)

    def __str__(self) -> str:
        return f"{self.predicted_label} ({self.confidence_percent}%) - {self.fabric_image.original_filename}"


class PredictionDetail(models.Model):
    """Ranked per-class probability score for a ClassificationResult (top-k)."""

    classification = models.ForeignKey(
        ClassificationResult,
        on_delete=models.CASCADE,
        related_name="top_predictions",
    )
    rank = models.PositiveSmallIntegerField()
    category = models.ForeignKey(
        FabricCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    label = models.CharField(max_length=80)
    confidence = models.FloatField()

    class Meta:
        ordering = ["rank"]
        constraints = [
            models.UniqueConstraint(fields=["classification", "rank"], name="unique_classification_rank"),
        ]

    @property
    def confidence_percent(self) -> float:
        return round(self.confidence * 100.0, 2)

    def __str__(self) -> str:
        return f"#{self.rank} {self.label} ({self.confidence_percent}%)"
