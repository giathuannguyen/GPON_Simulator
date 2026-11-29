
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count

from devices.models import Area, OLT, ODF, Splitter, ONT
from subscribers.models import Subscriber
from topology.models import FiberSegment, Connection
from alerts.models import Alert


@login_required
def index(request):

    # =====================================
    # THỐNG KÊ CẢNH BÁO
    # =====================================

    alert_total = 0
    alert_pending = 0
    alert_critical = 0
    alert_resolved = 0
    recent_alerts = []

    if request.user.has_perm("alerts.view_alert"):

        alert_total = Alert.objects.count()

        alert_pending = Alert.objects.exclude(
            status="resolved"
        ).count()

        alert_critical = Alert.objects.filter(
            severity="critical"
        ).exclude(
            status="resolved"
        ).count()

        alert_resolved = Alert.objects.filter(
            status="resolved"
        ).count()

        recent_alerts = Alert.objects.select_related(
            "area"
        ).exclude(
            status="resolved"
        ).order_by("-created_at")[:5]

    # =====================================
    # THỐNG KÊ HỆ THỐNG GPON
    # =====================================

    context = {

        # Thống kê cảnh báo

        "alert_total": alert_total,
        "alert_pending": alert_pending,
        "alert_critical": alert_critical,
        "alert_resolved": alert_resolved,
        "recent_alerts": recent_alerts,

        # Thống kê hạ tầng

        "total_areas": Area.objects.count(),
        "total_olts": OLT.objects.count(),
        "total_odfs": ODF.objects.count(),
        "total_splitters": Splitter.objects.count(),
        "total_onts": ONT.objects.count(),
        "total_subscribers": Subscriber.objects.count(),
        "total_fibers": FiberSegment.objects.count(),
        "total_connections": Connection.objects.count(),

        # Thống kê trạng thái ONT

        "active_onts": ONT.objects.filter(
            status="active"
        ).count(),

        "fault_onts": ONT.objects.filter(
            status="fault"
        ).count(),

        "maintenance_onts": ONT.objects.filter(
            status="maintenance"
        ).count(),

        "inactive_onts": ONT.objects.filter(
            status="inactive"
        ).count(),

        # Thống kê thuê bao theo khu vực

        "area_statistics": list(
            Subscriber.objects.values("area__name")
            .annotate(total=Count("id"))
            .order_by("-total")
        ),

    }

    return render(
        request,
        "dashboard/index.html",
        context
    )
