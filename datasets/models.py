from django.conf import settings
from django.db import models
from django.utils.text import slugify


class FabricDataset(models.Model):
    """Represents a structured train/validation/test fabric image dataset on disk."""

    STATUS_READY = "ready"
    STATUS_INSUFFICIENT = "insufficient"
    STATUS_INVALID = "invalid"
    STATUS_ARCHIVED = "archived"
    STATUS_CHOICES = [
        (STATUS_READY, "Ready for Training"),
        (STATUS_INSUFFICIENT, "Insufficient Data"),
        (STATUS_INVALID, "Invalid Structure"),
        (STATUS_ARCHIVED, "Archived"),
    ]

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    root_path = models.CharField(max_length=500)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_INVALID, db_index=True)
    total_images = models.PositiveIntegerField(default=0)
    train_count = models.PositiveIntegerField(default=0)
    validation_count = models.PositiveIntegerField(default=0)
    test_count = models.PositiveIntegerField(default=0)
    class_names = models.JSONField(default=list, blank=True)
    class_distribution = models.JSONField(default=dict, blank=True)
    class_imbalance_warnings = models.JSONField(default=list, blank=True)
    validation_errors = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_datasets",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def is_trainable(self) -> bool:
        return self.status == self.STATUS_READY and len(self.class_names) >= 2 and self.total_images > 0

    def __str__(self) -> str:
        return f"{self.name} ({self.get_status_display()})"
