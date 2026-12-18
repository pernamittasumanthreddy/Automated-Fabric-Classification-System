import pytest
from django.contrib.auth.models import User
from django.urls import reverse


@pytest.mark.django_db
def test_protected_media_rejects_missing_and_traversal(client):
    user = User.objects.create_user(username="sec_u", password="Password!23")
    client.force_login(user)
    resp = client.get(reverse("protected_media", args=["../texvision/settings.py"]))
    assert resp.status_code == 404
