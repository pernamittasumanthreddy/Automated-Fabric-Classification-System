import json
import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from accounts.models import UserProfile
from datasets.models import FabricDataset
from model_management.models import ModelVersion


@pytest.mark.django_db
def test_dataset_and_model_management_guards(client, tmp_path):
    admin = User.objects.create_user(username="ds_admin", password="Password!23")
    admin.profile.role = UserProfile.ROLE_ADMIN
    admin.profile.save()

    analyst = User.objects.create_user(username="ds_analyst", password="Password!23")

    bad_dir = tmp_path / "empty_ds"
    bad_dir.mkdir()
    ds = FabricDataset.objects.create(
        name="Incomplete Dataset",
        slug="incomplete-dataset",
        root_path=str(bad_dir),
        status=FabricDataset.STATUS_INVALID,
    )

    # Analyst cannot trigger training
    client.force_login(analyst)
    r_denied = client.post(
        reverse("model_management:start_training"),
        {"dataset_id": ds.pk, "architecture": "mobilenetv2", "epochs": 2},
    )
    assert r_denied.status_code == 302
    assert ModelVersion.objects.count() == 0

    # Admin rescan marks invalid dataset cleanly and blocks training
    client.force_login(admin)
    r_rescan = client.post(reverse("datasets:rescan", args=[ds.pk]))
    assert r_rescan.status_code == 302
    ds.refresh_from_db()
    assert ds.status == FabricDataset.STATUS_INVALID
    assert not ds.is_trainable

    r_train = client.post(
        reverse("model_management:start_training"),
        {"dataset_id": ds.pk, "architecture": "mobilenetv2", "epochs": 2},
    )
    assert r_train.status_code == 302
    assert ModelVersion.objects.count() == 0

    # Model activation switches active flag safely
    m_path = tmp_path / "m1.keras"
    c_path = tmp_path / "m1.json"
    m_path.write_bytes(b"placeholder")
    c_path.write_text(json.dumps({"class_names": ["cotton", "denim"]}), encoding="utf-8")
    mv = ModelVersion.objects.create(
        name="Model A",
        version_tag="m1-v1",
        architecture=ModelVersion.ARCH_MOBILENETV2,
        model_file_path=str(m_path),
        class_indices_path=str(c_path),
        class_names=["cotton", "denim"],
        is_active=False,
    )
    r_act = client.post(reverse("model_management:activate", args=[mv.pk]))
    assert r_act.status_code == 302
    mv.refresh_from_db()
    assert mv.is_active is True
