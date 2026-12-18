import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from accounts.models import UserProfile


@pytest.mark.django_db
def test_analyst_cannot_access_admin_actions(client):
    analyst = User.objects.create_user(username="perm_a", password="Password!23")
    target = User.objects.create_user(username="perm_b", password="Password!23")
    client.force_login(analyst)
    assert client.post(reverse("administration:user_action", args=[target.pk]), {"action": "toggle_role"}).status_code == 403
    assert client.post(reverse("administration:save_category"), {"name": "X", "description": "Y"}).status_code == 403
    target.refresh_from_db()
    assert target.profile.role == UserProfile.ROLE_ANALYST
