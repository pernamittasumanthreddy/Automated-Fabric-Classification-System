from django.contrib.auth.models import User
from django.test import TestCase
from classification.models import ClassificationResult, FabricImage, PredictionDetail
from model_management.models import ModelVersion


class ClassificationModelsTests(TestCase):
    def test_confidence_percent_calculation(self):
        u = User.objects.create_user(username="cls_u", password="Password!23")
        mv = ModelVersion.objects.create(
            name="M", version_tag="cls-v1", model_file_path="a", class_indices_path="b", class_names=["cotton"]
        )
        fi = FabricImage.objects.create(uploaded_by=u, image="uploads/fabrics/x.jpg", original_filename="x.jpg")
        res = ClassificationResult.objects.create(
            fabric_image=fi, user=u, model_version=mv, predicted_label="cotton", confidence_score=0.8765
        )
        detail = PredictionDetail.objects.create(classification=res, rank=1, label="cotton", confidence=0.8765)
        self.assertEqual(res.confidence_percent, 87.65)
        self.assertEqual(detail.confidence_percent, 87.65)
