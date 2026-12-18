from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Extended profile and role permissions for TexVision users."""

    ROLE_ADMIN = "admin"
    ROLE_ANALYST = "analyst"
    ROLE_CHOICES = [
        (ROLE_ADMIN, "Administrator"),
        (ROLE_ANALYST, "Textile Analyst"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ANALYST, db_index=True)
    organization = models.CharField(max_length=150, blank=True)
    job_title = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.ROLE_ADMIN or self.user.is_superuser or self.user.is_staff

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_ensure_user_profile(sender, instance, created, **kwargs):
    """Ensure every User always has an associated UserProfile."""
    if created:
        role = UserProfile.ROLE_ADMIN if (instance.is_superuser or instance.is_staff) else UserProfile.ROLE_ANALYST
        UserProfile.objects.get_or_create(user=instance, defaults={"role": role})
    else:
        UserProfile.objects.get_or_create(user=instance)
