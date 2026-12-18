from django.test import TestCase
from datasets.models import FabricDataset


class FabricDatasetTests(TestCase):
    def test_is_trainable_property(self):
        ds = FabricDataset.objects.create(
            name="Unit DS",
            root_path="dataset",
            status=FabricDataset.STATUS_READY,
            total_images=40,
            class_names=["cotton", "denim"],
        )
        self.assertTrue(ds.is_trainable)
        ds.status = FabricDataset.STATUS_INSUFFICIENT
        self.assertFalse(ds.is_trainable)
