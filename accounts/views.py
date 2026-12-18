from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from accounts.forms import (
    TexVisionAuthenticationForm,
    TexVisionRegistrationForm,
    UserProfileUpdateForm,
    UserUpdateForm,
)
from classification.models import ClassificationResult
from core.utils import log_activity


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:overview")
    if request.method == "POST":
        form = TexVisionAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            log_activity(
                "user_login",
                f"User {user.username} signed in.",
                user=user,
                category="auth",
                request=request,
            )
            next_url = request.GET.get("next") or request.POST.get("next") or "dashboard:overview"
            return redirect(next_url)
        messages.error(request, "Invalid username or password. Please verify your credentials.")
    else:
        form = TexVisionAuthenticationForm(request)
    return render(request, "accounts/login.html", {"form": form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:overview")
    if request.method == "POST":
        form = TexVisionRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            log_activity(
                "user_registered",
                f"New analyst account registered: {user.username}.",
                user=user,
                category="auth",
                request=request,
            )
            messages.success(request, f"Welcome to TexVision, {user.first_name or user.username}.")
            return redirect("dashboard:overview")
    else:
        form = TexVisionRegistrationForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def logout_view(request):
    if request.method == "POST":
        log_activity(
            "user_logout",
            f"User {request.user.username} signed out.",
            user=request.user,
            category="auth",
            request=request,
        )
        logout(request)
        messages.info(request, "You have been signed out cleanly.")
    return redirect("core:landing")


@login_required
def profile_view(request):
    user_form = UserUpdateForm(instance=request.user)
    profile_form = UserProfileUpdateForm(instance=request.user.profile)
    password_form = PasswordChangeForm(request.user)
    for f in password_form.fields.values():
        f.widget.attrs.update({"class": "form-control"})

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            user_form = UserUpdateForm(request.POST, instance=request.user)
            profile_form = UserProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile_form.save()
                log_activity(
                    "profile_updated",
                    f"Updated profile details for {request.user.username}.",
                    user=request.user,
                    category="auth",
                    request=request,
                )
                messages.success(request, "Profile settings updated.")
                return redirect("accounts:profile")
        elif action == "change_password":
            password_form = PasswordChangeForm(request.user, request.POST)
            for f in password_form.fields.values():
                f.widget.attrs.update({"class": "form-control"})
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                log_activity(
                    "password_changed",
                    f"Password updated for {request.user.username}.",
                    user=request.user,
                    category="auth",
                    request=request,
                )
                messages.success(request, "Password changed successfully.")
                return redirect("accounts:profile")

    recent_classifications = (
        ClassificationResult.objects.filter(user=request.user)
        .select_related("fabric_image", "predicted_category", "model_version")[:8]
    )
    total_user_classifications = ClassificationResult.objects.filter(user=request.user).count()

    return render(
        request,
        "accounts/profile.html",
        {
            "user_form": user_form,
            "profile_form": profile_form,
            "password_form": password_form,
            "recent_classifications": recent_classifications,
            "total_user_classifications": total_user_classifications,
            "nav_section": "profile",
        },
    )
