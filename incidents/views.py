
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q

from alerts.models import Alert

from .models import Incident, Maintenance

from .forms import (
    IncidentForm,
    IncidentAssignForm,
    IncidentResolveForm,
    MaintenanceForm,
    MaintenanceCompleteForm,
)

from .services import (
    IncidentError,
    create_incident,
    create_incident_from_alert,
    assign_incident,
    start_incident,
    resolve_incident,
    close_incident,
    create_maintenance,
    start_maintenance,
    complete_maintenance,
    cancel_maintenance,
)


# =====================================
# PHÂN QUYỀN DỮ LIỆU
# =====================================

def incident_queryset(user):

    queryset = Incident.objects.select_related(
        "area", "alert", "assigned_to", "created_by"
    )

    if not user.is_superuser:
        queryset = queryset.filter(
            Q(assigned_to=user) | Q(created_by=user)
        )

    return queryset


def maintenance_queryset(user):

    queryset = Maintenance.objects.select_related(
        "area", "assigned_to"
    )

    if not user.is_superuser:
        queryset = queryset.filter(assigned_to=user)

    return queryset


# =====================================
# DANH SÁCH SỰ CỐ
# =====================================

@login_required
@permission_required("incidents.view_incident", raise_exception=True)
def index(request):

    queryset = incident_queryset(request.user)

    stats = {
        "total": queryset.count(),
        "new": queryset.filter(status="new").count(),
        "processing": queryset.filter(
            status__in=["assigned", "in_progress"]
        ).count(),
        "completed": queryset.filter(
            status__in=["resolved", "closed"]
        ).count(),
    }

    keyword = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    priority = request.GET.get("priority", "")

    if keyword:
        queryset = queryset.filter(
            Q(code__icontains=keyword)
            | Q(title__icontains=keyword)
            | Q(device_code__icontains=keyword)
        )

    if status in dict(Incident.STATUS_CHOICES):
        queryset = queryset.filter(status=status)

    if priority in dict(Incident.PRIORITY_CHOICES):
        queryset = queryset.filter(priority=priority)

    page = Paginator(queryset, 10).get_page(
        request.GET.get("page")
    )

    return render(request, "incidents/index.html", {
        "page": page,
        "stats": stats,
        "keyword": keyword,
        "status": status,
        "priority": priority,
        "status_choices": Incident.STATUS_CHOICES,
        "priority_choices": Incident.PRIORITY_CHOICES,
    })


# =====================================
# TẠO PHIẾU SỰ CỐ
# =====================================

@login_required
@permission_required("incidents.view_incident", raise_exception=True)
@permission_required("incidents.add_incident", raise_exception=True)
def create(request):

    form = IncidentForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        try:
            incident = create_incident(form, request.user)

            messages.success(
                request,
                "Tạo phiếu sự cố thành công."
            )

            return redirect("incidents:detail", pk=incident.pk)

        except IncidentError as error:
            messages.error(request, str(error))

    return render(request, "incidents/form.html", {
        "form": form,
        "title": "Tạo phiếu sự cố",
    })


# =====================================
# CHI TIẾT SỰ CỐ
# =====================================

@login_required
@permission_required("incidents.view_incident", raise_exception=True)
def detail(request, pk):

    incident = get_object_or_404(
        incident_queryset(request.user),
        pk=pk
    )

    can_process = (
        request.user.has_perm("incidents.change_incident")
        and (
            request.user.is_superuser
            or incident.assigned_to_id == request.user.id
        )
    )

    return render(request, "incidents/detail.html", {
        "incident": incident,
        "logs": incident.logs.select_related("user").all(),
        "assign_form": IncidentAssignForm(),
        "resolve_form": IncidentResolveForm(),
        "can_process": can_process,
    })


# =====================================
# TẠO SỰ CỐ TỪ CẢNH BÁO
# =====================================

@login_required
@permission_required("incidents.view_incident", raise_exception=True)
@permission_required("incidents.add_incident", raise_exception=True)
@permission_required("alerts.view_alert", raise_exception=True)
@require_POST
def from_alert(request, alert_id):

    alert = get_object_or_404(Alert, pk=alert_id)

    try:
        incident, created = create_incident_from_alert(
            alert.id,
            request.user
        )

        if created:
            messages.success(
                request,
                "Đã tạo phiếu sự cố từ cảnh báo."
            )
        else:
            messages.info(
                request,
                "Cảnh báo đã có phiếu sự cố đang xử lý."
            )

        if incident_queryset(request.user).filter(
            pk=incident.pk
        ).exists():
            return redirect("incidents:detail", pk=incident.pk)

    except (IncidentError, Alert.DoesNotExist) as error:
        messages.error(request, str(error))

    return redirect("alerts:detail", pk=alert.id)


# =====================================
# XỬ LÝ CÁC HÀNH ĐỘNG SỰ CỐ
# =====================================

@login_required
@permission_required("incidents.view_incident", raise_exception=True)
@permission_required("incidents.change_incident", raise_exception=True)
@require_POST
def action(request, pk):

    incident = get_object_or_404(
        incident_queryset(request.user),
        pk=pk
    )

    action_type = request.POST.get("action")

    try:

        if action_type == "assign":

            form = IncidentAssignForm(request.POST)

            if not form.is_valid():
                raise IncidentError(
                    "Thông tin phân công không hợp lệ."
                )

            assign_incident(
                incident.id,
                form.cleaned_data["assigned_to"],
                request.user,
                form.cleaned_data["note"]
            )

            messages.success(request, "Đã phân công kỹ thuật viên.")

        elif action_type == "start":

            start_incident(incident.id, request.user)

            messages.success(request, "Đã bắt đầu xử lý sự cố.")

        elif action_type == "resolve":

            form = IncidentResolveForm(request.POST)

            if not form.is_valid():
                raise IncidentError(
                    "Vui lòng nhập nguyên nhân và phương án khắc phục."
                )

            resolve_incident(
                incident.id,
                form.cleaned_data["root_cause"],
                form.cleaned_data["resolution"],
                request.user
            )

            messages.success(request, "Đã ghi nhận khắc phục sự cố.")

        elif action_type == "close":

            close_incident(incident.id, request.user)

            messages.success(request, "Đã đóng phiếu sự cố.")

        else:

            raise IncidentError("Hành động không hợp lệ.")

    except (IncidentError, Incident.DoesNotExist) as error:

        messages.error(request, str(error))

    return redirect("incidents:detail", pk=pk)


# =====================================
# DANH SÁCH BẢO TRÌ
# =====================================

@login_required
@permission_required("incidents.view_maintenance", raise_exception=True)
def maintenance(request):

    queryset = maintenance_queryset(request.user)

    stats = {
        "total": queryset.count(),
        "scheduled": queryset.filter(
            status="scheduled"
        ).count(),
        "processing": queryset.filter(
            status="in_progress"
        ).count(),
        "completed": queryset.filter(
            status="completed"
        ).count(),
    }

    keyword = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")

    if keyword:
        queryset = queryset.filter(
            Q(code__icontains=keyword)
            | Q(title__icontains=keyword)
            | Q(device_code__icontains=keyword)
        )

    if status in dict(Maintenance.STATUS_CHOICES):
        queryset = queryset.filter(status=status)

    page = Paginator(queryset, 10).get_page(
        request.GET.get("page")
    )

    return render(request, "incidents/maintenance.html", {
        "page": page,
        "stats": stats,
        "keyword": keyword,
        "status": status,
        "status_choices": Maintenance.STATUS_CHOICES,
    })


# =====================================
# TẠO LỊCH BẢO TRÌ
# =====================================

@login_required
@permission_required("incidents.view_maintenance", raise_exception=True)
@permission_required("incidents.add_maintenance", raise_exception=True)
def maintenance_create(request):

    form = MaintenanceForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        try:

            create_maintenance(form, request.user)

            messages.success(
                request,
                "Tạo lịch bảo trì thành công."
            )

            return redirect("incidents:maintenance")

        except IncidentError as error:

            messages.error(request, str(error))

    return render(
        request,
        "incidents/maintenance_form.html",
        {"form": form}
    )


# =====================================
# CHI TIẾT BẢO TRÌ
# =====================================

@login_required
@permission_required("incidents.view_maintenance", raise_exception=True)
def maintenance_detail(request, pk):

    task = get_object_or_404(
        maintenance_queryset(request.user),
        pk=pk
    )

    return render(
        request,
        "incidents/maintenance_detail.html",
        {
            "task": task,
            "complete_form": MaintenanceCompleteForm(),
        }
    )


# =====================================
# XỬ LÝ BẢO TRÌ
# =====================================

@login_required
@permission_required("incidents.view_maintenance", raise_exception=True)
@permission_required("incidents.change_maintenance", raise_exception=True)
@require_POST
def maintenance_action(request, pk):

    task = get_object_or_404(
        maintenance_queryset(request.user),
        pk=pk
    )

    action_type = request.POST.get("action")

    try:

        if action_type == "start":

            start_maintenance(task.id, request.user)

            messages.success(request, "Đã bắt đầu bảo trì.")

        elif action_type == "complete":

            form = MaintenanceCompleteForm(request.POST)

            if not form.is_valid():
                raise IncidentError(
                    "Vui lòng nhập kết quả bảo trì."
                )

            complete_maintenance(
                task.id,
                form.cleaned_data["result"],
                request.user
            )

            messages.success(request, "Đã hoàn thành bảo trì.")

        elif action_type == "cancel":

            cancel_maintenance(task.id, request.user)

            messages.success(request, "Đã hủy lịch bảo trì.")

        else:

            raise IncidentError("Hành động không hợp lệ.")

    except (IncidentError, Maintenance.DoesNotExist) as error:

        messages.error(request, str(error))

    return redirect("incidents:maintenance_detail", pk=pk)
