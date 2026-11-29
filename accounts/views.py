
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib import messages

from incidents.models import Incident, Maintenance

from .forms import (
    TechnicianCreateForm,
    TechnicianUpdateForm,
    UserPasswordChangeForm,
)

from .services import (
    require_admin,
    create_technician,
    update_technician,
    AccountError,
)


User = get_user_model()


# =====================================
# ĐĂNG NHẬP VÀ ĐĂNG XUẤT
# =====================================

class UserLoginView(LoginView):

    template_name = "accounts/login.html"

    redirect_authenticated_user = True


class UserLogoutView(LogoutView):

    next_page = "/accounts/login/"


# =====================================
# DANH SÁCH TÀI KHOẢN
# =====================================

@login_required
def user_list(request):

    require_admin(request.user)

    queryset = User.objects.prefetch_related(
        "groups"
    ).order_by("username")

    stats = {
        "total": User.objects.count(),

        "admins": User.objects.filter(
            is_superuser=True
        ).count(),

        "technicians": User.objects.filter(
            groups__name="Technician",
            is_superuser=False
        ).distinct().count(),

        "active": User.objects.filter(
            is_active=True
        ).count(),
    }

    keyword = request.GET.get("q", "").strip()

    role = request.GET.get("role", "")

    status = request.GET.get("status", "")

    if keyword:

        queryset = queryset.filter(
            Q(username__icontains=keyword)
            | Q(first_name__icontains=keyword)
            | Q(last_name__icontains=keyword)
            | Q(email__icontains=keyword)
        )

    if role == "admin":

        queryset = queryset.filter(
            is_superuser=True
        )

    elif role == "technician":

        queryset = queryset.filter(
            groups__name="Technician",
            is_superuser=False
        )

    if status == "active":

        queryset = queryset.filter(is_active=True)

    elif status == "inactive":

        queryset = queryset.filter(is_active=False)

    page = Paginator(
        queryset.distinct(),
        10
    ).get_page(request.GET.get("page"))

    return render(
        request,
        "accounts/user_list.html",
        {
            "page": page,
            "stats": stats,
            "keyword": keyword,
            "role": role,
            "status": status,
        }
    )


# =====================================
# TẠO TÀI KHOẢN KỸ THUẬT VIÊN
# =====================================

@login_required
def user_create(request):

    require_admin(request.user)

    form = TechnicianCreateForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        try:

            technician = create_technician(
                form,
                request.user
            )

            messages.success(
                request,
                f"Đã tạo tài khoản {technician.username}."
            )

            return redirect(
                "accounts:user_detail",
                pk=technician.pk
            )

        except AccountError as error:

            messages.error(request, str(error))

    return render(
        request,
        "accounts/user_form.html",
        {
            "form": form,
            "title": "Thêm kỹ thuật viên",
            "submit_label": "Tạo tài khoản",
        }
    )


# =====================================
# CHI TIẾT TÀI KHOẢN
# =====================================

@login_required
def user_detail(request, pk):

    require_admin(request.user)

    account = get_object_or_404(
        User.objects.prefetch_related("groups"),
        pk=pk
    )

    incidents = Incident.objects.filter(
        assigned_to=account
    )

    maintenance = Maintenance.objects.filter(
        assigned_to=account
    )

    is_technician = (
        not account.is_superuser
        and account.groups.filter(
            name="Technician"
        ).exists()
    )

    stats = {

        "total_incidents": incidents.count(),

        "pending_incidents": incidents.filter(
            status__in=["assigned", "in_progress"]
        ).count(),

        "completed_incidents": incidents.filter(
            status__in=["resolved", "closed"]
        ).count(),

        "total_maintenance": maintenance.count(),

        "completed_maintenance": maintenance.filter(
            status="completed"
        ).count(),
    }

    return render(
        request,
        "accounts/user_detail.html",
        {
            "account": account,
            "stats": stats,
            "is_technician": is_technician,
            "recent_incidents": incidents[:5],
            "recent_maintenance": maintenance[:5],
        }
    )


# =====================================
# CẬP NHẬT KỸ THUẬT VIÊN
# =====================================

@login_required
def user_update(request, pk):

    require_admin(request.user)

    account = get_object_or_404(
        User.objects.filter(
            is_superuser=False,
            groups__name="Technician"
        ),
        pk=pk
    )

    form = TechnicianUpdateForm(
        request.POST if request.method == "POST" else None,
        instance=account
    )

    if request.method == "POST" and form.is_valid():

        try:

            update_technician(
                form,
                request.user
            )

            messages.success(
                request,
                "Cập nhật tài khoản thành công."
            )

            return redirect(
                "accounts:user_detail",
                pk=account.pk
            )

        except AccountError as error:

            messages.error(request, str(error))

    return render(
        request,
        "accounts/user_form.html",
        {
            "form": form,
            "title": f"Cập nhật tài khoản {account.username}",
            "submit_label": "Lưu thay đổi",
        }
    )


# =====================================
# ĐỔI MẬT KHẨU CÁ NHÂN
# =====================================

@login_required
def password_change(request):

    form = UserPasswordChangeForm(
        user=request.user,
        data=request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        user = form.save()

        update_session_auth_hash(
            request,
            user
        )

        messages.success(
            request,
            "Đổi mật khẩu thành công."
        )

        return redirect("dashboard:index")

    return render(
        request,
        "accounts/password_change.html",
        {"form": form}
    )
