
from django.db import transaction
from django.utils import timezone

from .models import Incident, IncidentLog, Maintenance
from alerts.models import Alert


class IncidentError(Exception):

    pass


# =====================================
# KIỂM TRA QUYỀN
# =====================================

def require_permission(user, permission):

    if not user.has_perm(permission):

        raise IncidentError(
            "Bạn không có quyền thực hiện thao tác này."
        )


def require_assigned_user(incident, user):

    if user.is_superuser:
        return

    if incident.assigned_to_id != user.id:

        raise IncidentError(
            "Bạn không phải kỹ thuật viên được phân công."
        )


# =====================================
# GHI NHẬT KÝ
# =====================================

def write_log(
    incident,
    user,
    action,
    old_status="",
    new_status="",
    note=""
):

    return IncidentLog.objects.create(
        incident=incident,
        user=user,
        action=action,
        old_status=old_status,
        new_status=new_status,
        note=note
    )


# =====================================
# TẠO SỰ CỐ THỦ CÔNG
# =====================================

@transaction.atomic
def create_incident(form, user):

    require_permission(
        user,
        "incidents.add_incident"
    )

    if not form.is_valid():

        raise IncidentError(
            "Thông tin sự cố không hợp lệ."
        )

    incident = form.save(commit=False)

    incident.created_by = user
    incident.status = "new"

    incident.save()

    write_log(
        incident,
        user,
        action="Tạo phiếu sự cố",
        new_status="new"
    )

    return incident


# =====================================
# TẠO SỰ CỐ TỪ CẢNH BÁO
# =====================================

@transaction.atomic
def create_incident_from_alert(alert_id, user):

    require_permission(
        user,
        "incidents.add_incident"
    )

    require_permission(
        user,
        "alerts.view_alert"
    )

    alert = Alert.objects.select_for_update().get(
        pk=alert_id
    )

    if alert.status == "resolved":

        raise IncidentError(
            "Cảnh báo này đã được xử lý."
        )

    if alert.source == "simulation":

        raise IncidentError(
            "Không tạo phiếu vận hành từ cảnh báo mô phỏng."
        )

    if not alert.area_id:

        raise IncidentError(
            "Cảnh báo chưa có thông tin khu vực."
        )

    existing = Incident.objects.filter(
        alert=alert
    ).exclude(
        status__in=["resolved", "closed"]
    ).first()

    if existing:

        return existing, False

    priority_mapping = {
        "critical": "critical",
        "high": "high",
        "warning": "medium",
        "info": "low",
    }

    incident = Incident.objects.create(

        title=alert.title,

        description=alert.description,

        alert=alert,

        area=alert.area,

        device_type=alert.device_type,

        device_code=alert.device_code,

        priority=priority_mapping.get(
            alert.severity,
            "medium"
        ),

        affected_onts=alert.affected_onts,

        created_by=user,

        status="new"
    )

    write_log(
        incident,
        user,
        action="Tạo sự cố từ cảnh báo",
        new_status="new",
        note=f"Cảnh báo ID: {alert.id}"
    )

    return incident, True


# =====================================
# PHÂN CÔNG KỸ THUẬT VIÊN
# =====================================

@transaction.atomic
def assign_incident(
    incident_id,
    technician,
    user,
    note=""
):

    require_permission(
        user,
        "incidents.change_incident"
    )

    if not user.is_superuser:

        raise IncidentError(
            "Chỉ quản trị viên được phân công sự cố."
        )

    incident = Incident.objects.select_for_update().get(
        pk=incident_id
    )

    if incident.status not in ["new", "assigned"]:

        raise IncidentError(
            "Không thể phân công ở trạng thái hiện tại."
        )

    if not technician.is_active or not technician.is_staff:

        raise IncidentError(
            "Tài khoản kỹ thuật viên không hợp lệ."
        )

    if not technician.has_perm("incidents.change_incident"):

        raise IncidentError(
            "Kỹ thuật viên chưa có quyền xử lý sự cố."
        )

    old_status = incident.status

    incident.assigned_to = technician

    incident.status = "assigned"

    incident.save()

    write_log(
        incident,
        user,
        action="Phân công kỹ thuật viên",
        old_status=old_status,
        new_status="assigned",
        note=f"Kỹ thuật viên: {technician.username}. {note}"
    )

    return incident


# =====================================
# BẮT ĐẦU XỬ LÝ
# =====================================

@transaction.atomic
def start_incident(incident_id, user):

    require_permission(
        user,
        "incidents.change_incident"
    )

    incident = Incident.objects.select_for_update().get(
        pk=incident_id
    )

    require_assigned_user(incident, user)

    if incident.status != "assigned":

        raise IncidentError(
            "Sự cố chưa được phân công hoặc đã bắt đầu."
        )

    incident.status = "in_progress"

    incident.started_at = timezone.now()

    incident.save()

    write_log(
        incident,
        user,
        action="Bắt đầu xử lý",
        old_status="assigned",
        new_status="in_progress"
    )

    return incident


# =====================================
# KHẮC PHỤC SỰ CỐ
# =====================================

@transaction.atomic
def resolve_incident(
    incident_id,
    root_cause,
    resolution,
    user
):

    require_permission(
        user,
        "incidents.change_incident"
    )

    incident = Incident.objects.select_for_update().get(
        pk=incident_id
    )

    require_assigned_user(incident, user)

    if incident.status != "in_progress":

        raise IncidentError(
            "Sự cố chưa ở trạng thái đang xử lý."
        )

    if not root_cause.strip() or not resolution.strip():

        raise IncidentError(
            "Phải nhập nguyên nhân và phương án khắc phục."
        )

    incident.root_cause = root_cause.strip()

    incident.resolution = resolution.strip()

    incident.status = "resolved"

    incident.resolved_at = timezone.now()

    incident.save()

    write_log(
        incident,
        user,
        action="Khắc phục sự cố",
        old_status="in_progress",
        new_status="resolved",
        note=resolution
    )

    return incident


# =====================================
# ĐÓNG SỰ CỐ
# =====================================

@transaction.atomic
def close_incident(incident_id, user):

    require_permission(
        user,
        "incidents.change_incident"
    )

    if not user.is_superuser:

        raise IncidentError(
            "Chỉ quản trị viên được đóng sự cố."
        )

    incident = Incident.objects.select_for_update().get(
        pk=incident_id
    )

    if incident.status != "resolved":

        raise IncidentError(
            "Sự cố chưa được khắc phục."
        )

    incident.status = "closed"

    incident.closed_at = timezone.now()

    incident.save()

    write_log(
        incident,
        user,
        action="Đóng sự cố",
        old_status="resolved",
        new_status="closed"
    )

    return incident


# =====================================
# TẠO LỊCH BẢO TRÌ
# =====================================

@transaction.atomic
def create_maintenance(form, user):

    require_permission(
        user,
        "incidents.add_maintenance"
    )

    if not form.is_valid():

        raise IncidentError(
            "Thông tin bảo trì không hợp lệ."
        )

    maintenance = form.save(commit=False)

    maintenance.status = "scheduled"

    maintenance.save()

    return maintenance


# =====================================
# BẮT ĐẦU BẢO TRÌ
# =====================================

@transaction.atomic
def start_maintenance(maintenance_id, user):

    require_permission(
        user,
        "incidents.change_maintenance"
    )

    maintenance = Maintenance.objects.select_for_update().get(
        pk=maintenance_id
    )

    if (
        not user.is_superuser
        and maintenance.assigned_to_id != user.id
    ):

        raise IncidentError(
            "Bạn không được phân công công việc này."
        )

    if maintenance.status != "scheduled":

        raise IncidentError(
            "Không thể bắt đầu bảo trì."
        )

    maintenance.status = "in_progress"

    maintenance.actual_start = timezone.now()

    maintenance.save()

    return maintenance


# =====================================
# HOÀN THÀNH BẢO TRÌ
# =====================================

@transaction.atomic
def complete_maintenance(
    maintenance_id,
    result,
    user
):

    require_permission(
        user,
        "incidents.change_maintenance"
    )

    maintenance = Maintenance.objects.select_for_update().get(
        pk=maintenance_id
    )

    if (
        not user.is_superuser
        and maintenance.assigned_to_id != user.id
    ):

        raise IncidentError(
            "Bạn không được phân công công việc này."
        )

    if maintenance.status != "in_progress":

        raise IncidentError(
            "Công việc chưa được bắt đầu."
        )

    if not result.strip():

        raise IncidentError(
            "Vui lòng nhập kết quả bảo trì."
        )

    maintenance.result = result.strip()

    maintenance.actual_end = timezone.now()

    maintenance.status = "completed"

    maintenance.save()

    return maintenance


# =====================================
# HỦY LỊCH BẢO TRÌ
# =====================================

@transaction.atomic
def cancel_maintenance(maintenance_id, user):

    require_permission(
        user,
        "incidents.change_maintenance"
    )

    if not user.is_superuser:

        raise IncidentError(
            "Chỉ quản trị viên được hủy lịch bảo trì."
        )

    maintenance = Maintenance.objects.select_for_update().get(
        pk=maintenance_id
    )

    if maintenance.status != "scheduled":

        raise IncidentError(
            "Chỉ được hủy công việc chưa bắt đầu."
        )

    maintenance.status = "cancelled"

    maintenance.save()

    return maintenance
