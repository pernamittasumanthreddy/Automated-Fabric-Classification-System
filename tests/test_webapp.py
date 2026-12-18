import io
import json
from pathlib import Path

import numpy as np
import openpyxl
from PIL import Image
import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import UserProfile
from classification.models import ClassificationResult
from datasets.models import FabricDataset
from fabric_library.management.commands.seed_texvision import FABRIC_CATALOG, sync_supported_categories
from fabric_library.models import FabricCategory
from ml_pipeline.inference import clear_model_cache
from ml_pipeline.trainer import build_model
from model_management.models import ModelVersion
from reports.models import ClassificationReport


def _make_uploaded_swatch(name="swatch.jpg", base=(150, 130, 110), step=8):
    arr = np.full((224, 224, 3), base, dtype=np.uint8)
    arr[::step, :, :] = np.clip(np.array(base) - 40, 0, 255)
    arr[:, ::step, :] = np.clip(np.array(base) - 30, 0, 255)
    img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


@pytest.fixture
def texvision_env(db, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.ML_MODELS_DIR = tmp_path / "ml_models"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    settings.ML_MODELS_DIR.mkdir(parents=True, exist_ok=True)

    for item in FABRIC_CATALOG[:5]:
        FabricCategory.objects.create(**{k: v for k, v in item.items()})

    admin = User.objects.create_user(username="admin_test", email="admin@test.local", password="StrongPassword!1")
    admin.profile.role = UserProfile.ROLE_ADMIN
    admin.profile.save()

    analyst_a = User.objects.create_user(username="analyst_a", email="a@test.local", password="StrongPassword!1")
    analyst_b = User.objects.create_user(username="analyst_b", email="b@test.local", password="StrongPassword!1")

    model = build_model("custom_cnn", num_classes=4, input_size=128)
    model_path = settings.ML_MODELS_DIR / "test_v1.keras"
    classes_path = settings.ML_MODELS_DIR / "test_v1_classes.json"
    model.save(model_path)
    classes_path.write_text(
        json.dumps(
            {
                "version_tag": "test-v1",
                "architecture": "custom_cnn",
                "input_size": 128,
                "class_names": ["cotton", "denim", "silk", "wool"],
            }
        ),
        encoding="utf-8",
    )
    clear_model_cache()

    mv = ModelVersion.objects.create(
        name="Test CNN",
        version_tag="test-v1",
        architecture=ModelVersion.ARCH_CUSTOM_CNN,
        model_file_path=str(model_path),
        class_indices_path=str(classes_path),
        class_names=["cotton", "denim", "silk", "wool"],
        input_size=128,
        is_active=True,
        test_accuracy=0.88,
        test_precision=0.87,
        test_recall=0.88,
        test_f1=0.87,
        confusion_matrix=[[3, 0, 0, 0], [0, 3, 0, 0], [0, 0, 3, 0], [0, 0, 0, 3]],
        created_by=admin,
    )
    sync_supported_categories()

    return {"admin": admin, "analyst_a": analyst_a, "analyst_b": analyst_b, "model": mv}


@pytest.mark.django_db
def test_auth_and_private_route_protection(client, texvision_env):
    # Public landing page accessible
    resp = client.get(reverse("core:landing"))
    assert resp.status_code == 200
    assert b"Know Your Fabric" in resp.content

    # Private routes redirect anonymous users
    for url_name in ("dashboard:overview", "classification:classify", "texture_analysis:lab", "reports:hub"):
        r = client.get(reverse(url_name))
        assert r.status_code == 302
        assert "/accounts/login/" in r.url

    # Registration creates analyst account
    reg = client.post(
        reverse("accounts:register"),
        {
            "username": "new_analyst",
            "first_name": "Sara",
            "last_name": "Chen",
            "email": "sara@test.local",
            "organization": "LoomWorks",
            "job_title": "Inspector",
            "password1": "TextileLab!2026",
            "password2": "TextileLab!2026",
        },
    )
    assert reg.status_code == 302
    created = User.objects.get(username="new_analyst")
    assert created.profile.role == UserProfile.ROLE_ANALYST


@pytest.mark.django_db
def test_end_to_end_classification_permissions_history_reports_dashboard(client, texvision_env):
    analyst_a = texvision_env["analyst_a"]
    analyst_b = texvision_env["analyst_b"]
    admin = texvision_env["admin"]

    client.force_login(analyst_a)

    # Invalid file upload rejected cleanly
    bad_file = SimpleUploadedFile("bad.txt", b"hello", content_type="text/plain")
    bad_resp = client.post(reverse("classification:classify"), {"fabric_image": bad_file})
    assert bad_resp.status_code == 200
    assert ClassificationResult.objects.count() == 0

    # Valid upload triggers real CNN inference, DB storage, and redirects to detail
    swatch1 = _make_uploaded_swatch("cotton_lot_01.jpg", base=(195, 185, 170), step=6)
    ok_resp = client.post(reverse("classification:classify"), {"fabric_image": swatch1})
    assert ok_resp.status_code == 302
    assert ClassificationResult.objects.count() == 1
    res = ClassificationResult.objects.first()
    assert res.top_predictions.count() == 3
    assert res.model_version.version_tag == "test-v1"
    assert res.fabric_image.preprocessed_image.name

    # Protected media allows owner, forbids other analyst
    media_resp_a = client.get(reverse("protected_media", args=[res.fabric_image.image.name]))
    assert media_resp_a.status_code == 200

    # Second swatch via DRF API
    swatch2 = _make_uploaded_swatch("denim_lot_02.jpg", base=(45, 70, 120), step=10)
    api_resp = client.post(reverse("classification:api_predict"), {"fabric_image": swatch2})
    assert api_resp.status_code == 201
    api_data = api_resp.json()
    assert len(api_data["top_predictions"]) == 3

    # Texture laboratory run
    tex_resp = client.post(reverse("texture_analysis:lab"), {"fabric_image_id": res.fabric_image.pk})
    assert tex_resp.status_code == 302

    # Fabric comparison run
    res2 = ClassificationResult.objects.order_by("-created_at").first()
    cmp_resp = client.post(
        reverse("comparison:compare"),
        {"image_a_id": res.fabric_image.pk, "image_b_id": res2.fabric_image.pk},
    )
    assert cmp_resp.status_code == 302

    # Dashboard renders live DB counts and filters
    dash_resp = client.get(reverse("dashboard:overview"))
    assert dash_resp.status_code == 200
    assert b"Classification Analytics Overview" in dash_resp.content

    # History search & filter
    hist_resp = client.get(reverse("classification:history"), {"q": "cotton_lot_01"})
    assert hist_resp.status_code == 200
    assert b"cotton_lot_01.jpg" in hist_resp.content

    # Reports: PDF, XLSX, CSV generation
    for fmt in ("pdf", "xlsx", "csv"):
        rep_resp = client.post(
            reverse("reports:generate"),
            {"report_type": "aggregate", "report_format": fmt},
        )
        assert rep_resp.status_code == 302
    assert ClassificationReport.objects.count() == 3

    xlsx_report = ClassificationReport.objects.get(report_format="xlsx")
    dl_xlsx = client.get(reverse("reports:download", args=[xlsx_report.pk]))
    assert dl_xlsx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(b"".join(dl_xlsx.streaming_content)))
    assert "Classifications" in wb.sheetnames

    # Analyst B cannot view Analyst A's classification, media, or admin panel
    client.force_login(analyst_b)
    assert client.get(reverse("classification:detail", args=[res.pk])).status_code == 403
    assert client.get(reverse("protected_media", args=[res.fabric_image.image.name])).status_code == 403
    assert client.get(reverse("reports:download", args=[xlsx_report.pk])).status_code == 403
    assert client.get(reverse("administration:panel")).status_code == 403

    # Admin can access administration panel and cannot silently invalidate model category mapping
    client.force_login(admin)
    assert client.get(reverse("administration:panel")).status_code == 200
    cotton_cat = FabricCategory.objects.get(slug="cotton")
    rename_resp = client.post(
        reverse("administration:save_category"),
        {
            "category_id": cotton_cat.pk,
            "name": "Renamed Cotton X",
            "weave_type": "Plain",
            "fiber_origin": "Cellulosic",
            "description": "Test rename guard",
        },
    )
    assert rename_resp.status_code == 302
    cotton_cat.refresh_from_db()
    assert cotton_cat.slug == "cotton"  # Blocked from invalidating active model mapping!
