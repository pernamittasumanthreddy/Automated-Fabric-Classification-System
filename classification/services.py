"""
Reusable classification orchestration service bridging Django ORM models and ml_pipeline.
"""

from __future__ import annotations

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction

from classification.models import ClassificationResult, FabricImage, PredictionDetail
from core.utils import log_activity
from fabric_library.models import FabricCategory
from ml_pipeline.inference import predict_fabric_image
from ml_pipeline.preprocessing import (
    assess_image_quality,
    encode_rgb_to_png_bytes,
    preprocess_fabric_image,
    validate_uploaded_image,
)
from model_management.models import ModelVersion


def run_fabric_classification(file_obj, *, user, filename: str = "", request=None) -> ClassificationResult:
    """
    Validate image, assess quality, save original + preprocessed preview,
    run active CNN model inference, and persist ClassificationResult + PredictionDetail rows.
    """
    active_model = ModelVersion.objects.filter(is_active=True).order_by("-created_at").first()
    if active_model is None:
        raise RuntimeError(
            "No active trained CNN model is available yet. Please train or activate a model in Model Performance."
        )

    validated = validate_uploaded_image(
        file_obj,
        filename=filename or getattr(file_obj, "name", "swatch.jpg"),
        max_bytes=settings.MAX_UPLOAD_SIZE_BYTES,
    )
    quality = assess_image_quality(validated.rgb_array)
    processed_uint8, _ = preprocess_fabric_image(
        validated.rgb_array,
        target_size=active_model.input_size,
        apply_denoise=True,
        apply_clahe=True,
    )

    inference = predict_fabric_image(
        validated.rgb_array,
        model_file_path=active_model.model_file_path,
        class_indices_path=active_model.class_indices_path,
        confidence_threshold=getattr(settings, "FABRIC_CONFIDENCE_THRESHOLD", 0.42),
    )

    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    raw_bytes = file_obj.read()
    orig_name = (filename or getattr(file_obj, "name", "fabric_swatch.jpg")).split("/")[-1].split("\\")[-1]
    preprocessed_bytes = encode_rgb_to_png_bytes(processed_uint8)

    category_lookup = {}
    for cat in FabricCategory.objects.all():
        category_lookup[cat.slug.lower()] = cat
        category_lookup[cat.name.lower()] = cat

    pred_cat = category_lookup.get(inference.predicted_label.lower())

    with transaction.atomic():
        fabric_img = FabricImage.objects.create(
            uploaded_by=user,
            original_filename=orig_name[:255],
            file_size_bytes=validated.file_size_bytes,
            width=validated.width,
            height=validated.height,
            image_format=validated.image_format,
            quality_score=quality.quality_score,
            quality_notes=quality.notes,
            is_valid_fabric=quality.is_valid_fabric_candidate,
        )
        fabric_img.image.save(orig_name[:120], ContentFile(raw_bytes), save=False)
        fabric_img.preprocessed_image.save(f"pre_{orig_name[:100]}.png", ContentFile(preprocessed_bytes), save=False)
        fabric_img.save()

        result = ClassificationResult.objects.create(
            fabric_image=fabric_img,
            user=user,
            model_version=active_model,
            predicted_category=pred_cat,
            predicted_label=inference.predicted_label,
            confidence_score=inference.confidence_score,
            is_uncertain_or_invalid=inference.is_uncertain_or_invalid,
            warning_message=inference.warning_message,
            processing_time_ms=inference.processing_time_ms,
            embedding_vector=inference.embedding_vector,
        )

        for item in inference.top_predictions:
            cat_obj = category_lookup.get(item["label"].lower())
            PredictionDetail.objects.create(
                classification=result,
                rank=item["rank"],
                category=cat_obj,
                label=item["label"],
                confidence=item["confidence"],
            )

    log_activity(
        "fabric_classified",
        f"Classified '{orig_name}' as '{inference.predicted_label}' ({inference.confidence_score * 100:.1f}%).",
        user=user,
        category="classification",
        metadata={
            "classification_id": result.pk,
            "predicted_label": inference.predicted_label,
            "confidence": inference.confidence_score,
            "uncertain": inference.is_uncertain_or_invalid,
        },
        request=request,
    )
    return result
