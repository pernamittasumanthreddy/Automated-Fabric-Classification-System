from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from classification.models import FabricImage
from core.utils import is_admin_user, log_activity
from ml_pipeline.preprocessing import encode_rgb_to_png_bytes, validate_uploaded_image
from ml_pipeline.texture import analyze_fabric_texture
from texture_analysis.models import TextureAnalysis


def run_texture_analysis_for_image(user, *, fabric_image: FabricImage = None, file_obj=None, request=None) -> TextureAnalysis:
    """Execute GLCM, LBP, edge orientation, FFT periodicity, and color palette analysis."""
    if fabric_image is not None:
        with fabric_image.image.open("rb") as fh:
            validated = validate_uploaded_image(fh, filename=fabric_image.original_filename, max_bytes=settings.MAX_UPLOAD_SIZE_BYTES)
        source_name = fabric_image.original_filename
        raw_bytes = None
    elif file_obj is not None:
        validated = validate_uploaded_image(file_obj, filename=file_obj.name, max_bytes=settings.MAX_UPLOAD_SIZE_BYTES)
        source_name = file_obj.name.split("/")[-1].split("\\")[-1]
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        raw_bytes = file_obj.read()
    else:
        raise ValueError("Provide either an existing FabricImage or upload an image file.")

    tex = analyze_fabric_texture(validated.rgb_array)
    edge_bytes = encode_rgb_to_png_bytes(tex.edge_preview_rgb)
    lbp_bytes = encode_rgb_to_png_bytes(tex.lbp_preview_rgb)

    analysis = TextureAnalysis(
        user=user,
        fabric_image=fabric_image,
        source_filename=source_name[:255],
        glcm_contrast=tex.glcm_contrast,
        glcm_dissimilarity=tex.glcm_dissimilarity,
        glcm_homogeneity=tex.glcm_homogeneity,
        glcm_energy=tex.glcm_energy,
        glcm_correlation=tex.glcm_correlation,
        lbp_uniformity=tex.lbp_uniformity,
        lbp_entropy=tex.lbp_entropy,
        edge_density=tex.edge_density,
        dominant_orientation_deg=tex.dominant_orientation_deg,
        surface_regularity_score=tex.surface_regularity_score,
        appearance_hint=tex.appearance_hint,
        color_distribution=tex.color_distribution,
        observations=tex.observations,
    )
    if raw_bytes is not None:
        analysis.uploaded_image.save(source_name[:120], ContentFile(raw_bytes), save=False)
    analysis.edge_preview.save(f"edge_{source_name[:90]}.png", ContentFile(edge_bytes), save=False)
    analysis.lbp_preview.save(f"lbp_{source_name[:90]}.png", ContentFile(lbp_bytes), save=False)
    analysis.save()

    log_activity(
        "texture_analyzed",
        f"Ran computer-vision texture laboratory analysis on '{source_name}'.",
        user=user,
        category="texture",
        metadata={"texture_id": analysis.pk, "appearance_hint": tex.appearance_hint},
        request=request,
    )
    return analysis


@login_required
def texture_lab_view(request):
    """Texture Laboratory: upload new image or analyze an existing uploaded fabric swatch."""
    user_images = FabricImage.objects.filter(uploaded_by=request.user).order_by("-uploaded_at")[:16]
    if is_admin_user(request.user):
        recent_analyses = TextureAnalysis.objects.select_related("fabric_image", "user").all()[:10]
    else:
        recent_analyses = TextureAnalysis.objects.select_related("fabric_image").filter(user=request.user)[:10]

    selected_analysis = None
    analysis_id = request.GET.get("analysis_id")
    if analysis_id:
        candidate = TextureAnalysis.objects.select_related("fabric_image").filter(pk=analysis_id).first()
        if candidate and (candidate.user_id == request.user.id or is_admin_user(request.user)):
            selected_analysis = candidate

    if request.method == "POST":
        existing_id = request.POST.get("fabric_image_id")
        uploaded_file = request.FILES.get("texture_image")
        try:
            if uploaded_file:
                selected_analysis = run_texture_analysis_for_image(request.user, file_obj=uploaded_file, request=request)
            elif existing_id:
                fabric_img = get_object_or_404(FabricImage, pk=existing_id)
                if fabric_img.uploaded_by_id != request.user.id and not is_admin_user(request.user):
                    return HttpResponseForbidden("Cannot analyze another user's private image.")
                selected_analysis = run_texture_analysis_for_image(request.user, fabric_image=fabric_img, request=request)
            else:
                messages.error(request, "Upload a fabric image or choose a previously uploaded swatch.")
                return redirect("texture_analysis:lab")
            return redirect(f"{request.path}?analysis_id={selected_analysis.pk}")
        except ValueError as exc:
            messages.error(request, str(exc))

    if selected_analysis is None and recent_analyses:
        selected_analysis = recent_analyses[0]

    return render(
        request,
        "texture_analysis/lab.html",
        {
            "selected_analysis": selected_analysis,
            "recent_analyses": recent_analyses,
            "user_images": user_images,
            "nav_section": "texture",
        },
    )


@login_required
def texture_detail_api(request, pk: int):
    """JSON endpoint returning GLCM, LBP, edge, FFT, and color metrics for a TextureAnalysis record."""
    analysis = get_object_or_404(TextureAnalysis, pk=pk)
    if analysis.user_id != request.user.id and not is_admin_user(request.user):
        return HttpResponseForbidden("You do not have permission to access this texture record.")

    return JsonResponse(
        {
            "id": analysis.pk,
            "source_filename": analysis.source_filename,
            "appearance_hint": analysis.appearance_hint,
            "glcm": {
                "contrast": analysis.glcm_contrast,
                "dissimilarity": analysis.glcm_dissimilarity,
                "homogeneity": analysis.glcm_homogeneity,
                "energy": analysis.glcm_energy,
                "correlation": analysis.glcm_correlation,
            },
            "lbp": {
                "uniformity": analysis.lbp_uniformity,
                "entropy": analysis.lbp_entropy,
            },
            "edge_density": analysis.edge_density,
            "dominant_orientation_deg": analysis.dominant_orientation_deg,
            "surface_regularity_score": analysis.surface_regularity_score,
            "color_distribution": analysis.color_distribution,
            "observations": analysis.observations,
            "created_at": analysis.created_at.isoformat(),
        }
    )
