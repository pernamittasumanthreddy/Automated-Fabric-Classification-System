from django.db import models
from django.utils.text import slugify


class FabricCategory(models.Model):
    """Reference textile material category in the Fabric Knowledge Library."""

    name = models.CharField(max_length=80, unique=True, db_index=True)
    slug = models.SlugField(max_length=90, unique=True, db_index=True)
    weave_type = models.CharField(max_length=80, blank=True, help_text="e.g., Plain Weave, 3x1 Twill, Cut Pile, Knit")
    fiber_origin = models.CharField(max_length=80, blank=True, help_text="e.g., Natural Cellulosic, Protein, Synthetic Polymer")
    description = models.TextField()
    characteristics = models.TextField(help_text="Semicolon- or newline-separated visual and tactile traits")
    typical_applications = models.TextField()
    advantages = models.TextField()
    limitations = models.TextField()
    care_instructions = models.TextField()
    common_garment_uses = models.TextField()
    reference_image_static = models.CharField(
        max_length=255,
        blank=True,
        help_text="Relative path under static/, e.g. images/fabrics/cotton.jpg",
    )
    reference_image_upload = models.ImageField(upload_to="fabric_library/", null=True, blank=True)
    is_supported_by_model = models.BooleanField(
        default=False,
        db_index=True,
        help_text="True only when an active trained CNN model includes this category.",
    )
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name = "Fabric Category"
        verbose_name_plural = "Fabric Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def characteristic_list(self) -> list[str]:
        return [item.strip() for item in self.characteristics.replace(";", "\n").splitlines() if item.strip()]

    @property
    def garment_use_list(self) -> list[str]:
        return [item.strip() for item in self.common_garment_uses.replace(";", "\n").splitlines() if item.strip()]

    def __str__(self) -> str:
        return self.name
