import io
import zipfile
from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from core.utils import is_admin_user, log_activity
from datasets.models import FabricDataset
from ml_pipeline.dataset_utils import IMAGE_EXTS, inspect_dataset_directory


def _require_admin(request):
    if not is_admin_user(request.user):
        messages.error(request, "Administrator permission is required to modify datasets.")
        return False
    return True


def sync_dataset_record(dataset: FabricDataset, verify_images: bool = False) -> FabricDataset:
    info = inspect_dataset_directory(
        dataset.root_path,
        min_images_per_class_train=settings.MIN_DATASET_IMAGES_PER_CLASS,
        verify_images=verify_images,
    )
    dataset.status = info["status"]
    dataset.total_images = info["total_images"]
    dataset.train_count = info["split_totals"]["train"]
    dataset.validation_count = info["split_totals"]["validation"]
    dataset.test_count = info["split_totals"]["test"]
    dataset.class_names = info["class_names"]
    dataset.class_distribution = info["class_distribution"]
    dataset.class_imbalance_warnings = info["warnings"]
    dataset.validation_errors = info["errors"]
    dataset.save()
    return dataset


@login_required
def dataset_list_view(request):
    datasets = FabricDataset.objects.all()
    for ds in datasets:
        if Path(ds.root_path).exists():
            sync_dataset_record(ds, verify_images=False)

    # Preview sample images for the active dataset (first 2 per class from train/)
    active_ds = datasets.filter(is_active=True).first() or datasets.first()
    class_previews = []
    if active_ds and Path(active_ds.root_path).exists():
        root = Path(active_ds.root_path)
        for cls_name in active_ds.class_names:
            stats = active_ds.class_distribution.get(cls_name, {})
            class_previews.append(
                {
                    "name": cls_name,
                    "train": stats.get("train", 0),
                    "validation": stats.get("validation", 0),
                    "test": stats.get("test", 0),
                    "total": stats.get("train", 0) + stats.get("validation", 0) + stats.get("test", 0),
                }
            )

    return render(
        request,
        "datasets/dataset_list.html",
        {
            "datasets": datasets,
            "active_dataset": active_ds,
            "class_previews": class_previews,
            "is_admin": is_admin_user(request.user),
            "nav_section": "administration",
        },
    )


@login_required
def dataset_rescan_view(request, pk: int):
    if not _require_admin(request):
        return redirect("datasets:list")
    if request.method == "POST":
        ds = get_object_or_404(FabricDataset, pk=pk)
        sync_dataset_record(ds, verify_images=True)
        log_activity(
            "dataset_rescanned",
            f"Rescanned dataset '{ds.name}' ({ds.total_images} images, status={ds.status}).",
            user=request.user,
            category="dataset",
            request=request,
        )
        messages.success(request, f"Dataset '{ds.name}' rescanned: {ds.get_status_display()} ({ds.total_images} images).")
    return redirect("datasets:list")


@login_required
def dataset_import_view(request):
    """Allow admins to import a structured ZIP dataset (train/validation/test/<class>/) or register a local path."""
    if not _require_admin(request):
        return redirect("datasets:list")

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        zip_file = request.FILES.get("dataset_zip")
        local_path = request.POST.get("local_path", "").strip()

        if not name:
            messages.error(request, "Dataset name is required.")
            return redirect("datasets:list")

        slug = slugify(name)
        if zip_file:
            target_dir = settings.BASE_DIR / "dataset_imports" / slug
            target_dir.mkdir(parents=True, exist_ok=True)
            try:
                raw_bytes = zip_file.read()
                with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                    for member in zf.infolist():
                        if member.is_dir():
                            continue
                        rel = Path(member.filename)
                        # Security: prevent zip-slip traversal
                        if rel.is_absolute() or ".." in rel.parts:
                            continue
                        if rel.suffix.lower() not in IMAGE_EXTS:
                            continue
                        parts = rel.parts
                        # Normalize optional single top-level wrapper directory
                        for split in ("train", "validation", "test"):
                            if split in parts:
                                idx = parts.index(split)
                                sub_parts = parts[idx:]
                                if len(sub_parts) == 3:
                                    dest = (target_dir / sub_parts[0] / sub_parts[1] / sub_parts[2]).resolve()
                                    if str(dest).startswith(str(target_dir.resolve())):
                                        dest.parent.mkdir(parents=True, exist_ok=True)
                                        dest.write_bytes(zf.read(member))
                                break
                root_path = str(target_dir)
            except Exception as exc:
                messages.error(request, f"Failed to extract dataset ZIP: {exc}")
                return redirect("datasets:list")
        elif local_path:
            candidate = Path(local_path).resolve()
            if not candidate.exists() or not candidate.is_dir():
                messages.error(request, f"Local directory not found: {local_path}")
                return redirect("datasets:list")
            root_path = str(candidate)
        else:
            messages.error(request, "Provide either a dataset ZIP archive or a valid local directory path.")
            return redirect("datasets:list")

        ds, _ = FabricDataset.objects.update_or_create(
            slug=slug,
            defaults={
                "name": name,
                "description": description,
                "root_path": root_path,
                "created_by": request.user,
                "is_active": True,
            },
        )
        sync_dataset_record(ds, verify_images=True)
        log_activity(
            "dataset_imported",
            f"Imported dataset '{ds.name}' with status '{ds.status}' ({ds.total_images} images).",
            user=request.user,
            category="dataset",
            request=request,
        )
        messages.success(request, f"Dataset '{ds.name}' registered with status: {ds.get_status_display()}.")
    return redirect("datasets:list")
