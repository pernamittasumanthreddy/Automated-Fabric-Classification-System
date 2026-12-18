import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from accounts.models import UserProfile


@pytest.mark.django_db
def test_registration_rejects_duplicate_email(client):
    User.objects.create_user(username="existing", email="dup@texvision.local", password="Password!23")
    resp = client.post(
        reverse("accounts:register"),
        {
            "username": "second_user",
            "first_name": "Alex",
            "last_name": "Lin",
            "email": "DUP@texvision.local",
            "password1": "TextileLab!2026",
            "password2": "TextileLab!2026",
        },
    )
    assert resp.status_code == 200
    assert not User.objects.filter(username="second_user").exists()


@pytest.mark.django_db
def test_profile_update_and_password_change(client):
    user = User.objects.create_user(
        username="inspector1",
        email="inspector1@texvision.local",
        password="OldPassword!2026",
        first_name="Maya",
        last_name="Rao",
    )
    client.force_login(user)

    resp = client.post(
        reverse("accounts:profile"),
        {
            "action": "update_profile",
            "first_name": "Maya",
            "last_name": "Patel",
            "email": "inspector1@texvision.local",
            "organization": "WeaveTech QA",
            "job_title": "Lead Grader",
            "phone": "+1-555-0140",
            "bio": "Woven textile defect and material classification.",
        },
    )
    assert resp.status_code == 302
    user.refresh_from_db()
    assert user.last_name == "Patel"
    assert user.profile.organization == "WeaveTech QA"
    assert user.profile.role == UserProfile.ROLE_ANALYST

    pw_resp = client.post(
        reverse("accounts:profile"),
        {
            "action": "change_password",
            "old_password": "OldPassword!2026",
            "new_password1": "NewPassword!2026",
            "new_password2": "NewPassword!2026",
        },
    )
    assert pw_resp.status_code == 302
    user.refresh_from_db()
    assert user.check_password("NewPassword!2026")
