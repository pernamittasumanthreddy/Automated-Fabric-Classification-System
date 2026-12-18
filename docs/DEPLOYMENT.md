# TexVision Local & Production Deployment Guide

## Environment Variables

Copy `.env.example` to `.env` and configure:
- `DJANGO_SECRET_KEY`: High-entropy production secret key.
- `DJANGO_DEBUG`: `False` in production.
- `DJANGO_ALLOWED_HOSTS`: Comma-separated hostnames.
- `DB_ENGINE`: `sqlite` (local default) or `postgresql`.
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`.

## PostgreSQL Setup

```sql
CREATE DATABASE texvision;
CREATE USER texvision WITH PASSWORD 'strong-password';
GRANT ALL PRIVILEGES ON DATABASE texvision TO texvision;
```

Then run migrations, static collection, and library seeding:

```powershell
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_texvision
python manage.py texvision_healthcheck
```

## Static & Media Serving

- Static assets (Bootstrap 5, Chart.js, GSAP, fonts, reference swatches) are bundled locally and served via WhiteNoise (`whitenoise.middleware.WhiteNoiseMiddleware`).
- Uploaded swatch images and generated reports are stored under `MEDIA_ROOT` and gated by `core.views.protected_media_view`.
