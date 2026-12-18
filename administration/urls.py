from django.urls import path
from administration import views

app_name = "administration"

urlpatterns = [
    path("", views.admin_panel_view, name="panel"),
    path("users/<int:user_id>/action/", views.toggle_user_role_view, name="user_action"),
    path("categories/save/", views.manage_category_view, name="save_category"),
]
