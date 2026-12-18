# Dataset Curation & Anti-Leakage Guide

## Required Directory Layout

```text
dataset/
  train/<class_slug>/
  validation/<class_slug>/
  test/<class_slug>/
```

Supported formats: `.jpg`, `.jpeg`, `.png`, `.webp`.

## Preventing Data Leakage

1. **Sample & Session Separation**: Paired shots (`_c1` / `_c2`) or images captured from the same physical swatch/session must remain in a single split (`train`, `validation`, or `test`) and never span across splits.
2. **Minimum Thresholds**: `MIN_DATASET_IMAGES_PER_CLASS` defaults to 10 training images and at least 2 validation/test images per class.
3. **Class Imbalance Checks**: `ml_pipeline.dataset_utils.inspect_dataset_directory` flags class ratios exceeding `2.0x` and verifies file readability before training is permitted.
4. **Category Synchronization**: `FabricCategory.is_supported_by_model` is updated automatically from the active `ModelVersion.class_names` so unsupported materials are never falsely advertised as trainable/active.
