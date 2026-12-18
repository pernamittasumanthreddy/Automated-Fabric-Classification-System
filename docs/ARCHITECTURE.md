# TexVision System Architecture

## Application Layout

TexVision is structured as 11 domain-focused Django applications alongside a decoupled `ml_pipeline/` package:

- `core/`: Audit logging (`ActivityLog`), role/IP utilities, global context processor, landing page, and ownership-verified `protected_media_view`.
- `accounts/`: `UserProfile` (`admin` / `analyst` roles), registration, authentication, and profile management.
- `fabric_library/`: `FabricCategory` reference monographs, search/filtering, and model-support synchronization.
- `datasets/`: `FabricDataset` split inspection (`train/`, `validation/`, `test/`), class-imbalance checks, and ZIP/local imports.
- `model_management/`: `ModelVersion` registry, `ModelTrainingRun` epoch telemetry, background training worker, and `train_texvision` CLI.
- `classification/`: `FabricImage`, `ClassificationResult`, `PredictionDetail`, orchestration service, history archive, and DRF endpoints.
- `texture_analysis/`: `TextureAnalysis` model and Texture Laboratory views (GLCM, LBP, Canny, Sobel orientation, 2D FFT, color palette).
- `comparison/`: `ImageComparison` multi-modal visual similarity module.
- `dashboard/`: Database-backed analytics overview and Chart.js data payloads.
- `reports/`: `ClassificationReport` generator producing PDF (ReportLab), Excel (OpenPyXL), and CSV files.
- `administration/`: Governance console with user management, audit logs, and model category-mapping protection.

## ML Pipeline Decoupling

All computer vision and TensorFlow/Keras operations live under `ml_pipeline/` without importing Django views or HTTP objects, ensuring identical preprocessing between training (`ml_pipeline/trainer.py`) and live inference (`ml_pipeline/inference.py`).

## Protected Media Security

Private uploads (`uploads/fabrics/`, `uploads/preprocessed/`, `uploads/texture*`, `reports/`, `avatars/`) are served exclusively through `/media-secure/<path>` after verifying authentication and record ownership or administrator privileges.
