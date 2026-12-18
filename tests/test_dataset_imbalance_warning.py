from pathlib import Path
from PIL import Image
from ml_pipeline.dataset_utils import inspect_dataset_directory


def test_dataset_inspector_flags_class_imbalance(tmp_path: Path):
    for cls, n_train in [("cotton", 12), ("silk", 4)]:
        for split, count in [("train", n_train), ("validation", 2), ("test", 2)]:
            d = tmp_path / split / cls
            d.mkdir(parents=True, exist_ok=True)
            for i in range(count):
                Image.new("RGB", (64, 64), (100, 100, 100)).save(d / f"{i}.jpg")
    info = inspect_dataset_directory(tmp_path, min_images_per_class_train=4)
    assert info["status"] == "ready"
    assert any("imbalance" in w.lower() for w in info["warnings"])
