# TexVision — Intelligent Fabric Recognition and Classification Platform

> *"Every Fabric Has a Signature."*

TexVision is a production-style textile intelligence web platform built with **Django 6**, **Django REST Framework**, **TensorFlow / Keras (MobileNetV2 & Custom CNN)**, **OpenCV**, **scikit-image**, **Bootstrap 5**, **Chart.js**, and **GSAP**.

## Core Capabilities

- **Editorial Textile UI & Landing Page**: Warm ivory, charcoal, forest green, and terracotta visual system with local bundled assets (Bootstrap 5, Chart.js, GSAP, Bootstrap Icons, typography) and zero external API dependencies.
- **CNN Fabric Classification**: MobileNetV2 transfer learning & Custom 4-block CNN comparison with unified image preprocessing (bilateral denoising + LAB CLAHE + 224×224 normalization), top-3 probabilities, confidence & Shannon-entropy uncertainty warnings, and 128-D feature embeddings.
- **Texture Laboratory**: Computer-vision surface inspection using GLCM (contrast, dissimilarity, homogeneity, energy, correlation), Local Binary Patterns (uniformity, entropy), Canny edge density, Sobel gradient orientation, 2D FFT spectral regularity, and dominant color palettes—presented strictly as visual observations.
- **Side-by-Side Fabric Comparison**: Multi-modal visual similarity combining CNN embedding cosine similarity, texture vector cosine similarity, and HSV histogram similarity.
- **Fabric Knowledge Library**: Curated textile monographs with studio macro swatch photography; dynamically indicates which categories are active in the current trained CNN model vs. catalog-only.
- **Analytics Dashboard & History**: Real-time PostgreSQL/SQLite metrics, date/category filters, 5 Chart.js visualizations, searchable/paginated history, and protected private media serving.
- **Reports & Governance**: On-demand PDF (ReportLab), Excel (OpenPyXL), and CSV reports; dataset validation with imbalance warnings; role-based administration panel with category-mapping protection.

## Local Setup

```powershell
# 1. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Configure environment (optional for PostgreSQL; defaults to SQLite)
Copy-Item .env.example .env

# 3. Apply migrations and seed Fabric Knowledge Library
python manage.py migrate
python manage.py seed_texvision --with-demo-users

# 4. Inspect dataset and train CNN models (MobileNetV2 + Custom CNN comparison)
python manage.py train_texvision --architecture mobilenetv2 --epochs 12 --activate
python manage.py train_texvision --architecture custom_cnn --epochs 12

# 5. Start development server
python manage.py runserver
```

## Dataset Structure

TexVision expects non-overlapping splits under `dataset/`:

```text
dataset/
  train/<class_name>/
  validation/<class_name>/
  test/<class_name>/
```

## Running Automated Tests

```powershell
.\.venv\Scripts\pytest.exe
```

## Disclaimer on Visual & Texture Observations

TexVision provides deep learning visual classification and computer-vision surface metrics from photographic imagery. Visual similarity and texture observations do not constitute laboratory-certified chemical fiber composition testing.
