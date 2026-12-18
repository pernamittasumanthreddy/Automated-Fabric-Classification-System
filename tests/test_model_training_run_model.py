import pytest
from datasets.models import FabricDataset
from model_management.models import ModelTrainingRun


@pytest.mark.django_db
def test_training_run_defaults():
    ds = FabricDataset.objects.create(name="Run DS", root_path="dataset")
    run = ModelTrainingRun.objects.create(dataset=ds, architecture="mobilenetv2")
    assert run.status == ModelTrainingRun.STATUS_PENDING
    assert run.epochs_completed == 0
