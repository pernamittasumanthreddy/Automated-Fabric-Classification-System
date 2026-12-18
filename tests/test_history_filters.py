import io
import numpy as np
from PIL import Image
import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from classification.models import ClassificationResult, FabricImage
from model_management.models import ModelVersion


def _make_img(name):
    arr = np.full((96, 96, 3), (140, 130, 120), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr, mode="RGB").save(buf, format="JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


@pytest.mark.django_db
def test_history_filtering_and_deletion(client, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

    user = User.objects.create_user(username="hist_user", password="Password!23")
    mv = ModelVersion.objects.create(
        name="Hist Model",
        version_tag="hist-v1",
        architecture=ModelVersion.ARCH_MOBILENETV2,
        model_file_path="ml_models/x.keras",
        class_indices_path="ml_models/x.json",
        class_names=["cotton", "silk"],
        is_active=True,
    )
    for idx, (fname, lbl) in enumerate([("alpha_cotton.jpg", "cotton"), ("beta_silk.jpg", "silk")], start=1):
        fi = FabricImage.objects.create(
            uploaded_by=user,
            image=_make_img(fname),
            original_filename=fname,
            width=96,
            height=96,
            image_format="JPEG",
        )
        ClassificationResult.objects.create(
            fabric_image=fi,
            user=user,
            model_version=mv,
            predicted_label=lbl,
            confidence_score=0.85,
        )

    client.force_login(user)
    r_filter = client.get(reverse("classification:history"), {"category": "silk"})
    assert r_filter.status_code == 200
    assert b"beta_silk.jpg" in r_filter.content
    assert b"alpha_cotton.jpg" not in r_filter.content

    first_res = ClassificationResult.objects.get(predicted_label="cotton")
    r_del = client.post(reverse("classification:delete", args=[first_res.pk]))
    assert r_del.status_code == 302
    assert ClassificationResult.objects.count() == 1
