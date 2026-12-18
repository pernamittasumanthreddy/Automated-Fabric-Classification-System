from django.contrib.auth.models import User
from django.test import TestCase
from classification.models import FabricImage
from comparison.models import ImageComparison


class ComparisonModelTests(TestCase):
    def test_overall_similarity_percent(self):
        u = User.objects.create_user(username="cmp_u", password="Password!23")
        img1 = FabricImage.objects.create(uploaded_by=u, image="a.jpg", original_filename="a.jpg")
        img2 = FabricImage.objects.create(uploaded_by=u, image="b.jpg", original_filename="b.jpg")
        cmp_obj = ImageComparison.objects.create(
            user=u, image_a=img1, image_b=img2, overall_similarity_score=0.7345
        )
        self.assertEqual(cmp_obj.overall_similarity_percent, 73.45)
