from typing import Any, Optional
from django.http import HttpRequest
from core.models import ActivityLog


def get_client_ip(request: Optional[HttpRequest]) -> Optional[str]:
    """Extract client IP safely from request headers or REMOTE_ADDR."""
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def is_admin_user(user) -> bool:
    """Return True if user is authenticated and has admin/staff privileges."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and profile.role == "admin")


def log_activity(
    action: str,
    description: str,
    *,
    user=None,
    category: str = "classification",
    metadata: Optional[dict[str, Any]] = None,
    request: Optional[HttpRequest] = None,
) -> ActivityLog:
    """Create a persistent ActivityLog entry without disrupting the caller on non-critical errors."""
    return ActivityLog.objects.create(
        user=user if (user and getattr(user, "is_authenticated", False)) else None,
        action=action[:120],
        category=category,
        description=description,
        metadata=metadata or {},
        ip_address=get_client_ip(request),
    )
