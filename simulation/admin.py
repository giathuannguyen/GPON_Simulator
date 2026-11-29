
from django.contrib import admin
from .models import FaultSimulationHistory


@admin.register(FaultSimulationHistory)
class FaultSimulationHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "fault_type",
        "target_code",
        "affected_onts",
        "affected_subscribers",
        "affected_percent",
        "user",
        "created_at",
    )

    list_filter = (
        "fault_type",
        "created_at",
    )

    search_fields = (
        "target_code",
        "target_name",
        "user__username",
    )

    readonly_fields = (
        "user",
        "fault_type",
        "target_id",
        "target_code",
        "target_name",
        "total_onts",
        "online_before",
        "online_after",
        "affected_onts",
        "affected_subscribers",
        "affected_percent",
        "result_data",
        "created_at",
    )

    list_per_page = 20

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False

    def has_delete_permission(self, request, obj=None):

        return False
