from django.conf import settings
from django.db import models


class ActivityLog(models.Model):
    """Audit trail of key user and system events across TexVision."""

    CATEGORY_CHOICES = [
        ("auth", "Authentication"),
        ("classification", "Fabric Classification"),
        ("texture", "Texture Analysis"),
        ("comparison", "Fabric Comparison"),
        ("dataset", "Dataset Management"),
        ("training", "Model Training"),
        ("report", "Report Generation"),
        ("admin", "Administration"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=120, db_index=True)
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="classification", db_index=True)
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "-created_at"]),
            models.Index(fields=["user", "-created_at"]),
        ]

    def __str__(self) -> str:
        username = self.user.username if self.user else "system"
        return f"[{self.category}] {self.action} by {username}"
