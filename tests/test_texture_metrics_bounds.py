import numpy as np
from ml_pipeline.texture import analyze_fabric_texture


def test_texture_metrics_stay_within_valid_ranges():
    rng = np.random.default_rng(7)
    img = rng.integers(50, 200, size=(200, 200, 3), dtype=np.uint8)
    res = analyze_fabric_texture(img)
    assert 0.0 <= res.glcm_homogeneity <= 1.0
    assert 0.0 <= res.glcm_energy <= 1.0
    assert 0.0 <= res.edge_density <= 1.0
    assert 0.0 <= res.dominant_orientation_deg <= 180.0
    assert res.feature_vector.shape == (9,)
