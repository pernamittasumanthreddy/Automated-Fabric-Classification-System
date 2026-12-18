from django.urls import path
from dashboard import views

app_name = "dashboard"

urlpatterns = [
    path("", views.overview_view, name="overview"),
    path("api/summary/", views.overview_summary_api, name="api_summary"),
]
