
from django.contrib import admin
from .models import Subscriber


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = (
        "code", "full_name", "phone",
        "area", "ont", "package_name", "status"
    )

    list_filter = ("area", "status")

    search_fields = (
        "code", "full_name", "phone", "address"
    )
