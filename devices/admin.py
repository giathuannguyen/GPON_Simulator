
from django.contrib import admin
from .models import (
    Area, OLT, PONPort,
    ODF, ODFPort,
    Splitter, SplitterPort, ONT
)


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "address")
    search_fields = ("code", "name")


@admin.register(OLT)
class OLTAdmin(admin.ModelAdmin):
    list_display = (
        "code", "name", "area",
        "ip_address", "pon_port_count", "status"
    )
    list_filter = ("area", "status")
    search_fields = ("code", "name", "ip_address")


@admin.register(ODF)
class ODFAdmin(admin.ModelAdmin):
    list_display = (
        "code", "name", "area", "port_count", "status"
    )
    list_filter = ("area", "status")
    search_fields = ("code", "name")


@admin.register(Splitter)
class SplitterAdmin(admin.ModelAdmin):
    list_display = (
        "code", "name", "area",
        "split_ratio", "insertion_loss",
        "level", "status"
    )
    list_filter = ("area", "split_ratio", "status")
    search_fields = ("code", "name")


@admin.register(ONT)
class ONTAdmin(admin.ModelAdmin):
    list_display = (
        "code", "name", "serial_number",
        "area", "rx_power", "status"
    )
    list_filter = ("area", "status")
    search_fields = ("code", "name", "serial_number")


admin.site.register(PONPort)
admin.site.register(ODFPort)
admin.site.register(SplitterPort)
