"""
Multi-modal fabric visual similarity computation combining CNN embeddings,
CV texture vectors (GLCM/LBP/edges), and HSV color histogram distributions.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class ComparisonMetrics:
    embedding_similarity: float
    texture_similarity: float
    color_similarity: float
    overall_similarity_score: float
    comparison_notes: str


def _cosine_similarity_01(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    if vec_a.size == 0 or vec_b.size == 0 or vec_a.size != vec_b.size:
        return 0.0
    na = float(np.linalg.norm(vec_a))
    nb = float(np.linalg.norm(vec_b))
    if na < 1e-8 or nb < 1e-8:
        return 0.0
    cos = float(np.dot(vec_a, vec_b) / (na * nb))
    # Map [-1, 1] -> [0, 1] (ReLU embeddings are normally >= 0 already)
    return max(0.0, min(1.0, cos))


def _histogram_intersection(hist_a: list[float], hist_b: list[float]) -> float:
    if not hist_a or not hist_b or len(hist_a) != len(hist_b):
        return 0.0
    a = np.asarray(hist_a, dtype=np.float64)
    b = np.asarray(hist_b, dtype=np.float64)
    a = a / (a.sum() + 1e-9)
    b = b / (b.sum() + 1e-9)
    # Bhattacharyya coefficient in [0, 1]
    return float(np.clip(np.sum(np.sqrt(a * b)), 0.0, 1.0))


def compare_fabric_representations(
    *,
    emb_a: list[float],
    emb_b: list[float],
    texture_vec_a: np.ndarray,
    texture_vec_b: np.ndarray,
    color_dist_a: dict,
    color_dist_b: dict,
    label_a: str = "",
    label_b: str = "",
) -> ComparisonMetrics:
    """Compute CNN embedding, texture, color, and weighted overall similarity scores in [0, 1]."""
    emb_sim = _cosine_similarity_01(np.asarray(emb_a, dtype=np.float64), np.asarray(emb_b, dtype=np.float64))
    tex_sim = _cosine_similarity_01(texture_vec_a.astype(np.float64), texture_vec_b.astype(np.float64))

    hue_sim = _histogram_intersection(color_dist_a.get("hue_hist", []), color_dist_b.get("hue_hist", []))
    sat_sim = _histogram_intersection(color_dist_a.get("sat_hist", []), color_dist_b.get("sat_hist", []))
    val_sim = _histogram_intersection(color_dist_a.get("val_hist", []), color_dist_b.get("val_hist", []))
    color_sim = float(0.55 * hue_sim + 0.25 * sat_sim + 0.20 * val_sim)

    overall = float(0.50 * emb_sim + 0.30 * tex_sim + 0.20 * color_sim)

    notes_parts = []
    if overall >= 0.80:
        notes_parts.append("Strong overall visual correspondence across learned CNN features and surface texture.")
    elif overall >= 0.55:
        notes_parts.append("Moderate visual similarity; swatches share partial structural or tonal characteristics.")
    else:
        notes_parts.append("Low visual similarity; swatches exhibit distinct weave/grain or chromatic profiles.")

    if label_a and label_b:
        if label_a.lower() == label_b.lower():
            notes_parts.append(f"Both swatches were classified as '{label_a}'.")
        else:
            notes_parts.append(f"Predicted classes differ ('{label_a}' vs '{label_b}').")

    notes_parts.append(
        "Important: Visual similarity reflects photographic appearance only and is not proof of identical fiber or chemical composition."
    )

    return ComparisonMetrics(
        embedding_similarity=round(emb_sim, 4),
        texture_similarity=round(tex_sim, 4),
        color_similarity=round(color_sim, 4),
        overall_similarity_score=round(overall, 4),
        comparison_notes=" ".join(notes_parts),
    )
