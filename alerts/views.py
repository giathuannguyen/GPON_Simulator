
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)

from django.views.decorators.http import require_POST

from django.contrib import messages

from django.core.paginator import Paginator

from django.db.models import Q

from django.utils import timezone

from .models import Alert

from .services import scan_network


@login_required
@permission_required(
    "alerts.view_alert",
    raise_exception=True
)
def index(request):

    keyword = request.GET.get("q", "").strip()

    severity = request.GET.get("severity", "")

    status = request.GET.get("status", "")

    queryset = Alert.objects.select_related(
        "area",
        "handled_by"
    )

    stats = {

        "total": Alert.objects.count(),

        "critical": Alert.objects.filter(
            severity="critical"
        ).exclude(
            status="resolved"
        ).count(),

        "pending": Alert.objects.exclude(
            status="resolved"
        ).count(),

        "resolved": Alert.objects.filter(
            status="resolved"
        ).count(),

    }

    if keyword:

        queryset = queryset.filter(

            Q(title__icontains=keyword)

            | Q(device_code__icontains=keyword)

            | Q(description__icontains=keyword)

        )

    if severity in dict(Alert.SEVERITY_CHOICES):

        queryset = queryset.filter(
            severity=severity
        )

    if status in dict(Alert.STATUS_CHOICES):

        queryset = queryset.filter(
            status=status
        )

    paginator = Paginator(queryset, 10)

    page = paginator.get_page(
        request.GET.get("page")
    )

    context = {

        "page": page,

        "stats": stats,

        "keyword": keyword,

        "severity": severity,

        "status": status,

        "severity_choices": Alert.SEVERITY_CHOICES,

        "status_choices": Alert.STATUS_CHOICES,

    }

    return render(
        request,
        "alerts/index.html",
        context
    )


@login_required
@permission_required(
    "alerts.view_alert",
    raise_exception=True
)
def detail(request, pk):

    alert = get_object_or_404(
        Alert.objects.select_related(
            "area",
            "handled_by"
        ),
        pk=pk
    )

    return render(

        request,

        "alerts/detail.html",

        {"alert": alert}

    )


@login_required
@permission_required(
    (
        "alerts.add_alert",
        "alerts.change_alert",
        "devices.view_olt",
        "devices.view_odf",
        "devices.view_splitter",
        "devices.view_ont",
        "topology.view_networknode",
        "topology.view_connection",
        "topology.view_fibersegment",
    ),
    raise_exception=True
)
@require_POST
def scan(request):

    result = scan_network()

    messages.success(

        request,

        f"Quét hoàn tất. "
        f"Phát hiện {result['detected']} điều kiện cảnh báo, "
        f"tạo mới {result['created']} cảnh báo."

    )

    if result["optical_errors"]:

        messages.warning(

            request,

            f"Có {result['optical_errors']} ONT "
            f"chưa tính được ngân sách quang."

        )

    return redirect("alerts:index")


@login_required
@permission_required(
    "alerts.change_alert",
    raise_exception=True
)
@require_POST
def acknowledge(request, pk):

    alert = get_object_or_404(Alert, pk=pk)

    if alert.status == "new":

        alert.status = "acknowledged"

        alert.handled_by = request.user

        alert.save()

        messages.success(
            request,
            "Đã tiếp nhận cảnh báo."
        )

    return redirect(
        "alerts:detail",
        pk=pk
    )


@login_required
@permission_required(
    "alerts.change_alert",
    raise_exception=True
)
@require_POST
def resolve(request, pk):

    alert = get_object_or_404(Alert, pk=pk)

    note = request.POST.get(
        "resolution_note", ""
    ).strip()

    if alert.status == "resolved":

        return redirect(
            "alerts:detail",
            pk=pk
        )

    if not note:

        messages.error(
            request,
            "Vui lòng nhập nội dung xử lý."
        )

        return redirect(
            "alerts:detail",
            pk=pk
        )

    alert.status = "resolved"

    alert.resolution_note = note

    alert.handled_by = request.user

    alert.resolved_at = timezone.now()

    alert.save()

    messages.success(
        request,
        "Đã cập nhật trạng thái xử lý cảnh báo."
    )

    return redirect(
        "alerts:detail",
        pk=pk
    )
