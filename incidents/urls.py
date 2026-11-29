
from django.urls import path
from . import views

app_name = "incidents"

urlpatterns = [

    path("", views.index, name="index"),

    path(
        "create/",
        views.create,
        name="create"
    ),

    path(
        "from-alert/<int:alert_id>/",
        views.from_alert,
        name="from_alert"
    ),

    path(
        "<int:pk>/",
        views.detail,
        name="detail"
    ),

    path(
        "<int:pk>/action/",
        views.action,
        name="action"
    ),

    path(
        "maintenance/",
        views.maintenance,
        name="maintenance"
    ),

    path(
        "maintenance/create/",
        views.maintenance_create,
        name="maintenance_create"
    ),

    path(
        "maintenance/<int:pk>/",
        views.maintenance_detail,
        name="maintenance_detail"
    ),

    path(
        "maintenance/<int:pk>/action/",
        views.maintenance_action,
        name="maintenance_action"
    ),
]
