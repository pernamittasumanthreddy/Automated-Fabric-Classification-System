import numpy as np
from ml_pipeline.preprocessing import assess_image_quality, encode_rgb_to_png_bytes, preprocess_fabric_image


def test_extreme_aspect_ratio_center_crop_and_png_encode():
    wide = np.random.default_rng(42).integers(40, 220, size=(120, 420, 3), dtype=np.uint8)
    uint8_img, float_img = preprocess_fabric_image(wide, target_size=224, apply_denoise=False, apply_clahe=False)
    assert uint8_img.shape == (224, 224, 3)
    assert float_img.dtype == np.float32
    png_bytes = encode_rgb_to_png_bytes(uint8_img)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"

    dark = np.full((128, 128, 3), 10, dtype=np.uint8)
    q_dark = assess_image_quality(dark)
    assert q_dark.quality_score < 60.0
