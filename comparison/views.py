from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from classification.models import FabricImage
from classification.services import run_fabric_classification
from comparison.models import ImageComparison
from core.utils import is_admin_user, log_activity
from ml_pipeline.comparison import compare_fabric_representations
from ml_pipeline.preprocessing import validate_uploaded_image
from ml_pipeline.texture import analyze_fabric_texture


def _load_image_rgb(fabric_img: FabricImage):
    with fabric_img.image.open("rb") as fh:
        validated = validate_uploaded_image(
            fh,
            filename=fabric_img.original_filename,
            max_bytes=settings.MAX_UPLOAD_SIZE_BYTES,
        )
    return validated.rgb_array


@login_required
def compare_fabrics_view(request):
    """Side-by-side fabric comparison using CNN embeddings, texture features, and color histograms."""
    if is_admin_user(request.user):
        available_images = FabricImage.objects.select_related("classification").order_by("-uploaded_at")[:30]
        recent_comparisons = ImageComparison.objects.select_related(
            "image_a__classification", "image_b__classification"
        ).all()[:8]
    else:
        available_images = FabricImage.objects.filter(uploaded_by=request.user).select_related("classification").order_by("-uploaded_at")[:30]
        recent_comparisons = ImageComparison.objects.filter(user=request.user).select_related(
            "image_a__classification", "image_b__classification"
        )[:8]

    selected_comparison = None
    comp_id = request.GET.get("comparison_id")
    if comp_id:
        cand = ImageComparison.objects.select_related(
            "image_a__classification", "image_b__classification"
        ).filter(pk=comp_id).first()
        if cand and (cand.user_id == request.user.id or is_admin_user(request.user)):
            selected_comparison = cand

    if request.method == "POST":
        try:
            file_a = request.FILES.get("image_a_file")
            file_b = request.FILES.get("image_b_file")
            id_a = request.POST.get("image_a_id")
            id_b = request.POST.get("image_b_id")

            if file_a:
                res_a = run_fabric_classification(file_a, user=request.user, filename=file_a.name, request=request)
                img_a = res_a.fabric_image
            elif id_a:
                img_a = get_object_or_404(FabricImage, pk=id_a)
                if img_a.uploaded_by_id != request.user.id and not is_admin_user(request.user):
                    return HttpResponseForbidden("Cannot compare another user's private image.")
            else:
                raise ValueError("Select or upload Swatch A.")

            if file_b:
                res_b = run_fabric_classification(file_b, user=request.user, filename=file_b.name, request=request)
                img_b = res_b.fabric_image
            elif id_b:
                img_b = get_object_or_404(FabricImage, pk=id_b)
                if img_b.uploaded_by_id != request.user.id and not is_admin_user(request.user):
                    return HttpResponseForbidden("Cannot compare another user's private image.")
            else:
                raise ValueError("Select or upload Swatch B.")

            rgb_a = _load_image_rgb(img_a)
            rgb_b = _load_image_rgb(img_b)
            tex_a = analyze_fabric_texture(rgb_a)
            tex_b = analyze_fabric_texture(rgb_b)

            cls_a = getattr(img_a, "classification", None)
            cls_b = getattr(img_b, "classification", None)
            emb_a = cls_a.embedding_vector if cls_a else []
            emb_b = cls_b.embedding_vector if cls_b else []

            metrics = compare_fabric_representations(
                emb_a=emb_a,
                emb_b=emb_b,
                texture_vec_a=tex_a.feature_vector,
                texture_vec_b=tex_b.feature_vector,
                color_dist_a=tex_a.color_distribution,
                color_dist_b=tex_b.color_distribution,
                label_a=cls_a.predicted_label if cls_a else "",
                label_b=cls_b.predicted_label if cls_b else "",
            )

            comp = ImageComparison.objects.create(
                user=request.user,
                image_a=img_a,
                image_b=img_b,
                embedding_similarity=metrics.embedding_similarity,
                texture_similarity=metrics.texture_similarity,
                color_similarity=metrics.color_similarity,
                overall_similarity_score=metrics.overall_similarity_score,
                comparison_notes=metrics.comparison_notes,
            )
            log_activity(
                "fabrics_compared",
                f"Compared '{img_a.original_filename}' vs '{img_b.original_filename}' (similarity={comp.overall_similarity_percent}%).",
                user=request.user,
                category="comparison",
                request=request,
            )
            return redirect(f"{request.path}?comparison_id={comp.pk}")
        except (ValueError, RuntimeError) as exc:
            messages.error(request, str(exc))

    if selected_comparison is None and recent_comparisons:
        selected_comparison = recent_comparisons[0]

    tex_details_a = None
    tex_details_b = None
    if selected_comparison:
        try:
            tex_details_a = analyze_fabric_texture(_load_image_rgb(selected_comparison.image_a))
            tex_details_b = analyze_fabric_texture(_load_image_rgb(selected_comparison.image_b))
        except Exception:
            pass

    return render(
        request,
        "comparison/compare.html",
        {
            "available_images": available_images,
            "recent_comparisons": recent_comparisons,
            "selected_comparison": selected_comparison,
            "tex_a": tex_details_a,
            "tex_b": tex_details_b,
            "nav_section": "compare",
        },
    )
