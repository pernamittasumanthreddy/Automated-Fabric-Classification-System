"""
Image validation, quality assessment, and model-consistent preprocessing utilities.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_UPLOAD_BYTES_DEFAULT = 10 * 1024 * 1024
MIN_IMAGE_DIM = 64


@dataclass
class ValidatedImageResult:
    rgb_array: np.ndarray
    width: int
    height: int
    image_format: str
    file_size_bytes: int


@dataclass
class QualityAssessment:
    quality_score: float
    sharpness_laplacian: float
    mean_brightness: float
    contrast_std: float
    edge_ratio: float
    is_valid_fabric_candidate: bool
    notes: list[str]


def validate_uploaded_image(
    file_obj,
    *,
    filename: str = "",
    max_bytes: int = MAX_UPLOAD_BYTES_DEFAULT,
) -> ValidatedImageResult:
    """Validate uploaded image extension, size, integrity, and dimensions, returning RGB array."""
    name = filename or getattr(file_obj, "name", "upload.jpg")
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension '{ext}'. Allowed formats: JPG, JPEG, PNG, WEBP.")

    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    raw_bytes = file_obj.read()
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)

    size_bytes = len(raw_bytes)
    if size_bytes == 0:
        raise ValueError("Uploaded file is empty.")
    if size_bytes > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise ValueError(f"File size ({size_bytes / (1024 * 1024):.2f} MB) exceeds the {max_mb:.0f} MB limit.")

    try:
        probe = Image.open(io.BytesIO(raw_bytes))
        img_format = (probe.format or "").upper()
        probe.verify()
    except Exception as exc:
        raise ValueError(f"Invalid or corrupted image file: {exc}") from exc

    if img_format not in ALLOWED_FORMATS:
        raise ValueError(f"Unsupported image format '{img_format}'. Allowed: JPEG, PNG, WEBP.")

    img = Image.open(io.BytesIO(raw_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    width, height = img.size
    if width < MIN_IMAGE_DIM or height < MIN_IMAGE_DIM:
        raise ValueError(
            f"Image resolution ({width}x{height}) is too small for reliable texture recognition (minimum {MIN_IMAGE_DIM}x{MIN_IMAGE_DIM})."
        )

    rgb_array = np.asarray(img, dtype=np.uint8)
    return ValidatedImageResult(
        rgb_array=rgb_array,
        width=width,
        height=height,
        image_format=img_format,
        file_size_bytes=size_bytes,
    )


def assess_image_quality(rgb_image: np.ndarray) -> QualityAssessment:
    """Assess focus sharpness, lighting exposure, contrast, and basic visual texture plausibility."""
    gray = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2GRAY)
    resized_gray = cv2.resize(gray, (256, 256), interpolation=cv2.INTER_AREA)

    sharpness = float(cv2.Laplacian(resized_gray, cv2.CV_64F).var())
    brightness = float(np.mean(resized_gray))
    contrast = float(np.std(resized_gray))

    edges = cv2.Canny(resized_gray, 50, 150)
    edge_ratio = float(np.mean(edges > 0))

    # Check if image is mostly blank/solid color or extreme uniform synthetic graphics
    hist = cv2.calcHist([resized_gray], [0], None, [32], [0, 256]).flatten()
    hist_probs = hist / (hist.sum() + 1e-8)
    dominant_bin_ratio = float(np.max(hist_probs))

    notes: list[str] = []
    is_valid = True
    score = 100.0

    if contrast < 6.0 or dominant_bin_ratio > 0.85:
        is_valid = False
        score -= 55.0
        notes.append("Image appears nearly uniform or blank with insufficient textile surface variation.")
    elif contrast < 14.0:
        score -= 15.0
        notes.append("Low tonal contrast; indirect lighting may reduce weave visibility.")

    if brightness < 25.0:
        score -= 25.0
        notes.append("Image is severely underexposed (too dark).")
    elif brightness > 238.0:
        score -= 25.0
        notes.append("Image is severely overexposed (washed out).")

    if sharpness < 18.0:
        score -= 25.0
        notes.append("Low focus sharpness (motion blur or out-of-focus macro capture).")
    elif sharpness < 45.0:
        score -= 10.0
        notes.append("Moderate focus sharpness.")

    if edge_ratio < 0.004:
        score -= 20.0
        notes.append("Minimal fine surface edge structure detected.")

    if not notes:
        notes.append("Good exposure, focus sharpness, and textile surface detail.")

    score = max(0.0, min(100.0, round(score, 1)))
    return QualityAssessment(
        quality_score=score,
        sharpness_laplacian=round(sharpness, 2),
        mean_brightness=round(brightness, 2),
        contrast_std=round(contrast, 2),
        edge_ratio=round(edge_ratio, 4),
        is_valid_fabric_candidate=is_valid,
        notes=notes,
    )


def preprocess_fabric_image(
    rgb_image: np.ndarray,
    *,
    target_size: int = 224,
    apply_denoise: bool = True,
    apply_clahe: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create a visually standardized fabric swatch image for both preview and CNN input.

    Returns:
        (processed_uint8_rgb, float32_0_to_255_rgb)
    """
    # Center-crop gently only if extreme aspect ratio, otherwise resize cleanly
    h, w = rgb_image.shape[:2]
    if max(h, w) / max(1, min(h, w)) > 2.2:
        side = min(h, w)
        y0 = (h - side) // 2
        x0 = (w - side) // 2
        working = rgb_image[y0 : y0 + side, x0 : x0 + side]
    else:
        working = rgb_image

    interp = cv2.INTER_AREA if (h > target_size or w > target_size) else cv2.INTER_CUBIC
    resized = cv2.resize(working, (target_size, target_size), interpolation=interp)

    if apply_denoise:
        # Mild edge-preserving bilateral filter preserves thread boundaries while reducing sensor noise
        resized = cv2.bilateralFilter(resized, d=5, sigmaColor=24, sigmaSpace=24)

    if apply_clahe:
        lab = cv2.cvtColor(resized, cv2.COLOR_RGB2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        l_enhanced = clahe.apply(l_ch)
        lab_enhanced = cv2.merge((l_enhanced, a_ch, b_ch))
        resized = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2RGB)

    return resized.astype(np.uint8), resized.astype(np.float32)


def preprocess_for_model(
    rgb_image: np.ndarray,
    architecture: str = "mobilenetv2",
    target_size: int = 224,
) -> np.ndarray:
    """
    Exact preprocessing applied during both training and inference.
    Models encapsulate architecture-specific normalization layers (MobileNetV2/EfficientNet/Rescaling),
    so inputs passed to the Keras model are standardized float32 images in [0, 255] after CLAHE/denoise.
    """
    _, float_rgb = preprocess_fabric_image(
        rgb_image,
        target_size=target_size,
        apply_denoise=True,
        apply_clahe=True,
    )
    return float_rgb


def encode_rgb_to_png_bytes(rgb_image: np.ndarray) -> bytes:
    """Encode an RGB uint8 numpy array to PNG bytes for storage."""
    buf = io.BytesIO()
    Image.fromarray(rgb_image).save(buf, format="PNG")
    return buf.getvalue()
