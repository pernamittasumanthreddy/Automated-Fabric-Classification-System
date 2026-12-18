from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from datasets.models import FabricDataset
from datasets.views import sync_dataset_record
from fabric_library.management.commands.seed_texvision import sync_supported_categories
from ml_pipeline.inference import clear_model_cache
from ml_pipeline.trainer import train_and_evaluate_model
from model_management.models import ModelTrainingRun, ModelVersion


class Command(BaseCommand):
    help = "Train and evaluate a TexVision CNN model on the registered dataset and persist metrics to DB."

    def add_arguments(self, parser):
        parser.add_argument("--architecture", default="mobilenetv2", choices=["mobilenetv2", "custom_cnn", "efficientnetb0"])
        parser.add_argument("--epochs", type=int, default=12)
        parser.add_argument("--batch-size", type=int, default=16)
        parser.add_argument("--lr", type=float, default=5e-4)
        parser.add_argument("--version-tag", default="")
        parser.add_argument("--activate", action="store_true")

    def handle(self, *args, **options):
        arch = options["architecture"]
        epochs = options["epochs"]
        batch_size = options["batch_size"]
        lr = options["lr"]
        activate = options["activate"]

        dataset = FabricDataset.objects.filter(is_active=True).first()
        if dataset is None:
            raise SystemExit("No active FabricDataset found. Run 'python manage.py seed_texvision' first.")

        sync_dataset_record(dataset, verify_images=True)
        if not dataset.is_trainable:
            raise SystemExit(
                f"Dataset '{dataset.name}' is not ready for training (status={dataset.status}). "
                f"Errors={dataset.validation_errors}, Warnings={dataset.class_imbalance_warnings}"
            )

        version_tag = options["version_tag"] or f"v{ModelVersion.objects.count() + 1}.0-{arch}"
        run = ModelTrainingRun.objects.create(
            dataset=dataset,
            architecture=arch,
            status=ModelTrainingRun.STATUS_RUNNING,
            epochs_requested=epochs,
            batch_size=batch_size,
            learning_rate=lr,
            logs=f"CLI training started for {version_tag}...",
        )

        self.stdout.write(f"Training {arch} ({version_tag}) on {dataset.total_images} images...")
        try:
            res = train_and_evaluate_model(
                dataset_root=dataset.root_path,
                output_dir=settings.ML_MODELS_DIR,
                version_tag=version_tag,
                architecture=arch,
                epochs=epochs,
                batch_size=batch_size,
                learning_rate=lr,
            )
            with transaction.atomic():
                if activate:
                    ModelVersion.objects.filter(is_active=True).update(is_active=False)
                mv = ModelVersion.objects.create(
                    name=f"TexVision {arch.replace('_', ' ').title()}",
                    version_tag=version_tag,
                    architecture=arch,
                    dataset=dataset,
                    model_file_path=res["model_file_path"],
                    class_indices_path=res["class_indices_path"],
                    class_names=res["class_names"],
                    input_size=224,
                    is_active=activate,
                    test_accuracy=res["test_accuracy"],
                    test_precision=res["test_precision"],
                    test_recall=res["test_recall"],
                    test_f1=res["test_f1"],
                    confusion_matrix=res["confusion_matrix"],
                    per_class_metrics=res["per_class_metrics"],
                    evaluation_notes=(
                        f"Held-out test evaluation on {res['dataset_splits']['test']} images "
                        f"across {len(res['class_names'])} classes."
                    ),
                )
                run.model_version = mv
                run.status = ModelTrainingRun.STATUS_COMPLETED
                run.epochs_completed = res["epochs_completed"]
                run.training_history = res["training_history"]
                run.logs = f"Completed {res['epochs_completed']} epochs. Test Accuracy={res['test_accuracy']*100:.2f}%"
                run.completed_at = timezone.now()
                run.save()

            clear_model_cache()
            sync_supported_categories()
            self.stdout.write(
                self.style.SUCCESS(
                    f"Trained '{version_tag}': Test Accuracy={res['test_accuracy']*100:.2f}%, F1={res['test_f1']*100:.2f}%"
                )
            )
        except Exception as exc:
            run.status = ModelTrainingRun.STATUS_FAILED
            run.error_message = str(exc)
            run.completed_at = timezone.now()
            run.save()
            raise
