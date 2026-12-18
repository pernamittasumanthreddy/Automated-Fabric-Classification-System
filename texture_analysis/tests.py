from django.contrib.auth.models import User
from django.test import TestCase
from texture_analysis.models import TextureAnalysis


class TextureModelTests(TestCase):
    def test_texture_str(self):
        u = User.objects.create_user(username="tex_u", password="Password!23")
        ta = TextureAnalysis.objects.create(user=u, source_filename="weave.png", glcm_contrast=3.5)
        self.assertIn("weave.png", str(ta))
