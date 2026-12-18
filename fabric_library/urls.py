from django.urls import path
from fabric_library import views

app_name = "fabric_library"

urlpatterns = [
    path("", views.library_list_view, name="list"),
    path("<slug:slug>/", views.library_detail_view, name="detail"),
]
