"""Configurable GLCM and LBP inspection profiles for different textile weave scales."""

TEXTURE_PROFILES = {
    "fine_weave": {
        "glcm_distances": [1, 2],
        "lbp_radius": 1,
        "lbp_points": 8,
        "notes": "High-resolution close-ups of silk, satin, poplin, and shirting cotton.",
    },
    "medium_twill": {
        "glcm_distances": [1, 3],
        "lbp_radius": 2,
        "lbp_points": 16,
        "notes": "Balanced default for denim twill, linen slubs, and worsted wool.",
    },
    "coarse_pile": {
        "glcm_distances": [2, 5],
        "lbp_radius": 3,
        "lbp_points": 24,
        "notes": "Coarse knitwear, tweed, and cut-pile velvet surfaces.",
    },
}
