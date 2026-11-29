
from django.contrib import admin

from .models import Incident, IncidentLog, Maintenance


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):

    list_display = (
        "code",
        "title",
        "area",
        "priority",
        "status",
        "assigned_to",
        "created_at",
    )

    list_filter = (
        "priority",
        "status",
        "area",
        "created_at",
    )

    search_fields = (
        "code",
        "title",
        "device_code",
        "assigned_to__username",
    )

    readonly_fields = (
        "code",
        "created_at",
        "updated_at",
        "started_at",
        "resolved_at",
        "closed_at",
    )

    list_per_page = 20

    # Chỉ xem trong Admin, cập nhật qua chức năng nghiệp vụ
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(IncidentLog)
class IncidentLogAdmin(admin.ModelAdmin):

    list_display = (
        "incident",
        "user",
        "action",
        "old_status",
        "new_status",
        "created_at",
    )

    list_filter = (
        "action",
        "created_at",
    )

    search_fields = (
        "incident__code",
        "user__username",
        "note",
    )

    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Maintenance)
class MaintenanceAdmin(admin.ModelAdmin):

    list_display = (
        "code",
        "title",
        "maintenance_type",
        "area",
        "assigned_to",
        "scheduled_start",
        "scheduled_end",
        "status",
    )

    list_filter = (
        "maintenance_type",
        "status",
        "area",
    )

    search_fields = (
        "code",
        "title",
        "device_code",
    )

    readonly_fields = (
        "code",
        "created_at",
        "updated_at",
        "actual_start",
        "actual_end",
    )

    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
