from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from accounts.models import UserProfile


class AdministrationAccessTests(TestCase):
    def test_only_admin_can_view_panel(self):
        analyst = User.objects.create_user(username="adm_a", password="Password!23")
        admin = User.objects.create_user(username="adm_u", password="Password!23")
        admin.profile.role = UserProfile.ROLE_ADMIN
        admin.profile.save()

        self.client.force_login(analyst)
        self.assertEqual(self.client.get(reverse("administration:panel")).status_code, 403)

        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("administration:panel")).status_code, 200)
