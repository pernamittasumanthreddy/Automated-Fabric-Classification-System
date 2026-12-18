from pathlib import Path
from django.core.management.base import BaseCommand
from django.db import connection

from datasets.models import FabricDataset
from fabric_library.models import FabricCategory
from model_management.models import ModelVersion


class Command(BaseCommand):
    help = "Verify database connectivity, active CNN model files, dataset readiness, and catalog state."

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        self.stdout.write(self.style.SUCCESS("Database connection: OK"))

        cat_count = FabricCategory.objects.count()
        supported_count = FabricCategory.objects.filter(is_supported_by_model=True).count()
        self.stdout.write(f"Fabric categories: {cat_count} total, {supported_count} supported by active model")

        active_model = ModelVersion.objects.filter(is_active=True).first()
        if active_model:
            model_ok = Path(active_model.model_file_path).exists()
            classes_ok = Path(active_model.class_indices_path).exists()
            self.stdout.write(
                f"Active model: {active_model.version_tag} (model_file={model_ok}, class_indices={classes_ok})"
            )
            if not (model_ok and classes_ok):
                raise SystemExit("Active model artifact files are missing on disk.")
        else:
            self.stdout.write(self.style.WARNING("No active ModelVersion configured yet."))

        ds = FabricDataset.objects.filter(is_active=True).first()
        if ds:
            self.stdout.write(f"Active dataset: {ds.name} (status={ds.status}, images={ds.total_images})")
        else:
            self.stdout.write(self.style.WARNING("No active FabricDataset registered yet."))
