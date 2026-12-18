"""
Cached CNN inference engine and 128-D feature embedding extractor for TexVision.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from ml_pipeline.preprocessing import assess_image_quality, preprocess_for_model


_CACHE_LOCK = threading.Lock()
_MODEL_CACHE: dict[str, dict[str, Any]] = {}


@dataclass
class InferenceOutput:
    predicted_label: str
    confidence_score: float
    top_predictions: list[dict[str, Any]]
    all_probabilities: dict[str, float]
    embedding_vector: list[float]
    is_uncertain_or_invalid: bool
    warning_message: str
    processing_time_ms: float
    entropy_normalized: float


def clear_model_cache():
    """Clear in-memory loaded Keras models (useful after training or model switching)."""
    with _CACHE_LOCK:
        _MODEL_CACHE.clear()


def load_model_bundle(model_file_path: str | Path, class_indices_path: str | Path) -> dict[str, Any]:
    """Load and cache both classifier model and its embedding extractor sub-model."""
    model_path = Path(model_file_path)
    classes_path = Path(class_indices_path)

    if not model_path.exists():
        raise FileNotFoundError(f"Trained model file not found: {model_path}")
    if not classes_path.exists():
        raise FileNotFoundError(f"Class mapping file not found: {classes_path}")

    mtime = model_path.stat().st_mtime
    cache_key = str(model_path.resolve())

    with _CACHE_LOCK:
        cached = _MODEL_CACHE.get(cache_key)
        if cached and cached["mtime"] == mtime:
            return cached

        import tensorflow as tf

        model = tf.keras.models.load_model(model_path, compile=False)
        classes_meta = json.loads(classes_path.read_text(encoding="utf-8"))

        # Build dual-output model returning both softmax probabilities and 128-D embedding
        try:
            emb_layer = model.get_layer("embedding_layer")
            dual_model = tf.keras.Model(inputs=model.inputs, outputs=[model.output, emb_layer.output])
        except Exception:
            dual_model = None

        bundle = {
            "mtime": mtime,
            "model": model,
            "dual_model": dual_model,
            "class_names": classes_meta["class_names"],
            "architecture": classes_meta.get("architecture", "mobilenetv2"),
            "input_size": int(classes_meta.get("input_size", 224)),
        }
        _MODEL_CACHE[cache_key] = bundle
        return bundle


def predict_fabric_image(
    rgb_image: np.ndarray,
    *,
    model_file_path: str | Path,
    class_indices_path: str | Path,
    confidence_threshold: float = 0.42,
) -> InferenceOutput:
    """Run real CNN inference, quality check, uncertainty detection, and embedding extraction."""
    t0 = time.perf_counter()
    bundle = load_model_bundle(model_file_path, class_indices_path)
    class_names: list[str] = bundle["class_names"]
    architecture: str = bundle["architecture"]
    input_size: int = bundle["input_size"]

    quality = assess_image_quality(rgb_image)
    preprocessed = preprocess_for_model(rgb_image, architecture=architecture, target_size=input_size)
    batch = np.expand_dims(preprocessed, axis=0)

    if bundle["dual_model"] is not None:
        probs_arr, emb_arr = bundle["dual_model"].predict(batch, verbose=0)
        probs = probs_arr[0].astype(np.float64)
        emb = emb_arr[0].astype(np.float64)
    else:
        probs = bundle["model"].predict(batch, verbose=0)[0].astype(np.float64)
        emb = np.zeros((128,), dtype=np.float64)

    # L2-normalize embedding vector for cosine similarity comparisons
    emb_norm = float(np.linalg.norm(emb))
    if emb_norm > 1e-8:
        emb = emb / emb_norm

    probs = np.clip(probs, 1e-9, 1.0)
    probs = probs / np.sum(probs)

    sorted_indices = np.argsort(-probs)
    top_idx = int(sorted_indices[0])
    top_label = class_names[top_idx]
    top_conf = float(probs[top_idx])

    top_3 = [
        {
            "rank": rank + 1,
            "label": class_names[int(idx)],
            "confidence": round(float(probs[int(idx)]), 6),
        }
        for rank, idx in enumerate(sorted_indices[:3])
    ]
    all_probs = {class_names[i]: round(float(probs[i]), 6) for i in range(len(class_names))}

    # Normalized Shannon entropy in [0, 1] to flag ambiguous / out-of-distribution inputs
    k = max(2, len(class_names))
    entropy = float(-np.sum(probs * np.log(probs)))
    entropy_norm = float(entropy / np.log(k))

    warnings: list[str] = []
    uncertain = False

    if not quality.is_valid_fabric_candidate:
        uncertain = True
        warnings.append(
            "Uploaded image lacks clear fabric surface variation (e.g., blank or uniform image). "
            "Prediction is unreliable."
        )
    if top_conf < confidence_threshold:
        uncertain = True
        warnings.append(
            f"Low prediction confidence ({top_conf * 100:.1f}% < {confidence_threshold * 100:.0f}% threshold). "
            "This sample may belong to an unsupported material or require a clearer close-up."
        )
    elif entropy_norm > 0.88:
        uncertain = True
        warnings.append(
            "High class uncertainty detected across multiple fabric categories; verify with a closer macro photograph."
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return InferenceOutput(
        predicted_label=top_label,
        confidence_score=round(top_conf, 6),
        top_predictions=top_3,
        all_probabilities=all_probs,
        embedding_vector=[round(float(v), 6) for v in emb.tolist()],
        is_uncertain_or_invalid=uncertain,
        warning_message=" ".join(warnings),
        processing_time_ms=elapsed_ms,
        entropy_normalized=round(entropy_norm, 4),
    )
