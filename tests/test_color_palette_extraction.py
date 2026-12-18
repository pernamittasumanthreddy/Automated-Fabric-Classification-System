import numpy as np
from ml_pipeline.texture import analyze_fabric_texture


def test_dominant_color_palette_percentages_sum_near_100():
    img = np.zeros((128, 128, 3), dtype=np.uint8)
    img[:, :64] = [30, 60, 120]
    img[:, 64:] = [210, 200, 185]
    res = analyze_fabric_texture(img)
    total_pct = sum(s["percentage"] for s in res.color_distribution["palette"])
    assert 99.0 <= total_pct <= 101.0
