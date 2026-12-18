from django.urls import path
from model_management import views

app_name = "model_management"

urlpatterns = [
    path("", views.model_performance_view, name="performance"),
    path("train/", views.start_training_view, name="start_training"),
    path("<int:pk>/activate/", views.activate_model_view, name="activate"),
    path("runs/<int:pk>/status/", views.training_run_status_api, name="run_status"),
]
