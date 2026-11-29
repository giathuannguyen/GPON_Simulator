from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("devices/", include("devices.urls")),
    path("topology/", include("topology.urls")),
    path("simulation/", include("simulation.urls")),
    path("", include("dashboard.urls")),
    path("alerts/", include("alerts.urls")),
    path("incidents/", include("incidents.urls")),
    path("reports/", include("reports.urls")),
]