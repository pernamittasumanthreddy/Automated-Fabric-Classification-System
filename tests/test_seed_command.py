import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from fabric_library.models import FabricCategory


@pytest.mark.django_db
def test_seed_texvision_command_creates_catalog_and_demo_users():
    call_command("seed_texvision", "--with-demo-users")
    assert FabricCategory.objects.count() == 10
    assert User.objects.filter(username="admin").exists()
    assert User.objects.filter(username="analyst").exists()
