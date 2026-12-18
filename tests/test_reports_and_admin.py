import io
import numpy as np
from PIL import Image
import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import UserProfile
from classification.models import ClassificationResult, FabricImage, PredictionDetail
from model_management.models import ModelVersion
from reports.models import ClassificationReport


def _img_file(name="sample.jpg"):
    arr = np.full((128, 128, 3), (170, 160, 145), dtype=np.uint8)
    arr[::8, :, :] = 90
    buf = io.BytesIO()
    Image.fromarray(arr, mode="RGB").save(buf, format="JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


@pytest.mark.django_db
def test_single_report_dashboard_api_and_admin_user_actions(client, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

    admin = User.objects.create_user(username="rep_admin", password="Password!23")
    admin.profile.role = UserProfile.ROLE_ADMIN
    admin.profile.save()

    analyst = User.objects.create_user(username="rep_analyst", password="Password!23")
    mv = ModelVersion.objects.create(
        name="Report Test Model",
        version_tag="rep-v1",
        architecture=ModelVersion.ARCH_MOBILENETV2,
        model_file_path="ml_models/none.keras",
        class_indices_path="ml_models/none.json",
        class_names=["cotton", "denim"],
        is_active=True,
    )
    fi = FabricImage.objects.create(
        uploaded_by=analyst,
        image=_img_file(),
        original_filename="sample.jpg",
        width=128,
        height=128,
        image_format="JPEG",
        quality_score=88.0,
    )
    res = ClassificationResult.objects.create(
        fabric_image=fi,
        user=analyst,
        model_version=mv,
        predicted_label="cotton",
        confidence_score=0.91,
        processing_time_ms=42.0,
    )
    PredictionDetail.objects.create(classification=res, rank=1, label="cotton", confidence=0.91)

    client.force_login(analyst)
    # Single-swatch PDF report
    r_single = client.post(
        reverse("reports:generate"),
        {"report_type": "single", "report_format": "pdf", "classification_id": res.pk},
    )
    assert r_single.status_code == 302
    assert ClassificationReport.objects.filter(report_type="single", report_format="pdf").exists()

    # History API & Dashboard Summary API
    hist_api = client.get(reverse("classification:api_history"))
    assert hist_api.status_code == 200
    assert hist_api.json()["count"] == 1

    dash_api = client.get(reverse("dashboard:api_summary"))
    assert dash_api.status_code == 200
    assert dash_api.json()["total_classified"] == 1

    # Admin role toggle & healthcheck command
    client.force_login(admin)
    r_role = client.post(reverse("administration:user_action", args=[analyst.pk]), {"action": "toggle_role"})
    assert r_role.status_code == 302
    analyst.refresh_from_db()
    assert analyst.profile.role == UserProfile.ROLE_ADMIN
