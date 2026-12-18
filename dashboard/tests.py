from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class DashboardAccessTests(TestCase):
    def test_overview_renders_empty_state(self):
        u = User.objects.create_user(username="dash_u", password="Password!23")
        self.client.force_login(u)
        resp = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Classification Analytics Overview")
