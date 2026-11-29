
from django.contrib import admin
from .models import NetworkNode, FiberSegment, Connection


@admin.register(NetworkNode)
class NetworkNodeAdmin(admin.ModelAdmin):
    list_display = (
        "code", "name", "pon_port",
        "odf_port", "splitter_port", "ont"
    )

    search_fields = ("code", "name")


@admin.register(FiberSegment)
class FiberSegmentAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "area",
        "fiber_type",
        "length_km",
        "downstream_loss",
        "upstream_loss",
        "status"
    )

    list_filter = (
        "area", "fiber_type", "status"
    )

    search_fields = ("code", "name")


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = (
        "source", "target",
        "fiber", "is_active", "created_at"
    )

    list_filter = ("is_active",)


admin.site.site_header = "GPON Network Management"
admin.site.site_title = "Quản lý mạng GPON"
admin.site.index_title = "Quản trị hạ tầng mạng GPON"
