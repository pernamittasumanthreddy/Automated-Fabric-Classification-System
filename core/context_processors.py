from core.models import ActivityLog
from core.utils import is_admin_user
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


def texvision_context(request):
    """Global template context for navigation state, active model badge, and recent alerts."""
    active_model = None
    supported_count = 0
    recent_notifications = []
    user_is_admin = False

    try:
        active_model = ModelVersion.objects.filter(is_active=True).order_by("-created_at").first()
        supported_count = FabricCategory.objects.filter(is_supported_by_model=True).count()
        if request.user.is_authenticated:
            user_is_admin = is_admin_user(request.user)
            qs = ActivityLog.objects.all() if user_is_admin else ActivityLog.objects.filter(user=request.user)
            recent_notifications = list(qs.select_related("user")[:5])
    except Exception:
        # Safe during initial migrations before tables exist
        pass

    return {
        "active_model": active_model,
        "supported_fabric_count": supported_count,
        "recent_notifications": recent_notifications,
        "user_is_admin": user_is_admin,
        "current_url_name": request.resolver_match.view_name if getattr(request, "resolver_match", None) else "",
    }
