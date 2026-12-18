import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from fabric_library.management.commands.seed_texvision import FABRIC_CATALOG, sync_supported_categories
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


@pytest.mark.django_db
def test_fabric_library_search_filter_and_sync(client):
    for item in FABRIC_CATALOG:
        FabricCategory.objects.create(**item)

    user = User.objects.create_user(username="lib_user", password="Password!23")
    ModelVersion.objects.create(
        name="Sync Test Model",
        version_tag="sync-v1",
        architecture=ModelVersion.ARCH_MOBILENETV2,
        model_file_path="ml_models/missing.keras",
        class_indices_path="ml_models/missing.json",
        class_names=["cotton", "denim"],
        is_active=True,
    )
    sync_supported_categories()

    assert FabricCategory.objects.filter(is_supported_by_model=True).count() == 2
    assert FabricCategory.objects.get(slug="cotton").is_supported_by_model is True
    assert FabricCategory.objects.get(slug="silk").is_supported_by_model is False

    client.force_login(user)
    resp_all = client.get(reverse("fabric_library:list"))
    assert resp_all.status_code == 200
    assert b"Cotton" in resp_all.content

    resp_supported = client.get(reverse("fabric_library:list"), {"support": "supported"})
    assert b"Cotton" in resp_supported.content
    assert b"Leather" not in resp_supported.content

    resp_detail = client.get(reverse("fabric_library:detail", args=["denim"]))
    assert resp_detail.status_code == 200
    assert b"3x1 or 2x1 Warp-Faced Twill" in resp_detail.content
