import pytest
from django.contrib.auth.models import User
from core.models import ActivityLog


@pytest.mark.django_db
def test_activity_log_system_str():
    log = ActivityLog.objects.create(action="boot", category="admin", description="System boot")
    assert "system" in str(log)
    u = User.objects.create_user(username="prop_u", password="Password!23")
    log2 = ActivityLog.objects.create(user=u, action="login", category="auth", description="Signed in")
    assert "prop_u" in str(log2)
