import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from reports.models import ClassificationReport


@pytest.mark.django_db
def test_empty_aggregate_csv_report_has_header(client, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    user = User.objects.create_user(username="csv_u", password="Password!23")
    client.force_login(user)
    client.post(reverse("reports:generate"), {"report_type": "aggregate", "report_format": "csv"})
    rep = ClassificationReport.objects.get(report_format="csv")
    dl = client.get(reverse("reports:download", args=[rep.pk]))
    assert b"Predicted Category" in b"".join(dl.streaming_content)
