from django.contrib.auth.models import User
from django.test import TestCase
from reports.models import ClassificationReport


class ReportModelTests(TestCase):
    def test_report_str(self):
        u = User.objects.create_user(username="rep_u", password="Password!23")
        rep = ClassificationReport.objects.create(
            user=u,
            report_type=ClassificationReport.TYPE_AGGREGATE,
            report_format=ClassificationReport.FORMAT_CSV,
            title="Weekly Audit",
            file="reports/audit.csv",
            record_count=5,
        )
        self.assertIn("[CSV]", str(rep))
