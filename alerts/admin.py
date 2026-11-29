
from django.contrib import admin
from .models import Alert


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "title",
        "device_code",
        "severity",
        "status",
        "source",
        "area",
        "created_at",
    )

    list_filter = (
        "severity",
        "status",
        "source",
        "area",
        "created_at",
    )

    search_fields = (
        "title",
        "device_code",
        "description",
    )

    readonly_fields = (
        "alert_key",
        "created_at",
        "updated_at",
    )

    list_per_page = 20
