
from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [

    path(
        "",
        views.index,
        name="index"
    ),

    path(
        "detail/<str:report_type>/",
        views.detail,
        name="detail"
    ),

    path(
        "download/<str:report_type>/",
        views.download,
        name="download"
    ),
]
