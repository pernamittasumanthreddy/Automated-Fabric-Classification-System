import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from reports.models import ClassificationReport


@pytest.mark.django_db
def test_aggregate_pdf_starts_with_pdf_header(client, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    user = User.objects.create_user(username="pdf_u", password="Password!23")
    client.force_login(user)
    client.post(reverse("reports:generate"), {"report_type": "aggregate", "report_format": "pdf"})
    rep = ClassificationReport.objects.get(report_format="pdf")
    dl = client.get(reverse("reports:download", args=[rep.pk]))
    assert b"".join(dl.streaming_content).startswith(b"%PDF-")
