import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.test import RequestFactory
from core.context_processors import texvision_context


@pytest.mark.django_db
def test_context_processor_anonymous_and_authenticated():
    rf = RequestFactory()
    req_anon = rf.get("/")
    req_anon.user = AnonymousUser()
    ctx_anon = texvision_context(req_anon)
    assert ctx_anon["user_is_admin"] is False
    assert ctx_anon["recent_notifications"] == []

    user = User.objects.create_user(username="ctx_u", password="Password!23")
    req_auth = rf.get("/")
    req_auth.user = user
    ctx_auth = texvision_context(req_auth)
    assert "supported_fabric_count" in ctx_auth
