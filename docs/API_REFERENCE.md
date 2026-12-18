# TexVision API Reference

All API endpoints require an authenticated Django session unless noted otherwise.

## 1. Classify Fabric Image
- **Endpoint**: `POST /classify/api/predict/`
- **Parser**: `multipart/form-data`
- **Field**: `fabric_image` (`.jpg`, `.jpeg`, `.png`, `.webp`, max 10 MB)
- **Response (`201 Created`)**:
  ```json
  {
    "id": 1,
    "predicted_label": "denim",
    "confidence_score": 0.9124,
    "confidence_percent": 91.24,
    "is_uncertain_or_invalid": false,
    "warning_message": "",
    "processing_time_ms": 142.5,
    "model_version": "v2.0-mobilenetv2",
    "top_predictions": [
      {"rank": 1, "label": "denim", "confidence": 0.9124, "confidence_percent": 91.24}
    ],
    "quality_score": 95.0,
    "quality_notes": ["Good exposure, focus sharpness, and textile surface detail."],
    "created_at": "2026-12-18T04:00:00Z"
  }
  ```

## 2. Classification History List
- **Endpoint**: `GET /classify/api/history/`
- **Description**: Returns paginated classification records owned by the current user (or all records for admins). Supports `?category=` and `?q=` query parameters.

## 3. Dashboard Summary
- **Endpoint**: `GET /overview/api/summary/`
- **Description**: Returns live aggregate counts, average confidence, and category breakdown from database records.

## 4. Texture Telemetry Detail
- **Endpoint**: `GET /texture-lab/api/<id>/`
- **Description**: Returns GLCM, LBP, edge density, dominant orientation, FFT regularity, color palette, and visual observations for an authorized `TextureAnalysis` record.

## 5. Training Run Status
- **Endpoint**: `GET /models/runs/<id>/status/`
- **Description**: Returns live epoch progress, loss/accuracy history, and logs for background CNN training runs.
