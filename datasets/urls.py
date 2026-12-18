from django.urls import path
from datasets import views

app_name = "datasets"

urlpatterns = [
    path("", views.dataset_list_view, name="list"),
    path("<int:pk>/rescan/", views.dataset_rescan_view, name="rescan"),
    path("import/", views.dataset_import_view, name="import"),
]
