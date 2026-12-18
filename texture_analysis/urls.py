from django.urls import path
from texture_analysis import views

app_name = "texture_analysis"

urlpatterns = [
    path("", views.texture_lab_view, name="lab"),
]
