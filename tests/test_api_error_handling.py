import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from model_management.models import ModelVersion


@pytest.mark.django_db
def test_api_requires_auth_and_handles_invalid_uploads(client):
    # Unauthenticated API access is denied
    resp_unauth = client.post(reverse("classification:api_predict"))
    assert resp_unauth.status_code in (401, 403)

    resp_hist_unauth = client.get(reverse("classification:api_history"))
    assert resp_hist_unauth.status_code in (401, 403)

    user = User.objects.create_user(username="api_tester", password="Password!23")
    client.force_login(user)

    # Missing file field returns 400
    resp_missing = client.post(reverse("classification:api_predict"), {})
    assert resp_missing.status_code == 400
    assert "error" in resp_missing.json()

    # No active model returns 503
    bad_file = SimpleUploadedFile("swatch.jpg", b"fake", content_type="image/jpeg")
    resp_no_model = client.post(reverse("classification:api_predict"), {"fabric_image": bad_file})
    assert resp_no_model.status_code == 503

    # With active model, invalid image file returns 400
    ModelVersion.objects.create(
        name="Dummy",
        version_tag="err-v1",
        architecture=ModelVersion.ARCH_CUSTOM_CNN,
        model_file_path="ml_models/missing.keras",
        class_indices_path="ml_models/missing.json",
        class_names=["cotton", "denim"],
        is_active=True,
    )
    txt_file = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")
    resp_bad_ext = client.post(reverse("classification:api_predict"), {"fabric_image": txt_file})
    assert resp_bad_ext.status_code == 400
    assert "Unsupported file extension" in resp_bad_ext.json()["error"]
