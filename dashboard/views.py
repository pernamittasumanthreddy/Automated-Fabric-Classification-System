from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count
from django.db.models.functions import TruncDate, TruncMonth
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date

from classification.models import ClassificationResult
from core.utils import is_admin_user
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


@login_required
def overview_view(request):
    """Main Textile Analytics Dashboard driven exclusively by real database records."""
    qs = ClassificationResult.objects.select_related(
        "fabric_image", "predicted_category", "model_version", "user"
    )
    if not is_admin_user(request.user):
        qs = qs.filter(user=request.user)

    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    category_filter = request.GET.get("category", "").strip()

    if date_from:
        parsed_from = parse_date(date_from)
        if parsed_from:
            qs = qs.filter(created_at__date__gte=parsed_from)
    if date_to:
        parsed_to = parse_date(date_to)
        if parsed_to:
            qs = qs.filter(created_at__date__lte=parsed_to)
    if category_filter:
        qs = qs.filter(predicted_label__iexact=category_filter)

    total_classified = qs.count()
    supported_categories_qs = FabricCategory.objects.filter(is_supported_by_model=True)
    supported_count = supported_categories_qs.count()

    avg_conf_raw = qs.aggregate(avg_c=Avg("confidence_score"))["avg_c"]
    avg_confidence = round(avg_conf_raw * 100.0, 1) if avg_conf_raw is not None else 0.0

    # Category distribution
    dist_rows = list(
        qs.values("predicted_label")
        .annotate(total=Count("id"), avg_conf=Avg("confidence_score"))
        .order_by("-total", "predicted_label")
    )
    most_frequent_fabric = dist_rows[0]["predicted_label"] if dist_rows else "No classifications yet"

    # Daily classification activity (last 14 days within filtered scope)
    daily_rows = list(
        qs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("id"))
        .order_by("day")
    )[-14:]

    # Monthly classification trends
    monthly_rows = list(
        qs.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )[-12:]

    # Confidence distribution buckets (0-40%, 40-60%, 60-80%, 80-100%)
    conf_buckets = [0, 0, 0, 0]
    for score in qs.values_list("confidence_score", flat=True):
        pct = score * 100.0
        if pct < 40:
            conf_buckets[0] += 1
        elif pct < 60:
            conf_buckets[1] += 1
        elif pct < 80:
            conf_buckets[2] += 1
        else:
            conf_buckets[3] += 1

    recent_history = qs[:8]
    active_model = ModelVersion.objects.filter(is_active=True).order_by("-created_at").first()
    filter_categories = FabricCategory.objects.all().order_by("name")

    chart_payload = {
        "category_labels": [r["predicted_label"] for r in dist_rows],
        "category_counts": [r["total"] for r in dist_rows],
        "category_avg_conf": [round((r["avg_conf"] or 0) * 100.0, 1) for r in dist_rows],
        "daily_labels": [r["day"].strftime("%b %d") for r in daily_rows if r["day"]],
        "daily_counts": [r["total"] for r in daily_rows if r["day"]],
        "monthly_labels": [r["month"].strftime("%b %Y") for r in monthly_rows if r["month"]],
        "monthly_counts": [r["total"] for r in monthly_rows if r["month"]],
        "confidence_buckets": conf_buckets,
    }

    return render(
        request,
        "dashboard/overview.html",
        {
            "total_classified": total_classified,
            "supported_count": supported_count,
            "most_frequent_fabric": most_frequent_fabric,
            "avg_confidence": avg_confidence,
            "recent_history": recent_history,
            "active_model": active_model,
            "filter_categories": filter_categories,
            "date_from": date_from,
            "date_to": date_to,
            "category_filter": category_filter,
            "chart_payload": chart_payload,
            "is_admin_scope": is_admin_user(request.user),
            "nav_section": "overview",
        },
    )


@login_required
def overview_summary_api(request):
    """JSON endpoint returning live database classification summary metrics."""
    qs = ClassificationResult.objects.all()
    if not is_admin_user(request.user):
        qs = qs.filter(user=request.user)

    avg_conf = qs.aggregate(avg_c=Avg("confidence_score"))["avg_c"]
    dist = list(qs.values("predicted_label").annotate(count=Count("id")).order_by("-count"))
    return JsonResponse(
        {
            "total_classified": qs.count(),
            "supported_categories": FabricCategory.objects.filter(is_supported_by_model=True).count(),
            "average_confidence_percent": round(avg_conf * 100.0, 2) if avg_conf is not None else 0.0,
            "distribution": dist,
        }
    )
