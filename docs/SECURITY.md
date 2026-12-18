# TexVision Security Architecture

## Access Control & Role Separation
- Private dashboard, classification, texture laboratory, comparison, library, history, and report views require `@login_required` (`LOGIN_URL = "accounts:login"`).
- Administrative routes (`administration/`, dataset import/rescan, model training/activation) verify `core.utils.is_admin_user(user)` and return `HTTP 403` or redirect unauthorized analysts.
- Users may only view, export, or delete their own `ClassificationResult`, `TextureAnalysis`, `ImageComparison`, and `ClassificationReport` records unless granted administrator permissions.

## Protected Media Storage
- `MEDIA_URL` maps to `core.views.protected_media_view` (`/media-secure/<path>`).
- File paths are resolved and verified against `MEDIA_ROOT` to prevent path traversal.
- Ownership is checked against `FabricImage`, `TextureAnalysis`, `ClassificationReport`, and `UserProfile.avatar` before streaming bytes.

## Upload Validation
- Only `.jpg`, `.jpeg`, `.png`, and `.webp` extensions and verified `JPEG`/`PNG`/`WEBP` Pillow image headers are accepted.
- Maximum upload size is capped at `MAX_UPLOAD_SIZE_MB` (10 MB) and minimum image dimension at `64x64`.
- ZIP dataset imports sanitize archive paths to block zip-slip directory traversal.
