from django.contrib import admin
from classification.models import ClassificationResult, FabricImage, PredictionDetail
from comparison.models import ImageComparison
from core.models import ActivityLog
from datasets.models import FabricDataset
from fabric_library.models import FabricCategory
from model_management.models import ModelTrainingRun, ModelVersion
from reports.models import ClassificationReport
from texture_analysis.models import TextureAnalysis


def test_models_registered_in_django_admin():
    for model in (
        ActivityLog,
        FabricCategory,
        FabricDataset,
        ModelVersion,
        ModelTrainingRun,
        FabricImage,
        ClassificationResult,
        PredictionDetail,
        TextureAnalysis,
        ImageComparison,
        ClassificationReport,
    ):
        assert model in admin.site._registry
