
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.core.exceptions import PermissionDenied

from incidents.models import Incident, Maintenance


User = get_user_model()


class AccountError(Exception):

    pass


def require_admin(user):

    if not user.is_authenticated or not user.is_superuser:

        raise PermissionDenied(
            "Chỉ quản trị viên được quản lý tài khoản."
        )


# =====================================
# TẠO KỸ THUẬT VIÊN
# =====================================

@transaction.atomic
def create_technician(form, admin_user):

    require_admin(admin_user)

    if not form.is_valid():

        raise AccountError(
            "Thông tin tài khoản không hợp lệ."
        )

    group = Group.objects.filter(
        name="Technician"
    ).first()

    if group is None:

        raise AccountError(
            "Chưa khởi tạo nhóm quyền Technician."
        )

    technician = form.save(commit=False)

    technician.is_staff = True
    technician.is_superuser = False
    technician.is_active = True

    technician.save()

    technician.groups.set([group])

    technician.user_permissions.clear()

    return technician


# =====================================
# CẬP NHẬT KỸ THUẬT VIÊN
# =====================================

@transaction.atomic
def update_technician(form, admin_user):

    require_admin(admin_user)

    technician = User.objects.select_for_update().get(
        pk=form.instance.pk
    )

    if technician.is_superuser:

        raise AccountError(
            "Không được chỉnh sửa tài khoản quản trị."
        )

    if not technician.groups.filter(
        name="Technician"
    ).exists():

        raise AccountError(
            "Tài khoản không thuộc nhóm kỹ thuật viên."
        )

    if not form.is_valid():

        raise AccountError(
            "Thông tin tài khoản không hợp lệ."
        )

    new_active = form.cleaned_data["is_active"]

    if not new_active:

        has_incidents = Incident.objects.filter(
            assigned_to=technician,
            status__in=["assigned", "in_progress"]
        ).exists()

        has_maintenance = Maintenance.objects.filter(
            assigned_to=technician,
            status__in=["scheduled", "in_progress"]
        ).exists()

        if has_incidents or has_maintenance:

            raise AccountError(
                "Kỹ thuật viên vẫn còn công việc chưa hoàn thành."
            )

    technician.first_name = form.cleaned_data["first_name"]

    technician.last_name = form.cleaned_data["last_name"]

    technician.email = form.cleaned_data["email"]

    technician.is_active = new_active

    technician.save(
        update_fields=[
            "first_name",
            "last_name",
            "email",
            "is_active",
        ]
    )

    return technician
