import numpy as np
from ml_pipeline.inference import clear_model_cache, predict_fabric_image
from ml_pipeline.trainer import build_model
import json


def test_low_confidence_threshold_triggers_warning(tmp_path):
    model = build_model("custom_cnn", num_classes=3, input_size=96)
    mp = tmp_path / "u.keras"
    cp = tmp_path / "u.json"
    model.save(mp)
    cp.write_text(json.dumps({"architecture": "custom_cnn", "input_size": 96, "class_names": ["cotton", "denim", "wool"]}))
    clear_model_cache()
    rgb = np.random.default_rng(1).integers(40, 220, size=(120, 120, 3), dtype=np.uint8)
    out = predict_fabric_image(rgb, model_file_path=mp, class_indices_path=cp, confidence_threshold=0.99)
    assert out.is_uncertain_or_invalid is True
    assert "threshold" in out.warning_message.lower() or "uncertainty" in out.warning_message.lower()
