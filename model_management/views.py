import threading
import uuid
from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.utils import is_admin_user, log_activity
from datasets.models import FabricDataset
from datasets.views import sync_dataset_record
from fabric_library.management.commands.seed_texvision import sync_supported_categories
from ml_pipeline.inference import clear_model_cache
from ml_pipeline.trainer import train_and_evaluate_model
from model_management.models import ModelTrainingRun, ModelVersion


def _run_training_worker(run_id: int, dataset_id: int, version_tag: str, name: str, architecture: str, epochs: int, batch_size: int, learning_rate: float, activate_on_finish: bool, user_id: int):
    """Background worker executing CNN training and held-out test evaluation."""
    from django.contrib.auth.models import User

    run = ModelTrainingRun.objects.get(pk=run_id)
    dataset = FabricDataset.objects.get(pk=dataset_id)
    user = User.objects.filter(pk=user_id).first()

    epoch_logs: list[str] = [f"Starting {architecture} training on dataset '{dataset.name}'..."]
    history_acc: dict[str, list[float]] = {}

    def on_epoch(epoch_num: int, logs: dict[str, float]):
        for k, v in logs.items():
            history_acc.setdefault(k, []).append(round(float(v), 5))
        line = (
            f"Epoch {epoch_num}/{epochs} - "
            f"loss: {logs.get('loss', 0):.4f}, acc: {logs.get('accuracy', 0):.4f}, "
            f"val_loss: {logs.get('val_loss', 0):.4f}, val_acc: {logs.get('val_accuracy', 0):.4f}"
        )
        epoch_logs.append(line)
        ModelTrainingRun.objects.filter(pk=run_id).update(
            epochs_completed=epoch_num,
            training_history=history_acc,
            logs="\n".join(epoch_logs),
        )

    try:
        result = train_and_evaluate_model(
            dataset_root=dataset.root_path,
            output_dir=settings.ML_MODELS_DIR,
            version_tag=version_tag,
            architecture=architecture,
            epochs=epochs,
            batch_size=batch_size,
            learning_rate=learning_rate,
            progress_callback=on_epoch,
        )

        with transaction.atomic():
            if activate_on_finish:
                ModelVersion.objects.filter(is_active=True).update(is_active=False)

            model_ver = ModelVersion.objects.create(
                name=name,
                version_tag=version_tag,
                architecture=architecture,
                dataset=dataset,
                model_file_path=result["model_file_path"],
                class_indices_path=result["class_indices_path"],
                class_names=result["class_names"],
                input_size=224,
                is_active=activate_on_finish,
                test_accuracy=result["test_accuracy"],
                test_precision=result["test_precision"],
                test_recall=result["test_recall"],
                test_f1=result["test_f1"],
                confusion_matrix=result["confusion_matrix"],
                per_class_metrics=result["per_class_metrics"],
                evaluation_notes=(
                    f"Evaluated on held-out test split ({result['dataset_splits']['test']} images across "
                    f"{len(result['class_names'])} classes)."
                ),
                created_by=user,
            )

            epoch_logs.append(
                f"Evaluation complete. Test Accuracy={result['test_accuracy']*100:.2f}%, "
                f"F1={result['test_f1']*100:.2f}%."
            )
            run.model_version = model_ver
            run.status = ModelTrainingRun.STATUS_COMPLETED
            run.epochs_completed = result["epochs_completed"]
            run.training_history = result["training_history"]
            run.logs = "\n".join(epoch_logs)
            run.completed_at = timezone.now()
            run.save()

        clear_model_cache()
        sync_supported_categories()
        log_activity(
            "model_trained",
            f"Completed training '{version_tag}' ({architecture}) — Test Accuracy: {result['test_accuracy']*100:.2f}%.",
            user=user,
            category="training",
            metadata={"version_tag": version_tag, "test_accuracy": result["test_accuracy"]},
        )
    except Exception as exc:
        epoch_logs.append(f"ERROR: {exc}")
        run.status = ModelTrainingRun.STATUS_FAILED
        run.error_message = str(exc)
        run.logs = "\n".join(epoch_logs)
        run.completed_at = timezone.now()
        run.save()
        log_activity(
            "model_training_failed",
            f"Training run #{run_id} failed: {exc}",
            user=user,
            category="training",
        )


@login_required
def model_performance_view(request):
    """Display active model metrics, training curves, confusion matrix, and model comparison."""
    models = list(ModelVersion.objects.select_related("dataset", "created_by").all())
    selected_id = request.GET.get("model_id")
    selected_model = None
    if selected_id:
        selected_model = ModelVersion.objects.filter(pk=selected_id).first()
    if selected_model is None:
        selected_model = ModelVersion.objects.filter(is_active=True).first() or (models[0] if models else None)

    latest_run = None
    if selected_model:
        latest_run = selected_model.training_runs.filter(status=ModelTrainingRun.STATUS_COMPLETED).first()

    active_runs = ModelTrainingRun.objects.select_related("dataset", "model_version").all()[:10]
    datasets = FabricDataset.objects.filter(is_active=True)

    # Prepare confusion matrix paired with class labels for clean template rendering
    cm_rows = []
    if selected_model and selected_model.confusion_matrix and selected_model.class_names:
        for idx, row_vals in enumerate(selected_model.confusion_matrix):
            label = selected_model.class_names[idx] if idx < len(selected_model.class_names) else f"Class {idx}"
            cm_rows.append({"label": label, "values": row_vals})

    return render(
        request,
        "model_management/performance.html",
        {
            "models": models,
            "selected_model": selected_model,
            "latest_run": latest_run,
            "active_runs": active_runs,
            "datasets": datasets,
            "cm_rows": cm_rows,
            "is_admin": is_admin_user(request.user),
            "nav_section": "models",
        },
    )


@login_required
def start_training_view(request):
    if not is_admin_user(request.user):
        messages.error(request, "Administrator permission is required to train models.")
        return redirect("model_management:performance")

    if request.method == "POST":
        dataset_id = request.POST.get("dataset_id")
        architecture = request.POST.get("architecture", ModelVersion.ARCH_MOBILENETV2)
        name = request.POST.get("name", "").strip() or f"TexVision {architecture.upper()}"
        epochs = max(2, min(50, int(request.POST.get("epochs", 10) or 10)))
        batch_size = max(4, min(64, int(request.POST.get("batch_size", 16) or 16)))
        learning_rate = float(request.POST.get("learning_rate", 0.0005) or 0.0005)
        activate_on_finish = request.POST.get("activate_on_finish") == "on"

        dataset = get_object_or_404(FabricDataset, pk=dataset_id)
        sync_dataset_record(dataset, verify_images=False)
        if not dataset.is_trainable:
            messages.error(
                request,
                f"Cannot train: dataset '{dataset.name}' has status '{dataset.get_status_display()}'. "
                "Resolve dataset structure or sample-count requirements first.",
            )
            return redirect("model_management:performance")

        version_tag = f"v{ModelVersion.objects.count() + 1}.0-{architecture}-{uuid.uuid4().hex[:6]}"
        run = ModelTrainingRun.objects.create(
            dataset=dataset,
            architecture=architecture,
            status=ModelTrainingRun.STATUS_RUNNING,
            epochs_requested=epochs,
            batch_size=batch_size,
            learning_rate=learning_rate,
            logs=f"Queued {architecture} training job ({version_tag})...",
            started_by=request.user,
        )

        worker = threading.Thread(
            target=_run_training_worker,
            args=(run.pk, dataset.pk, version_tag, name, architecture, epochs, batch_size, learning_rate, activate_on_finish, request.user.pk),
            daemon=True,
        )
        worker.start()

        log_activity(
            "training_started",
            f"Started {architecture} training run #{run.pk} on '{dataset.name}'.",
            user=request.user,
            category="training",
            request=request,
        )
        messages.success(request, f"Training run #{run.pk} ({version_tag}) started in the background.")

    return redirect("model_management:performance")


@login_required
def activate_model_view(request, pk: int):
    if not is_admin_user(request.user):
        messages.error(request, "Administrator permission is required to switch active models.")
        return redirect("model_management:performance")

    if request.method == "POST":
        model_ver = get_object_or_404(ModelVersion, pk=pk)
        if not Path(model_ver.model_file_path).exists():
            messages.error(request, f"Model artifact missing on disk: {model_ver.model_file_path}")
            return redirect("model_management:performance")

        with transaction.atomic():
            ModelVersion.objects.filter(is_active=True).update(is_active=False)
            model_ver.is_active = True
            model_ver.save(update_fields=["is_active"])

        clear_model_cache()
        sync_supported_categories()
        log_activity(
            "model_activated",
            f"Activated model version '{model_ver.version_tag}'.",
            user=request.user,
            category="training",
            request=request,
        )
        messages.success(request, f"Model '{model_ver.version_tag}' is now active for inference.")
    return redirect("model_management:performance")


@login_required
def training_run_status_api(request, pk: int):
    run = get_object_or_404(ModelTrainingRun, pk=pk)
    return JsonResponse(
        {
            "id": run.pk,
            "status": run.status,
            "epochs_requested": run.epochs_requested,
            "epochs_completed": run.epochs_completed,
            "training_history": run.training_history,
            "logs": run.logs,
            "error_message": run.error_message,
            "model_version_id": run.model_version_id,
        }
    )
