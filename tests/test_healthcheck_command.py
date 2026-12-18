import io
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_healthcheck_command_runs_cleanly():
    out = io.StringIO()
    call_command("texvision_healthcheck", stdout=out)
    text = out.getvalue()
    assert "Database connection: OK" in text
