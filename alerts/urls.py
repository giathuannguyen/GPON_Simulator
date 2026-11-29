
from django.urls import path
from . import views


app_name = "alerts"


urlpatterns = [

    path(
        "",
        views.index,
        name="index"
    ),

    path(
        "scan/",
        views.scan,
        name="scan"
    ),

    path(
        "<int:pk>/",
        views.detail,
        name="detail"
    ),

    path(
        "<int:pk>/acknowledge/",
        views.acknowledge,
        name="acknowledge"
    ),

    path(
        "<int:pk>/resolve/",
        views.resolve,
        name="resolve"
    ),

]
