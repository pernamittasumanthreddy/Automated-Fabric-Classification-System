from django.conf import settings
from django.db import models
from datasets.models import FabricDataset


class ModelVersion(models.Model):
    """Saved CNN model artifact with immutable class mapping and held-out test metrics."""

    ARCH_MOBILENETV2 = "mobilenetv2"
    ARCH_CUSTOM_CNN = "custom_cnn"
    ARCH_EFFICIENTNETB0 = "efficientnetb0"
    ARCHITECTURE_CHOICES = [
        (ARCH_MOBILENETV2, "MobileNetV2 Transfer Learning"),
        (ARCH_CUSTOM_CNN, "Custom Convolutional Neural Network"),
        (ARCH_EFFICIENTNETB0, "EfficientNetB0 Transfer Learning"),
    ]

    name = models.CharField(max_length=120)
    version_tag = models.CharField(max_length=64, unique=True, db_index=True)
    architecture = models.CharField(max_length=32, choices=ARCHITECTURE_CHOICES, default=ARCH_MOBILENETV2)
    dataset = models.ForeignKey(
        FabricDataset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="model_versions",
    )
    model_file_path = models.CharField(max_length=500)
    class_indices_path = models.CharField(max_length=500)
    class_names = models.JSONField(default=list)
    input_size = models.PositiveIntegerField(default=224)
    is_active = models.BooleanField(default=False, db_index=True)

    # Measured held-out test metrics (never hardcoded; null until evaluated on test split)
    test_accuracy = models.FloatField(null=True, blank=True)
    test_precision = models.FloatField(null=True, blank=True)
    test_recall = models.FloatField(null=True, blank=True)
    test_f1 = models.FloatField(null=True, blank=True)
    confusion_matrix = models.JSONField(default=list, blank=True)
    per_class_metrics = models.JSONField(default=dict, blank=True)
    evaluation_notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_models",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        active_flag = " [ACTIVE]" if self.is_active else ""
        return f"{self.version_tag} ({self.get_architecture_display()}){active_flag}"


class ModelTrainingRun(models.Model):
    """Execution record and epoch-by-epoch telemetry for a CNN training job."""

    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RUNNING, "Running"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
    ]

    model_version = models.ForeignKey(
        ModelVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="training_runs",
    )
    dataset = models.ForeignKey(
        FabricDataset,
        on_delete=models.CASCADE,
        related_name="training_runs",
    )
    architecture = models.CharField(max_length=32, choices=ModelVersion.ARCHITECTURE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    epochs_requested = models.PositiveIntegerField(default=12)
    epochs_completed = models.PositiveIntegerField(default=0)
    batch_size = models.PositiveIntegerField(default=16)
    learning_rate = models.FloatField(default=0.0005)
    training_history = models.JSONField(default=dict, blank=True)
    logs = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    started_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="training_runs",
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"Run #{self.pk} - {self.architecture} ({self.status})"
