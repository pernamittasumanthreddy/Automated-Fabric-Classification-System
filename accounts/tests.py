from django.contrib.auth.models import User
from django.test import TestCase
from accounts.models import UserProfile


class AccountsModelTests(TestCase):
    def test_profile_signal_assigns_roles(self):
        analyst = User.objects.create_user(username="a1", password="Password!23")
        self.assertEqual(analyst.profile.role, UserProfile.ROLE_ANALYST)
        self.assertFalse(analyst.profile.is_admin_role)

        superuser = User.objects.create_superuser(username="su1", email="su@tex.local", password="Password!23")
        self.assertEqual(superuser.profile.role, UserProfile.ROLE_ADMIN)
        self.assertTrue(superuser.profile.is_admin_role)
