from django.urls import path
from comparison import views

app_name = "comparison"

urlpatterns = [
    path("", views.compare_fabrics_view, name="compare"),
]
