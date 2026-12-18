from django.core.management.base import BaseCommand
from django.db.models import Avg, Count

from classification.models import ClassificationResult
from comparison.models import ImageComparison
from texture_analysis.models import TextureAnalysis


class Command(BaseCommand):
    help = "Display live database summary statistics for classifications, texture runs, and comparisons."

    def handle(self, *args, **options):
        total_cls = ClassificationResult.objects.count()
        avg_conf = ClassificationResult.objects.aggregate(a=Avg("confidence_score"))["a"]
        total_tex = TextureAnalysis.objects.count()
        total_cmp = ImageComparison.objects.count()

        self.stdout.write(f"Total Classifications: {total_cls}")
        self.stdout.write(f"Average Confidence: {round(avg_conf * 100.0, 2) if avg_conf else 0.0}%")
        self.stdout.write(f"Texture Analyses: {total_tex}")
        self.stdout.write(f"Fabric Comparisons: {total_cmp}")

        for row in ClassificationResult.objects.values("predicted_label").annotate(cnt=Count("id")).order_by("-cnt"):
            self.stdout.write(f"  - {row['predicted_label']}: {row['cnt']}")
