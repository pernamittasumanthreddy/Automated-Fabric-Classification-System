# TexVision Testing Guide

## Test Suites

- `tests/test_ml_pipeline.py`: Unit tests for image validation, quality assessment, CLAHE preprocessing, GLCM/LBP texture extraction, multi-modal similarity comparison, and Keras CNN inference/uncertainty checks.
- `tests/test_webapp.py`: End-to-end Django and DRF workflows covering auth, classification upload, protected media, reports (PDF/XLSX/CSV), and category-mapping guard.
- `tests/test_accounts_and_auth.py`: Duplicate email validation, profile edits, and password updates.
- `tests/test_fabric_library.py`: Library search/filtering and active-model category synchronization.
- `tests/test_datasets_and_models.py`: Dataset validation guards and model activation permissions.
- `tests/test_texture_and_comparison_views.py`: Texture Lab JSON API and cross-user 403 isolation.
- `tests/test_reports_and_admin.py`: Single-swatch PDF export, history/dashboard JSON APIs, and admin role management.
- `tests/test_api_error_handling.py`: Invalid API payloads, missing upload fields, and bad image rejections.
- `tests/test_history_filters.py`: Search queries, category/date filtering, pagination, and record deletion.

## Running Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```
