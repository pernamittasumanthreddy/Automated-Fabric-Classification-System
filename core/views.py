from pathlib import Path
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseForbidden
from django.shortcuts import render

from classification.models import ClassificationResult, FabricImage
from core.utils import is_admin_user
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


def landing_view(request):
    """Public editorial landing page with live platform stats from the database."""
    supported_categories = FabricCategory.objects.filter(is_supported_by_model=True).order_by("display_order", "name")
    all_categories = FabricCategory.objects.all().order_by("display_order", "name")
    active_model = ModelVersion.objects.filter(is_active=True).order_by("-created_at").first()
    total_classifications = ClassificationResult.objects.count()

    return render(
        request,
        "core/landing.html",
        {
            "supported_categories": supported_categories,
            "all_categories": all_categories,
            "active_model": active_model,
            "total_classifications": total_classifications,
            "supported_count": supported_categories.count(),
            "catalog_count": all_categories.count(),
        },
    )


@login_required
def protected_media_view(request, file_path: str):
    """
    Serve private uploaded media files only to authenticated owners or administrators.
    Prevents public/unauthenticated exposure of user-uploaded fabric images and reports.
    """
    clean_rel = Path(file_path).as_posix().lstrip("/")
    full_path = (Path(settings.MEDIA_ROOT) / clean_rel).resolve()
    media_root = Path(settings.MEDIA_ROOT).resolve()

    # Path traversal guard
    if not str(full_path).startswith(str(media_root)) or not full_path.exists() or not full_path.is_file():
        raise Http404("Requested file not found.")

    # Public reference library swatches are viewable by authenticated users
    if clean_rel.startswith("fabric_library/"):
        return FileResponse(open(full_path, "rb"))

    if is_admin_user(request.user):
        return FileResponse(open(full_path, "rb"))

    # Verify ownership across private media buckets
    owns_file = False
    if clean_rel.startswith("uploads/fabrics/") or clean_rel.startswith("uploads/preprocessed/"):
        owns_file = FabricImage.objects.filter(
            uploaded_by=request.user
        ).filter(image=clean_rel).exists() or FabricImage.objects.filter(
            uploaded_by=request.user, preprocessed_image=clean_rel
        ).exists()
    elif clean_rel.startswith("uploads/texture"):
        from texture_analysis.models import TextureAnalysis

        owns_file = (
            TextureAnalysis.objects.filter(user=request.user, uploaded_image=clean_rel).exists()
            or TextureAnalysis.objects.filter(user=request.user, edge_preview=clean_rel).exists()
            or TextureAnalysis.objects.filter(user=request.user, lbp_preview=clean_rel).exists()
        )
    elif clean_rel.startswith("reports/"):
        from reports.models import ClassificationReport

        owns_file = ClassificationReport.objects.filter(user=request.user, file=clean_rel).exists()
    elif clean_rel.startswith("avatars/"):
        owns_file = request.user.profile.avatar and request.user.profile.avatar.name == clean_rel

    if not owns_file:
        return HttpResponseForbidden("You do not have permission to access this private file.")

    return FileResponse(open(full_path, "rb"))
