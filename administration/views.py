from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from accounts.models import UserProfile
from classification.models import ClassificationResult, FabricImage
from core.models import ActivityLog
from core.utils import is_admin_user, log_activity
from datasets.models import FabricDataset
from fabric_library.management.commands.seed_texvision import sync_supported_categories
from fabric_library.models import FabricCategory
from model_management.models import ModelTrainingRun, ModelVersion


@login_required
def admin_panel_view(request):
    if not is_admin_user(request.user):
        return HttpResponseForbidden("Administrator role required.")

    users = User.objects.select_related("profile").order_by("-date_joined")
    categories = FabricCategory.objects.all().order_by("display_order", "name")
    datasets = FabricDataset.objects.all()
    models = ModelVersion.objects.select_related("dataset", "created_by").all()
    training_runs = ModelTrainingRun.objects.select_related("dataset", "started_by").all()[:15]
    recent_classifications = ClassificationResult.objects.select_related(
        "user", "fabric_image", "model_version"
    ).all()[:15]
    recent_uploads = FabricImage.objects.select_related("uploaded_by").all()[:15]
    logs = ActivityLog.objects.select_related("user").all()[:30]

    return render(
        request,
        "administration/panel.html",
        {
            "users": users,
            "categories": categories,
            "datasets": datasets,
            "models": models,
            "training_runs": training_runs,
            "recent_classifications": recent_classifications,
            "recent_uploads": recent_uploads,
            "logs": logs,
            "nav_section": "administration",
        },
    )


@login_required
def toggle_user_role_view(request, user_id: int):
    if not is_admin_user(request.user):
        return HttpResponseForbidden("Administrator role required.")
    if request.method == "POST":
        target = get_object_or_404(User, pk=user_id)
        if target.pk == request.user.pk:
            messages.warning(request, "You cannot change your own role from this panel.")
            return redirect("administration:panel")

        action = request.POST.get("action", "toggle_role")
        profile = target.profile
        if action == "toggle_role":
            profile.role = UserProfile.ROLE_ANALYST if profile.role == UserProfile.ROLE_ADMIN else UserProfile.ROLE_ADMIN
            profile.save(update_fields=["role", "updated_at"])
            log_activity(
                "admin_role_changed",
                f"Changed role for '{target.username}' to {profile.get_role_display()}.",
                user=request.user,
                category="admin",
                request=request,
            )
            messages.success(request, f"Updated '{target.username}' role to {profile.get_role_display()}.")
        elif action == "toggle_active":
            target.is_active = not target.is_active
            target.save(update_fields=["is_active"])
            log_activity(
                "admin_user_status",
                f"Set '{target.username}' active={target.is_active}.",
                user=request.user,
                category="admin",
                request=request,
            )
            messages.success(request, f"User '{target.username}' is now {'active' if target.is_active else 'suspended'}.")
    return redirect("administration:panel")


@login_required
def manage_category_view(request):
    """Create or safely edit a FabricCategory without invalidating existing trained model mappings."""
    if not is_admin_user(request.user):
        return HttpResponseForbidden("Administrator role required.")
    if request.method != "POST":
        return redirect("administration:panel")

    cat_id = request.POST.get("category_id")
    name = request.POST.get("name", "").strip()
    weave_type = request.POST.get("weave_type", "").strip()
    fiber_origin = request.POST.get("fiber_origin", "").strip()
    description = request.POST.get("description", "").strip()

    if not name or not description:
        messages.error(request, "Category name and description are required.")
        return redirect("administration:panel")

    new_slug = slugify(name)
    if cat_id:
        cat = get_object_or_404(FabricCategory, pk=cat_id)
        # Guard: do not allow renaming slug if any saved ModelVersion maps to the old slug/name
        if new_slug != cat.slug:
            dependent_models = [
                m.version_tag
                for m in ModelVersion.objects.all()
                if any(c.lower() in (cat.slug.lower(), cat.name.lower()) for c in (m.class_names or []))
            ]
            if dependent_models:
                messages.error(
                    request,
                    f"Cannot rename '{cat.name}' because trained model(s) ({', '.join(dependent_models)}) "
                    "depend on its class mapping. Train a new model version before renaming.",
                )
                return redirect("administration:panel")
            cat.slug = new_slug
        cat.name = name
        cat.weave_type = weave_type
        cat.fiber_origin = fiber_origin
        cat.description = description
        cat.save()
        sync_supported_categories()
        log_activity(
            "category_updated",
            f"Updated fabric category '{cat.name}'.",
            user=request.user,
            category="admin",
            request=request,
        )
        messages.success(request, f"Updated category '{cat.name}'.")
    else:
        if FabricCategory.objects.filter(slug=new_slug).exists():
            messages.error(request, f"Category '{name}' already exists.")
            return redirect("administration:panel")
        cat = FabricCategory.objects.create(
            name=name,
            slug=new_slug,
            weave_type=weave_type or "Custom Weave",
            fiber_origin=fiber_origin or "Textile Fiber",
            description=description,
            characteristics="Pending detailed curation",
            typical_applications="General textile applications",
            advantages="Pending evaluation",
            limitations="Pending evaluation",
            care_instructions="Follow standard textile care labeling.",
            common_garment_uses="Apparel;Technical textiles",
            is_supported_by_model=False,
        )
        sync_supported_categories()
        log_activity(
            "category_created",
            f"Added new fabric catalog category '{cat.name}'.",
            user=request.user,
            category="admin",
            request=request,
        )
        messages.success(request, f"Added '{cat.name}' to catalog (marked unsupported until training data & model include it).")

    return redirect("administration:panel")
