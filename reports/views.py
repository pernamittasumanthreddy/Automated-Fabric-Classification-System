import csv
import io
from pathlib import Path
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db.models import Avg, Count
from django.http import FileResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
import openpyxl
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from classification.models import ClassificationResult
from core.utils import is_admin_user, log_activity
from reports.models import ClassificationReport
from texture_analysis.models import TextureAnalysis


def _build_single_pdf(result: ClassificationResult) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"TexVision Report - {result.fabric_image.original_filename}")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("TEXVISION — Automated Fabric Inspection Report", styles["Title"]))
    story.append(Paragraph("Every Fabric Has a Signature.", styles["Italic"]))
    story.append(Spacer(1, 0.2 * inch))

    # Include uploaded fabric image if present on disk
    img_path = Path(result.fabric_image.image.path) if result.fabric_image.image else None
    if img_path and img_path.exists():
        story.append(RLImage(str(img_path), width=2.4 * inch, height=2.4 * inch))
        story.append(Spacer(1, 0.15 * inch))

    meta_data = [
        ["Field", "Measured Value"],
        ["Sample Filename", result.fabric_image.original_filename],
        ["Predicted Fabric Category", result.predicted_label],
        ["Prediction Confidence", f"{result.confidence_percent:.2f}%"],
        ["Model Version", f"{result.model_version.version_tag} ({result.model_version.get_architecture_display()})"],
        ["Classification Date (UTC)", result.created_at.strftime("%Y-%m-%d %H:%M:%S")],
        ["Processing Time", f"{result.processing_time_ms:.2f} ms"],
        ["Image Quality Score", f"{result.fabric_image.quality_score:.1f} / 100"],
    ]
    if result.warning_message:
        meta_data.append(["Validation Note", result.warning_message])

    t = Table(meta_data, colWidths=[2.2 * inch, 4.3 * inch])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E3D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D6CFC2")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FAF7F2")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph("Top-Three Predicted Categories", styles["Heading2"]))
    top_rows = [["Rank", "Fabric Category", "Confidence"]]
    for p in result.top_predictions.all():
        top_rows.append([f"#{p.rank}", p.label, f"{p.confidence_percent:.2f}%"])
    t_top = Table(top_rows, colWidths=[1.0 * inch, 3.5 * inch, 2.0 * inch])
    t_top.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E3330")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D6CFC2")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t_top)
    story.append(Spacer(1, 0.2 * inch))

    tex = TextureAnalysis.objects.filter(fabric_image=result.fabric_image).order_by("-created_at").first()
    if tex:
        story.append(Paragraph("Computer-Vision Texture Observations", styles["Heading2"]))
        story.append(
            Paragraph(
                f"GLCM Contrast: {tex.glcm_contrast:.3f} | Homogeneity: {tex.glcm_homogeneity:.3f} | "
                f"Edge Density: {tex.edge_density * 100:.1f}% | Regularity: {tex.surface_regularity_score:.1f}/100",
                styles["Normal"],
            )
        )
        for obs in tex.observations:
            story.append(Paragraph(f"• {obs}", styles["Normal"]))

    doc.build(story)
    return buf.getvalue()


def _build_aggregate_pdf(queryset, user) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title="TexVision Aggregate Classification Report")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("TEXVISION — Aggregate Textile Classification Report", styles["Title"]))
    story.append(Paragraph(f"Generated for {user.username} on {timezone.now().strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]))
    story.append(Spacer(1, 0.2 * inch))

    total = queryset.count()
    avg_c = queryset.aggregate(a=Avg("confidence_score"))["a"] or 0.0
    story.append(Paragraph(f"Total Classified Records: {total} | Average Confidence: {avg_c * 100:.2f}%", styles["Heading3"]))
    story.append(Spacer(1, 0.12 * inch))

    cat_stats = list(
        queryset.values("predicted_label").annotate(cnt=Count("id"), avg_c=Avg("confidence_score")).order_by("-cnt")
    )
    rows = [["Fabric Category", "Count", "Share", "Avg Confidence"]]
    for row in cat_stats:
        share = (row["cnt"] / total * 100.0) if total else 0.0
        rows.append([row["predicted_label"], str(row["cnt"]), f"{share:.1f}%", f"{(row['avg_c'] or 0) * 100:.1f}%"])
    if len(rows) == 1:
        rows.append(["No records", "0", "0.0%", "0.0%"])

    t = Table(rows, colWidths=[2.3 * inch, 1.2 * inch, 1.4 * inch, 1.6 * inch])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E3D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D6CFC2")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph("Recent Classifications", styles["Heading2"]))
    rec_rows = [["Filename", "Category", "Confidence", "Model", "Date"]]
    for item in queryset[:25]:
        rec_rows.append(
            [
                item.fabric_image.original_filename[:28],
                item.predicted_label,
                f"{item.confidence_percent:.1f}%",
                item.model_version.version_tag[:20],
                item.created_at.strftime("%Y-%m-%d"),
            ]
        )
    t_rec = Table(rec_rows, colWidths=[1.8 * inch, 1.1 * inch, 1.0 * inch, 1.5 * inch, 1.1 * inch])
    t_rec.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E3330")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D6CFC2")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t_rec)

    doc.build(story)
    return buf.getvalue()


def _build_excel_bytes(queryset) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Classifications"
    headers = [
        "ID",
        "Filename",
        "Predicted Category",
        "Confidence (%)",
        "Top 3 Predictions",
        "Uncertain/Warning",
        "Model Version",
        "Processing Time (ms)",
        "Quality Score",
        "Classified At (UTC)",
    ]
    ws.append(headers)
    header_fill = PatternFill("solid", fgColor="1F4E3D")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for r in queryset:
        top3 = ", ".join(f"{p.label} ({p.confidence_percent:.1f}%)" for p in r.top_predictions.all())
        ws.append(
            [
                r.pk,
                r.fabric_image.original_filename,
                r.predicted_label,
                r.confidence_percent,
                top3,
                "Yes" if r.is_uncertain_or_invalid else "No",
                r.model_version.version_tag,
                r.processing_time_ms,
                r.fabric_image.quality_score,
                r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )

    ws_stats = wb.create_sheet("Category Summary")
    ws_stats.append(["Category", "Count", "Average Confidence (%)"])
    for cell in ws_stats[1]:
        cell.fill = header_fill
        cell.font = header_font
    for row in queryset.values("predicted_label").annotate(cnt=Count("id"), avg_c=Avg("confidence_score")).order_by("-cnt"):
        ws_stats.append([row["predicted_label"], row["cnt"], round((row["avg_c"] or 0) * 100.0, 2)])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _build_csv_bytes(queryset) -> bytes:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "ID",
            "Filename",
            "Predicted Category",
            "Confidence (%)",
            "Top 3 Predictions",
            "Uncertain",
            "Model Version",
            "Processing Time (ms)",
            "Classified At (UTC)",
        ]
    )
    for r in queryset:
        top3 = " | ".join(f"{p.label} ({p.confidence_percent:.1f}%)" for p in r.top_predictions.all())
        writer.writerow(
            [
                r.pk,
                r.fabric_image.original_filename,
                r.predicted_label,
                f"{r.confidence_percent:.2f}",
                top3,
                "Yes" if r.is_uncertain_or_invalid else "No",
                r.model_version.version_tag,
                f"{r.processing_time_ms:.2f}",
                r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )
    return out.getvalue().encode("utf-8-sig")


@login_required
def reports_hub_view(request):
    """Generate and manage PDF, Excel, and CSV inspection reports."""
    base_qs = ClassificationResult.objects.select_related(
        "fabric_image", "model_version", "user"
    ).prefetch_related("top_predictions")
    if not is_admin_user(request.user):
        base_qs = base_qs.filter(user=request.user)

    if is_admin_user(request.user):
        generated_reports = ClassificationReport.objects.select_related("user", "classification").all()[:30]
    else:
        generated_reports = ClassificationReport.objects.filter(user=request.user).select_related("classification")[:30]

    return render(
        request,
        "reports/reports_hub.html",
        {
            "classifications": base_qs[:40],
            "generated_reports": generated_reports,
            "total_records": base_qs.count(),
            "nav_section": "reports",
        },
    )


@login_required
def generate_report_view(request):
    if request.method != "POST":
        return redirect("reports:hub")

    report_type = request.POST.get("report_type", ClassificationReport.TYPE_AGGREGATE)
    report_format = request.POST.get("report_format", ClassificationReport.FORMAT_PDF).lower()
    classification_id = request.POST.get("classification_id")

    if report_format not in ("pdf", "xlsx", "csv"):
        messages.error(request, "Unsupported report format.")
        return redirect("reports:hub")

    base_qs = ClassificationResult.objects.select_related(
        "fabric_image", "model_version", "user"
    ).prefetch_related("top_predictions")
    if not is_admin_user(request.user):
        base_qs = base_qs.filter(user=request.user)

    target_cls = None
    if report_type == ClassificationReport.TYPE_SINGLE and classification_id:
        target_cls = get_object_or_404(ClassificationResult, pk=classification_id)
        if target_cls.user_id != request.user.id and not is_admin_user(request.user):
            return HttpResponseForbidden("Cannot generate a report for another user's record.")
        qs = base_qs.filter(pk=target_cls.pk)
        title = f"Inspection: {target_cls.fabric_image.original_filename}"
    else:
        report_type = ClassificationReport.TYPE_AGGREGATE
        qs = base_qs
        title = f"Aggregate Classification Report ({timezone.now().strftime('%Y-%m-%d')})"

    if report_format == "pdf":
        file_bytes = _build_single_pdf(target_cls) if target_cls else _build_aggregate_pdf(qs, request.user)
        ext = "pdf"
    elif report_format == "xlsx":
        file_bytes = _build_excel_bytes(qs)
        ext = "xlsx"
    else:
        file_bytes = _build_csv_bytes(qs)
        ext = "csv"

    fname = f"texvision_{report_type}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
    report = ClassificationReport(
        user=request.user,
        report_type=report_type,
        report_format=report_format,
        classification=target_cls,
        title=title[:200],
        record_count=qs.count(),
    )
    report.file.save(fname, ContentFile(file_bytes), save=True)

    log_activity(
        "report_generated",
        f"Generated {report_format.upper()} report '{report.title}' ({report.record_count} records).",
        user=request.user,
        category="report",
        request=request,
    )
    messages.success(request, f"Report '{report.title}' generated.")
    return redirect("reports:download", pk=report.pk)


@login_required
def download_report_view(request, pk: int):
    report = get_object_or_404(ClassificationReport, pk=pk)
    if report.user_id != request.user.id and not is_admin_user(request.user):
        return HttpResponseForbidden("You do not have permission to download this report.")
    return FileResponse(report.file.open("rb"), as_attachment=True, filename=Path(report.file.name).name)
