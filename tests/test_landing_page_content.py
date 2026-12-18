import pytest
from django.urls import reverse
from fabric_library.management.commands.seed_texvision import FABRIC_CATALOG
from fabric_library.models import FabricCategory


@pytest.mark.django_db
def test_landing_page_renders_all_required_sections(client):
    for item in FABRIC_CATALOG[:3]:
        FabricCategory.objects.create(**item)
    resp = client.get(reverse("core:landing"))
    assert resp.status_code == 200
    for phrase in (
        b"Every Fabric Has a Signature",
        b"Know Your Fabric.",
        b"Explore TexVision",
        b"Try Fabric Classification",
        b"Supported Fabric Categories",
    ):
        assert phrase in resp.content
