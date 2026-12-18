"""
Dataset inspection, validation, and split statistics utilities.
Enforces proper train/validation/test structure before CNN training is permitted.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
REQUIRED_SPLITS = ("train", "validation", "test")


def inspect_dataset_directory(
    root_path: str | Path,
    *,
    min_images_per_class_train: int = 10,
    min_images_per_class_eval: int = 2,
    verify_images: bool = False,
) -> dict[str, Any]:
    """
    Inspect a dataset root expecting train/, validation/, test/ class subdirectories.
    Returns structured validation status, class counts, imbalance warnings, and errors.
    """
    root = Path(root_path)
    errors: list[str] = []
    warnings: list[str] = []
    distribution: dict[str, dict[str, int]] = {}
    split_totals = {s: 0 for s in REQUIRED_SPLITS}
    corrupted_files: list[str] = []

    if not root.exists() or not root.is_dir():
        return {
            "status": "invalid",
            "total_images": 0,
            "split_totals": split_totals,
            "class_names": [],
            "class_distribution": {},
            "warnings": [],
            "errors": [f"Dataset directory does not exist: {root}"],
            "corrupted_files": [],
        }

    split_classes: dict[str, set[str]] = {}
    for split in REQUIRED_SPLITS:
        split_dir = root / split
        if not split_dir.exists() or not split_dir.is_dir():
            errors.append(f"Missing required split directory: '{split}/'")
            split_classes[split] = set()
            continue

        classes = {d.name for d in split_dir.iterdir() if d.is_dir() and not d.name.startswith(".")}
        split_classes[split] = classes
        if not classes:
            errors.append(f"No class folders found inside '{split}/'.")

    all_classes = sorted(set().union(*split_classes.values()))
    if len(all_classes) < 2:
        errors.append("At least 2 fabric classes are required for classification training.")

    for split in REQUIRED_SPLITS:
        if split_classes.get(split) and set(all_classes) != split_classes[split]:
            missing = sorted(set(all_classes) - split_classes[split])
            if missing:
                errors.append(f"Split '{split}/' is missing class folders: {', '.join(missing)}.")

    for cls in all_classes:
        distribution[cls] = {}
        for split in REQUIRED_SPLITS:
            cls_dir = root / split / cls
            if not cls_dir.exists():
                distribution[cls][split] = 0
                continue
            valid_count = 0
            for f in cls_dir.iterdir():
                if not f.is_file() or f.suffix.lower() not in IMAGE_EXTS:
                    continue
                if verify_images:
                    try:
                        with Image.open(f) as im:
                            im.verify()
                        valid_count += 1
                    except Exception:
                        corrupted_files.append(str(f))
                else:
                    valid_count += 1
            distribution[cls][split] = valid_count
            split_totals[split] += valid_count

    total_images = sum(split_totals.values())

    # Check sufficiency and class imbalance
    insufficient = False
    train_counts = [distribution[c].get("train", 0) for c in all_classes] if all_classes else []
    for cls in all_classes:
        tr = distribution[cls].get("train", 0)
        va = distribution[cls].get("validation", 0)
        te = distribution[cls].get("test", 0)
        if tr < min_images_per_class_train:
            insufficient = True
            warnings.append(f"Class '{cls}' has only {tr} training images (minimum recommended: {min_images_per_class_train}).")
        if va < min_images_per_class_eval or te < min_images_per_class_eval:
            insufficient = True
            warnings.append(f"Class '{cls}' has too few validation ({va}) or test ({te}) images (minimum: {min_images_per_class_eval}).")

    if train_counts and min(train_counts) > 0:
        ratio = max(train_counts) / min(train_counts)
        if ratio > 2.0:
            warnings.append(
                f"Class imbalance detected in train split (max/min ratio = {ratio:.2f}x). Consider balancing samples."
            )

    if corrupted_files:
        warnings.append(f"Detected {len(corrupted_files)} unreadable/corrupted image files.")

    if errors:
        status = "invalid"
    elif insufficient or total_images == 0:
        status = "insufficient"
    else:
        status = "ready"

    return {
        "status": status,
        "total_images": total_images,
        "split_totals": split_totals,
        "class_names": all_classes,
        "class_distribution": distribution,
        "warnings": warnings,
        "errors": errors,
        "corrupted_files": corrupted_files,
    }
