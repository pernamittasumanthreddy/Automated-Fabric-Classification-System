"""Batch directory fabric inference helper returning structured summary rows."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps

from ml_pipeline.dataset_utils import IMAGE_EXTS
from ml_pipeline.inference import predict_fabric_image


def classify_directory(
    directory: str | Path,
    *,
    model_file_path: str | Path,
    class_indices_path: str | Path,
    confidence_threshold: float = 0.42,
) -> list[dict[str, Any]]:
    """Run CNN inference over all valid fabric images in a directory."""
    folder = Path(directory)
    if not folder.exists() or not folder.is_dir():
        raise FileNotFoundError(f"Directory not found: {folder}")

    rows: list[dict[str, Any]] = []
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        with Image.open(path) as im:
            rgb = np.asarray(ImageOps.exif_transpose(im).convert("RGB"), dtype=np.uint8)
        out = predict_fabric_image(
            rgb,
            model_file_path=model_file_path,
            class_indices_path=class_indices_path,
            confidence_threshold=confidence_threshold,
        )
        rows.append(
            {
                "filename": path.name,
                "predicted_label": out.predicted_label,
                "confidence_score": out.confidence_score,
                "is_uncertain_or_invalid": out.is_uncertain_or_invalid,
                "processing_time_ms": out.processing_time_ms,
            }
        )
    return rows
