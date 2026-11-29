
from django.urls import path
from . import views

app_name = "topology"

urlpatterns = [
    path(
        "",
        views.index,
        name="index"
    ),

    path(
        "data/",
        views.topology_data,
        name="data"
    ),

    path(
        "save-positions/",
        views.save_positions,
        name="save_positions"
    ),
]
