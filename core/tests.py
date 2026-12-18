from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase
from core.models import ActivityLog
from core.utils import get_client_ip, is_admin_user, log_activity


class CoreUtilsTests(TestCase):
    def test_activity_log_and_admin_check(self):
        user = User.objects.create_user(username="core_u", password="Password!23")
        self.assertFalse(is_admin_user(user))
        user.is_staff = True
        user.save()
        self.assertTrue(is_admin_user(user))

        rf = RequestFactory()
        req = rf.get("/", HTTP_X_FORWARDED_FOR="10.0.0.5, 10.0.0.1")
        self.assertEqual(get_client_ip(req), "10.0.0.5")

        entry = log_activity("unit_test", "Core log test", user=user, category="admin", request=req)
        self.assertEqual(ActivityLog.objects.count(), 1)
        self.assertIn("unit_test", str(entry))
