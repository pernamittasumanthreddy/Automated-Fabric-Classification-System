"""
Computer-vision fabric surface & texture analysis (GLCM, LBP, Sobel orientation, FFT periodicity, color).
All findings are reported strictly as visual observations rather than certified chemical fiber analysis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern


@dataclass
class TextureResult:
    glcm_contrast: float
    glcm_dissimilarity: float
    glcm_homogeneity: float
    glcm_energy: float
    glcm_correlation: float
    lbp_uniformity: float
    lbp_entropy: float
    edge_density: float
    dominant_orientation_deg: float
    surface_regularity_score: float
    appearance_hint: str
    color_distribution: dict[str, Any]
    observations: list[str]
    edge_preview_rgb: np.ndarray
    lbp_preview_rgb: np.ndarray
    feature_vector: np.ndarray


def _extract_dominant_colors(rgb_small: np.ndarray, k: int = 5) -> list[dict[str, Any]]:
    """Extract top k dominant colors using OpenCV k-means clustering."""
    pixels = rgb_small.reshape((-1, 3)).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1.0)
    _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=k)
    total = float(counts.sum()) or 1.0
    order = np.argsort(-counts)

    palette = []
    for idx in order:
        r, g, b = [int(max(0, min(255, round(c)))) for c in centers[idx]]
        palette.append(
            {
                "hex": f"#{r:02X}{g:02X}{b:02X}",
                "rgb": [r, g, b],
                "percentage": round(float(counts[idx]) / total * 100.0, 1),
            }
        )
    return palette


def analyze_fabric_texture(rgb_image: np.ndarray) -> TextureResult:
    """Compute GLCM, LBP, edge orientation, FFT periodicity, and color metrics from a fabric image."""
    resized = cv2.resize(rgb_image, (256, 256), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized, cv2.COLOR_RGB2GRAY)

    # 1. Gray-Level Co-occurrence Matrix (quantized to 32 levels for speed and stability)
    gray_q = (gray // 8).astype(np.uint8)
    glcm = graycomatrix(
        gray_q,
        distances=[1, 3],
        angles=[0, np.pi / 4, np.pi / 2, 3 * np.pi / 4],
        levels=32,
        symmetric=True,
        normed=True,
    )
    glcm_contrast = float(np.mean(graycoprops(glcm, "contrast")))
    glcm_dissimilarity = float(np.mean(graycoprops(glcm, "dissimilarity")))
    glcm_homogeneity = float(np.mean(graycoprops(glcm, "homogeneity")))
    glcm_energy = float(np.mean(graycoprops(glcm, "energy")))
    glcm_correlation = float(np.mean(graycoprops(glcm, "correlation")))

    # 2. Local Binary Patterns (uniform, R=2, P=16)
    lbp = local_binary_pattern(gray, P=16, R=2, method="uniform")
    n_bins = 18
    lbp_hist, _ = np.histogram(lbp.ravel(), bins=n_bins, range=(0, n_bins), density=False)
    lbp_probs = lbp_hist.astype(np.float64) / (lbp_hist.sum() + 1e-10)
    lbp_uniformity = float(np.sum(lbp_probs ** 2))
    nonzero = lbp_probs[lbp_probs > 0]
    lbp_entropy = float(-np.sum(nonzero * np.log2(nonzero)))

    # Warm olive/slate visual map for LBP preview
    lbp_norm = np.clip((lbp / float(n_bins - 1)) * 255.0, 0, 255).astype(np.uint8)
    lbp_preview_rgb = cv2.applyColorMap(lbp_norm, cv2.COLORMAP_BONE)
    lbp_preview_rgb = cv2.cvtColor(lbp_preview_rgb, cv2.COLOR_BGR2RGB)

    # 3. Edge detection & Sobel gradient orientation
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    canny = cv2.Canny(blurred, 45, 135)
    edge_density = float(np.mean(canny > 0))
    # Render ivory-on-charcoal edge preview matching TexVision aesthetic
    edge_preview_rgb = np.zeros_like(resized)
    edge_preview_rgb[:, :] = [28, 30, 29]
    edge_preview_rgb[canny > 0] = [232, 224, 210]

    gx = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    angles = (np.degrees(np.arctan2(gy, gx)) + 180.0) % 180.0
    mask = mag > np.percentile(mag, 70)
    if np.any(mask):
        hist_ang, bin_edges = np.histogram(angles[mask], bins=18, range=(0.0, 180.0), weights=mag[mask])
        peak_idx = int(np.argmax(hist_ang))
        dominant_orientation_deg = float((bin_edges[peak_idx] + bin_edges[peak_idx + 1]) / 2.0)
        orientation_concentration = float(hist_ang[peak_idx] / (np.sum(hist_ang) + 1e-8))
    else:
        dominant_orientation_deg = 0.0
        orientation_concentration = 0.0

    # 4. 2D FFT spectral periodicity / surface regularity score
    f = np.fft.fftshift(np.fft.fft2(gray.astype(np.float32) - np.mean(gray)))
    mag_spec = np.abs(f)
    cy, cx = mag_spec.shape[0] // 2, mag_spec.shape[1] // 2
    mag_spec[cy - 4 : cy + 5, cx - 4 : cx + 5] = 0.0
    peak_ratio = float(np.max(mag_spec) / (np.mean(mag_spec) + 1e-8))
    surface_regularity_score = float(min(100.0, max(0.0, (peak_ratio / 60.0) * 100.0)))

    # 5. Color distribution (RGB stats + HSV hue/sat/val + dominant palette)
    hsv = cv2.cvtColor(resized, cv2.COLOR_RGB2HSV)
    color_small = cv2.resize(resized, (96, 96), interpolation=cv2.INTER_AREA)
    palette = _extract_dominant_colors(color_small, k=5)

    # 16-bin Hue + 8-bin Saturation histogram for similarity comparisons
    h_hist = cv2.calcHist([hsv], [0], None, [16], [0, 180]).flatten()
    s_hist = cv2.calcHist([hsv], [1], None, [8], [0, 256]).flatten()
    v_hist = cv2.calcHist([hsv], [2], None, [8], [0, 256]).flatten()
    h_hist = (h_hist / (h_hist.sum() + 1e-8)).round(5).tolist()
    s_hist = (s_hist / (s_hist.sum() + 1e-8)).round(5).tolist()
    v_hist = (v_hist / (v_hist.sum() + 1e-8)).round(5).tolist()

    color_distribution = {
        "mean_rgb": [round(float(x), 1) for x in np.mean(resized, axis=(0, 1))],
        "std_rgb": [round(float(x), 1) for x in np.std(resized, axis=(0, 1))],
        "mean_saturation": round(float(np.mean(hsv[:, :, 1])), 1),
        "mean_brightness": round(float(np.mean(hsv[:, :, 2])), 1),
        "palette": palette,
        "hue_hist": h_hist,
        "sat_hist": s_hist,
        "val_hist": v_hist,
    }

    # 6. Visual appearance categorization (strictly observational, not chemical certification)
    if surface_regularity_score >= 45.0 and orientation_concentration >= 0.14:
        if 25 <= dominant_orientation_deg <= 65 or 115 <= dominant_orientation_deg <= 155:
            appearance_hint = "Diagonal ridge / twill-like directional surface pattern"
        else:
            appearance_hint = "Periodic orthogonal weave-like visual grid"
    elif edge_density >= 0.14 and glcm_contrast >= 4.0:
        appearance_hint = "High-relief fibrous, knitted, or textured slub appearance"
    elif glcm_homogeneity >= 0.72 and edge_density < 0.08:
        appearance_hint = "Smooth, fine-grained or lustrous low-relief surface"
    else:
        appearance_hint = "Moderate-grain irregular or soft-pile visual texture"

    observations = [
        f"Visual surface hint: {appearance_hint}.",
        (
            f"GLCM homogeneity ({glcm_homogeneity:.3f}) and contrast ({glcm_contrast:.2f}) indicate "
            + ("a relatively smooth micro-surface." if glcm_homogeneity > 0.65 else "pronounced local yarn or grain relief.")
        ),
        (
            f"Edge density is {edge_density * 100:.1f}% with primary gradient orientation near "
            f"{dominant_orientation_deg:.0f}°."
        ),
        (
            f"Spectral regularity score is {surface_regularity_score:.1f}/100 "
            + ("(noticeable repeating thread periodicity)." if surface_regularity_score >= 40 else "(organic/non-periodic fold or pile dominance).")
        ),
        "Note: Computer-vision texture metrics describe surface appearance only and do not verify chemical fiber composition.",
    ]

    feature_vec = np.array(
        [
            glcm_contrast / 25.0,
            glcm_dissimilarity / 5.0,
            glcm_homogeneity,
            glcm_energy,
            (glcm_correlation + 1.0) / 2.0,
            lbp_uniformity,
            lbp_entropy / 4.5,
            edge_density * 4.0,
            surface_regularity_score / 100.0,
        ],
        dtype=np.float32,
    )

    return TextureResult(
        glcm_contrast=round(glcm_contrast, 4),
        glcm_dissimilarity=round(glcm_dissimilarity, 4),
        glcm_homogeneity=round(glcm_homogeneity, 4),
        glcm_energy=round(glcm_energy, 4),
        glcm_correlation=round(glcm_correlation, 4),
        lbp_uniformity=round(lbp_uniformity, 4),
        lbp_entropy=round(lbp_entropy, 4),
        edge_density=round(edge_density, 4),
        dominant_orientation_deg=round(dominant_orientation_deg, 1),
        surface_regularity_score=round(surface_regularity_score, 1),
        appearance_hint=appearance_hint,
        color_distribution=color_distribution,
        observations=observations,
        edge_preview_rgb=edge_preview_rgb,
        lbp_preview_rgb=lbp_preview_rgb,
        feature_vector=feature_vec,
    )
