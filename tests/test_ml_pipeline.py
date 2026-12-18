import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import pytest

from ml_pipeline.comparison import compare_fabric_representations
from ml_pipeline.dataset_utils import inspect_dataset_directory
from ml_pipeline.inference import clear_model_cache, predict_fabric_image
from ml_pipeline.preprocessing import (
    assess_image_quality,
    preprocess_fabric_image,
    preprocess_for_model,
    validate_uploaded_image,
)
from ml_pipeline.texture import analyze_fabric_texture
from ml_pipeline.trainer import build_model


def _make_woven_image(width=256, height=256, base=(180, 165, 145), stripe_step=8) -> Image.Image:
    arr = np.full((height, width, 3), base, dtype=np.uint8)
    arr[::stripe_step, :, :] = np.clip(np.array(base) - 35, 0, 255)
    arr[:, ::stripe_step, :] = np.clip(np.array(base) - 25, 0, 255)
    return Image.fromarray(arr, mode="RGB")


def _pil_to_bytes_file(img: Image.Image, fmt="JPEG", name="sample.jpg"):
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    buf.name = name
    return buf


def test_validate_uploaded_image_rejects_bad_inputs():
    bad_ext = io.BytesIO(b"not an image")
    bad_ext.name = "notes.txt"
    with pytest.raises(ValueError, match="Unsupported file extension"):
        validate_uploaded_image(bad_ext)

    corrupt = io.BytesIO(b"corrupted jpeg bytes")
    corrupt.name = "broken.jpg"
    with pytest.raises(ValueError, match="Invalid or corrupted"):
        validate_uploaded_image(corrupt)

    tiny = _pil_to_bytes_file(_make_woven_image(32, 32), name="tiny.jpg")
    with pytest.raises(ValueError, match="too small"):
        validate_uploaded_image(tiny)


def test_preprocessing_and_quality_assessment():
    woven = _make_woven_image(300, 300)
    validated = validate_uploaded_image(_pil_to_bytes_file(woven, fmt="PNG", name="weave.png"))
    assert validated.width == 300 and validated.height == 300
    assert validated.image_format == "PNG"

    q = assess_image_quality(validated.rgb_array)
    assert q.is_valid_fabric_candidate is True
    assert q.quality_score > 50.0

    blank = np.full((256, 256, 3), 240, dtype=np.uint8)
    q_blank = assess_image_quality(blank)
    assert q_blank.is_valid_fabric_candidate is False

    uint8_img, float_img = preprocess_fabric_image(validated.rgb_array, target_size=224)
    assert uint8_img.shape == (224, 224, 3)
    assert uint8_img.dtype == np.uint8
    assert float_img.shape == (224, 224, 3)
    assert float_img.dtype == np.float32

    model_arr = preprocess_for_model(validated.rgb_array, architecture="mobilenetv2", target_size=224)
    assert model_arr.shape == (224, 224, 3)


def test_texture_analysis_and_comparison():
    img_a = np.asarray(_make_woven_image(256, 256, base=(190, 175, 155), stripe_step=8), dtype=np.uint8)
    img_b = np.asarray(_make_woven_image(256, 256, base=(45, 72, 118), stripe_step=12), dtype=np.uint8)

    tex_a = analyze_fabric_texture(img_a)
    tex_b = analyze_fabric_texture(img_b)

    assert tex_a.glcm_contrast >= 0.0
    assert 0.0 <= tex_a.glcm_homogeneity <= 1.0
    assert 0.0 <= tex_a.surface_regularity_score <= 100.0
    assert tex_a.edge_preview_rgb.shape == (256, 256, 3)
    assert tex_a.lbp_preview_rgb.shape == (256, 256, 3)
    assert len(tex_a.color_distribution["palette"]) == 5
    assert any("do not verify chemical fiber composition" in o for o in tex_a.observations)

    sim_same = compare_fabric_representations(
        emb_a=[0.6, 0.8],
        emb_b=[0.6, 0.8],
        texture_vec_a=tex_a.feature_vector,
        texture_vec_b=tex_a.feature_vector,
        color_dist_a=tex_a.color_distribution,
        color_dist_b=tex_a.color_distribution,
        label_a="cotton",
        label_b="cotton",
    )
    assert sim_same.overall_similarity_score >= 0.99

    sim_diff = compare_fabric_representations(
        emb_a=[1.0, 0.0],
        emb_b=[0.0, 1.0],
        texture_vec_a=tex_a.feature_vector,
        texture_vec_b=tex_b.feature_vector,
        color_dist_a=tex_a.color_distribution,
        color_dist_b=tex_b.color_distribution,
        label_a="cotton",
        label_b="denim",
    )
    assert sim_diff.overall_similarity_score < sim_same.overall_similarity_score


def test_dataset_validation_and_cnn_inference(tmp_path: Path):
    # Invalid empty path
    res_missing = inspect_dataset_directory(tmp_path / "missing")
    assert res_missing["status"] == "invalid"

    # Build a small CNN model artifact and test model loading + inference + top-3 output
    model = build_model("custom_cnn", num_classes=4, input_size=128)
    model_path = tmp_path / "test_cnn.keras"
    classes_path = tmp_path / "test_cnn_classes.json"
    model.save(model_path)
    classes_path.write_text(
        json.dumps(
            {
                "version_tag": "test-cnn-v1",
                "architecture": "custom_cnn",
                "input_size": 128,
                "class_names": ["cotton", "denim", "silk", "wool"],
            }
        ),
        encoding="utf-8",
    )

    clear_model_cache()
    rgb = np.asarray(_make_woven_image(200, 200), dtype=np.uint8)
    out = predict_fabric_image(
        rgb,
        model_file_path=model_path,
        class_indices_path=classes_path,
        confidence_threshold=0.42,
    )
    assert out.predicted_label in {"cotton", "denim", "silk", "wool"}
    assert len(out.top_predictions) == 3
    assert abs(sum(out.all_probabilities.values()) - 1.0) < 1e-3
    assert len(out.embedding_vector) == 128
    assert out.processing_time_ms > 0

    # Blank uniform image must be flagged as uncertain/invalid
    blank = np.full((200, 200, 3), 245, dtype=np.uint8)
    out_blank = predict_fabric_image(
        blank,
        model_file_path=model_path,
        class_indices_path=classes_path,
    )
    assert out_blank.is_uncertain_or_invalid is True
    assert out_blank.warning_message != ""
