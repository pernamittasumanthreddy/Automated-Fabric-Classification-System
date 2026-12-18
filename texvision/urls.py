from django.contrib import admin
from django.urls import include, path
from core.views import protected_media_view

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("overview/", include("dashboard.urls")),
    path("classify/", include("classification.urls")),
    path("texture-lab/", include("texture_analysis.urls")),
    path("compare/", include("comparison.urls")),
    path("library/", include("fabric_library.urls")),
    path("models/", include("model_management.urls")),
    path("datasets/", include("datasets.urls")),
    path("reports/", include("reports.urls")),
    path("administration/", include("administration.urls")),
    # Protected media serving with strict authentication & ownership checks
    path("media-secure/<path:file_path>", protected_media_view, name="protected_media"),
]
