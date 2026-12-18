from django.urls import path
from classification import views

app_name = "classification"

urlpatterns = [
    path("", views.classify_upload_view, name="classify"),
    path("result/<int:pk>/", views.classification_detail_view, name="detail"),
    path("history/", views.history_list_view, name="history"),
    path("result/<int:pk>/delete/", views.delete_classification_view, name="delete"),
    path("api/predict/", views.PredictFabricAPIView.as_view(), name="api_predict"),
    path("api/history/", views.ClassificationHistoryAPIView.as_view(), name="api_history"),
]
