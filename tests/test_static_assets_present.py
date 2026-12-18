from pathlib import Path
from django.conf import settings


def test_local_bundled_assets_exist():
    static_dir = Path(settings.BASE_DIR) / "static"
    required = [
        "css/texvision.css",
        "css/fonts.css",
        "js/texvision.js",
        "images/hero-textiles.jpg",
        "vendor/bootstrap/bootstrap.min.css",
        "vendor/bootstrap/bootstrap.bundle.min.js",
        "vendor/chartjs/chart.umd.min.js",
        "vendor/gsap/gsap.min.js",
    ]
    for rel in required:
        assert (static_dir / rel).exists(), f"Missing static asset: {rel}"
