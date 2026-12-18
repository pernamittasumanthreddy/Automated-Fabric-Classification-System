from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from classification.models import ClassificationResult, FabricImage
from classification.services import run_fabric_classification
from core.utils import is_admin_user, log_activity
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


def _can_access_classification(user, result: ClassificationResult) -> bool:
    return result.user_id == user.id or is_admin_user(user)


@login_required
def classify_upload_view(request):
    """Primary fabric classification page: upload, validate, preprocess, infer, and inspect result."""
    active_model = ModelVersion.objects.filter(is_active=True).order_by("-created_at").first()
    supported_categories = FabricCategory.objects.filter(is_supported_by_model=True).order_by("display_order", "name")

    if request.method == "POST":
        uploaded_file = request.FILES.get("fabric_image")
        if not uploaded_file:
            messages.error(request, "Please select a fabric image file (JPG, JPEG, PNG, or WEBP).")
            return redirect("classification:classify")
        try:
            result = run_fabric_classification(
                uploaded_file,
                user=request.user,
                filename=uploaded_file.name,
                request=request,
            )
            return redirect("classification:detail", pk=result.pk)
        except ValueError as exc:
            messages.error(request, str(exc))
        except RuntimeError as exc:
            messages.error(request, str(exc))
        except Exception as exc:
            messages.error(request, f"Classification failed unexpectedly: {exc}")

    recent_samples = (
        ClassificationResult.objects.filter(user=request.user)
        .select_related("fabric_image", "predicted_category", "model_version")[:4]
    )

    return render(
        request,
        "classification/classify.html",
        {
            "active_model": active_model,
            "supported_categories": supported_categories,
            "recent_samples": recent_samples,
            "nav_section": "classify",
        },
    )


@login_required
def classification_detail_view(request, pk: int):
    result = get_object_or_404(
        ClassificationResult.objects.select_related(
            "fabric_image", "user", "model_version", "predicted_category"
        ).prefetch_related("top_predictions__category"),
        pk=pk,
    )
    if not _can_access_classification(request.user, result):
        return HttpResponseForbidden("You do not have permission to view this classification record.")

    return render(
        request,
        "classification/detail.html",
        {
            "result": result,
            "fabric_image": result.fabric_image,
            "top_predictions": result.top_predictions.all(),
            "nav_section": "classify",
        },
    )


@login_required
def history_list_view(request):
    """Searchable, filterable, paginated classification history."""
    qs = ClassificationResult.objects.select_related(
        "fabric_image", "user", "model_version", "predicted_category"
    ).prefetch_related("top_predictions")

    if not is_admin_user(request.user):
        qs = qs.filter(user=request.user)

    query = request.GET.get("q", "").strip()
    category_filter = request.GET.get("category", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()

    if query:
        qs = qs.filter(
            Q(fabric_image__original_filename__icontains=query)
            | Q(predicted_label__icontains=query)
        )
    if category_filter:
        qs = qs.filter(predicted_label__iexact=category_filter)
    if date_from:
        parsed_from = parse_date(date_from)
        if parsed_from:
            qs = qs.filter(created_at__date__gte=parsed_from)
    if date_to:
        parsed_to = parse_date(date_to)
        if parsed_to:
            qs = qs.filter(created_at__date__lte=parsed_to)

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = FabricCategory.objects.filter(is_supported_by_model=True).order_by("name")
    if not categories.exists():
        categories = FabricCategory.objects.all().order_by("name")

    return render(
        request,
        "classification/history.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "query": query,
            "category_filter": category_filter,
            "date_from": date_from,
            "date_to": date_to,
            "total_records": qs.count(),
            "nav_section": "history",
        },
    )


@login_required
def delete_classification_view(request, pk: int):
    result = get_object_or_404(ClassificationResult.objects.select_related("fabric_image"), pk=pk)
    if not _can_access_classification(request.user, result):
        return HttpResponseForbidden("You do not have permission to delete this record.")

    if request.method == "POST":
        fname = result.fabric_image.original_filename
        fabric_img = result.fabric_image
        if fabric_img.image:
            fabric_img.image.delete(save=False)
        if fabric_img.preprocessed_image:
            fabric_img.preprocessed_image.delete(save=False)
        fabric_img.delete()
        log_activity(
            "classification_deleted",
            f"Deleted classification record for '{fname}'.",
            user=request.user,
            category="classification",
            request=request,
        )
        messages.success(request, f"Removed classification record for '{fname}'.")
    return redirect("classification:history")


class PredictFabricAPIView(APIView):
    """REST endpoint for authenticated fabric classification."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded_file = request.FILES.get("fabric_image") or request.FILES.get("image")
        if not uploaded_file:
            return Response(
                {"error": "Missing image file field ('fabric_image')."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = run_fabric_classification(
                uploaded_file,
                user=request.user,
                filename=uploaded_file.name,
                request=request,
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except RuntimeError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response(
            {
                "id": result.pk,
                "predicted_label": result.predicted_label,
                "confidence_score": result.confidence_score,
                "confidence_percent": result.confidence_percent,
                "is_uncertain_or_invalid": result.is_uncertain_or_invalid,
                "warning_message": result.warning_message,
                "processing_time_ms": result.processing_time_ms,
                "model_version": result.model_version.version_tag,
                "top_predictions": [
                    {
                        "rank": p.rank,
                        "label": p.label,
                        "confidence": p.confidence,
                        "confidence_percent": p.confidence_percent,
                    }
                    for p in result.top_predictions.all()
                ],
                "quality_score": result.fabric_image.quality_score,
                "quality_notes": result.fabric_image.quality_notes,
                "created_at": result.created_at.isoformat(),
            },
            status=status.HTTP_201_CREATED,
        )


class ClassificationHistoryAPIView(APIView):
    """REST endpoint returning authenticated user's classification history (or all for admins)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ClassificationResult.objects.select_related(
            "fabric_image", "model_version"
        ).prefetch_related("top_predictions")
        if not is_admin_user(request.user):
            qs = qs.filter(user=request.user)

        q = request.GET.get("q", "").strip()
        category = request.GET.get("category", "").strip()
        if q:
            qs = qs.filter(Q(fabric_image__original_filename__icontains=q) | Q(predicted_label__icontains=q))
        if category:
            qs = qs.filter(predicted_label__iexact=category)

        results = [
            {
                "id": item.pk,
                "filename": item.fabric_image.original_filename,
                "predicted_label": item.predicted_label,
                "confidence_score": item.confidence_score,
                "confidence_percent": item.confidence_percent,
                "is_uncertain_or_invalid": item.is_uncertain_or_invalid,
                "model_version": item.model_version.version_tag,
                "created_at": item.created_at.isoformat(),
            }
            for item in qs[:50]
        ]
        return Response({"count": len(results), "results": results})
