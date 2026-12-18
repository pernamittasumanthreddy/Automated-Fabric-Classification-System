from django.test import TestCase
from datasets.models import FabricDataset
from model_management.models import ModelTrainingRun, ModelVersion


class ModelManagementTests(TestCase):
    def test_model_version_and_run_str(self):
        ds = FabricDataset.objects.create(name="MM DS", root_path="dataset")
        mv = ModelVersion.objects.create(
            name="MM Net",
            version_tag="mm-v1",
            architecture=ModelVersion.ARCH_MOBILENETV2,
            dataset=ds,
            model_file_path="ml_models/x.keras",
            class_indices_path="ml_models/x.json",
            class_names=["cotton", "wool"],
            is_active=True,
        )
        run = ModelTrainingRun.objects.create(
            model_version=mv,
            dataset=ds,
            architecture=ModelVersion.ARCH_MOBILENETV2,
            status=ModelTrainingRun.STATUS_COMPLETED,
        )
        self.assertIn("[ACTIVE]", str(mv))
        self.assertIn("completed", str(run))
