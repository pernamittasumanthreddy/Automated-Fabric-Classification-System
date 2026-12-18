from django.conf import settings
from django.db import models
from classification.models import ClassificationResult


class ClassificationReport(models.Model):
    """Generated PDF, Excel, or CSV fabric inspection report stored in protected media."""

    TYPE_SINGLE = "single"
    TYPE_AGGREGATE = "aggregate"
    TYPE_CHOICES = [
        (TYPE_SINGLE, "Single Classification Report"),
        (TYPE_AGGREGATE, "Aggregate Statistics Report"),
    ]

    FORMAT_PDF = "pdf"
    FORMAT_XLSX = "xlsx"
    FORMAT_CSV = "csv"
    FORMAT_CHOICES = [
        (FORMAT_PDF, "PDF Document"),
        (FORMAT_XLSX, "Excel Workbook (.xlsx)"),
        (FORMAT_CSV, "CSV Spreadsheet"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="generated_reports",
        db_index=True,
    )
    report_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_SINGLE)
    report_format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default=FORMAT_PDF)
    classification = models.ForeignKey(
        ClassificationResult,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports",
    )
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="reports/%Y/%m/")
    record_count = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} [{self.report_format.upper()}]"
