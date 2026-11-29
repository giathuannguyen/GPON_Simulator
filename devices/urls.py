from django.urls import path
from . import views

app_name = "devices"

urlpatterns = [
    path(
        "<str:device_type>/",
        views.device_list,
        name="list"
    ),
    path(
        "<str:device_type>/create/",
        views.device_create,
        name="create"
    ),
    path(
        "<str:device_type>/<int:pk>/",
        views.device_detail,
        name="detail"
    ),
    path(
        "<str:device_type>/<int:pk>/edit/",
        views.device_update,
        name="update"
    ),
    path(
        "<str:device_type>/<int:pk>/delete/",
        views.device_delete,
        name="delete"
    ),
]