import io
import openpyxl
import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from reports.models import ClassificationReport


@pytest.mark.django_db
def test_aggregate_xlsx_contains_summary_sheet(client, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    user = User.objects.create_user(username="xls_u", password="Password!23")
    client.force_login(user)
    client.post(reverse("reports:generate"), {"report_type": "aggregate", "report_format": "xlsx"})
    rep = ClassificationReport.objects.get(report_format="xlsx")
    dl = client.get(reverse("reports:download", args=[rep.pk]))
    wb = openpyxl.load_workbook(io.BytesIO(b"".join(dl.streaming_content)))
    assert set(wb.sheetnames) == {"Classifications", "Category Summary"}
