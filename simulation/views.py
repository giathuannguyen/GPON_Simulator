
from django.shortcuts import render
from django.contrib.auth.decorators import (
    login_required,
    permission_required
)

from devices.models import ONT

from .services import (
    calculate_optical_budget,
    OpticalBudgetError
)


@login_required
@permission_required(
    (
        "devices.view_ont",
        "topology.view_networknode",
        "topology.view_connection",
        "topology.view_fibersegment"
    ),
    raise_exception=True
)
def optical_budget(request):

    onts = ONT.objects.all().order_by("code")

    result = None
    error = None

    ont_id = request.GET.get("ont", "")
    margin = request.GET.get("margin", "3")
    optical_class = request.GET.get("class", "B+")

    budgets = {
        "B+": (13.0, 28.0),
        "C+": (17.0, 32.0)
    }

    if ont_id:

        try:

            margin_value = float(margin)

            if not 0 <= margin_value <= 10:
                raise ValueError(
                    "Dự phòng phải từ 0 đến 10 dB."
                )

            if optical_class not in budgets:
                raise ValueError(
                    "Lớp quang không hợp lệ."
                )

            if not onts.filter(pk=int(ont_id)).exists():
                raise ValueError(
                    "Thiết bị ONT không tồn tại."
                )

            budget_min, budget_max = budgets[
                optical_class
            ]

            result = calculate_optical_budget(
                ont_id=int(ont_id),
                margin=margin_value,
                budget_min=budget_min,
                budget_max=budget_max
            )

        except (ValueError, OpticalBudgetError) as exc:

            error = str(exc)

    return render(
        request,
        "simulation/optical_budget.html",
        {
            "onts": onts,
            "selected_ont": ont_id,
            "margin": margin,
            "optical_class": optical_class,
            "result": result,
            "error": error
        }
    )

# ==========================================
# MÔ PHỎNG SỰ CỐ MẠNG GPON
# ==========================================

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from devices.models import OLT, ODF, Splitter, ONT
from topology.models import FiberSegment

from simulation.fault_services import (
    simulate_fault,
    FaultSimulationError,
)


FAULT_OPTIONS = {
    "fiber": FiberSegment,
    "olt": OLT,
    "odf": ODF,
    "splitter": Splitter,
    "ont": ONT,
}


@login_required
@permission_required(
    (
        "devices.view_olt",
        "devices.view_odf",
        "devices.view_splitter",
        "devices.view_ont",
        "topology.view_networknode",
        "topology.view_connection",
        "topology.view_fibersegment",
        "subscribers.view_subscriber",
    ),
    raise_exception=True
)
def fault_simulation(request):

    return render(
        request,
        "simulation/fault_simulation.html"
    )


@login_required
@permission_required(
    (
        "devices.view_olt",
        "devices.view_odf",
        "devices.view_splitter",
        "devices.view_ont",
        "topology.view_fibersegment",
    ),
    raise_exception=True
)
@require_GET
def fault_targets(request):

    fault_type = request.GET.get(
        "type", "fiber"
    )

    model = FAULT_OPTIONS.get(fault_type)

    if model is None:

        return JsonResponse(
            {
                "success": False,
                "error": "Loại sự cố không hợp lệ."
            },
            status=400
        )

    objects = model.objects.select_related(
        "area"
    ).order_by("code")

    targets = []

    for obj in objects:

        item = {
            "id": obj.id,
            "code": obj.code,
            "name": obj.name,
            "area": obj.area.name,
            "status": obj.status,
        }

        if fault_type == "fiber":

            item["fiber_type"] = (
                obj.get_fiber_type_display()
            )

            item["length"] = float(
                obj.length_km
            )

        targets.append(item)

    return JsonResponse({
        "success": True,
        "targets": targets,
    })

from django.views.decorators.http import require_POST
from .models import FaultSimulationHistory


@login_required
@permission_required(
    (
        "devices.view_olt",
        "devices.view_odf",
        "devices.view_splitter",
        "devices.view_ont",
        "topology.view_networknode",
        "topology.view_connection",
        "topology.view_fibersegment",
        "subscribers.view_subscriber",
        "simulation.add_faultsimulationhistory",
    ),
    raise_exception=True
)
@require_POST
def fault_result(request):

    fault_type = request.POST.get("type")

    target_id = request.POST.get("target")

    try:

        result = simulate_fault(
            fault_type,
            target_id
        )

        # Không lưu thông tin cá nhân của thuê bao
        # vào lịch sử JSON.

        safe_result = {
            key: value
            for key, value in result.items()
            if key != "subscribers"
        }

        history = FaultSimulationHistory.objects.create(

            user=request.user,

            fault_type=result["fault_type"],

            target_id=result["target_id"],

            target_code=result["target_code"],

            target_name=result["target_name"],

            total_onts=result["total_onts"],

            online_before=result["online_before"],

            online_after=result["online_after"],

            affected_onts=result["affected_onts"],

            affected_subscribers=result[
                "affected_subscribers"
            ],

            affected_percent=result[
                "affected_percent"
            ],

            result_data=safe_result,

        )

        return JsonResponse({

            "success": True,

            "history_id": history.id,

            "result": result,

        })

    except FaultSimulationError as error:

        return JsonResponse(

            {
                "success": False,
                "error": str(error),
            },

            status=400

        )

from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q


def visible_history(user):
    qs = FaultSimulationHistory.objects.all()
    return qs if user.is_superuser else qs.filter(user=user)


@login_required
@permission_required('simulation.view_faultsimulationhistory', raise_exception=True)
@require_GET
def fault_history(request):
    qs = visible_history(request.user)
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(target_code__icontains=q) | Q(target_name__icontains=q))
    page = Paginator(qs.order_by('-created_at', '-pk'), 10).get_page(request.GET.get('page'))
    return render(request, 'simulation/fault_history.html', {'page': page, 'q': q})


@login_required
@permission_required('simulation.view_faultsimulationhistory', raise_exception=True)
@require_GET
def fault_history_detail(request, pk):
    history = get_object_or_404(visible_history(request.user), pk=pk)
    return render(request, 'simulation/fault_history_detail.html', {'history': history})
# ==========================================
# QUẢN LÝ LỊCH SỬ MÔ PHỎNG
# ==========================================

from django.shortcuts import get_object_or_404, redirect
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib import messages

from alerts.models import Alert
from alerts.services import create_simulation_alert


def get_history_queryset(user):

    queryset = FaultSimulationHistory.objects.select_related(
        "user"
    ).all()

    if not user.is_superuser:

        queryset = queryset.filter(
            user=user
        )

    return queryset


@login_required
@permission_required(
    "simulation.view_faultsimulationhistory",
    raise_exception=True
)
@require_GET
def fault_history(request):

    histories = get_history_queryset(
        request.user
    )

    keyword = request.GET.get(
        "q", ""
    ).strip()

    fault_type = request.GET.get(
        "type", ""
    ).strip()

    if keyword:

        histories = histories.filter(

            Q(target_code__icontains=keyword)

            | Q(target_name__icontains=keyword)

            | Q(user__username__icontains=keyword)

        )

    if fault_type:

        histories = histories.filter(
            fault_type=fault_type
        )

    histories = histories.order_by(
        "-created_at"
    )

    paginator = Paginator(histories, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    context = {

        "page_obj": page_obj,

        "keyword": keyword,

        "selected_type": fault_type,

        "fault_types": (
            FaultSimulationHistory.FAULT_TYPES
        ),

        "total": paginator.count,

    }

    return render(
        request,
        "simulation/fault_history.html",
        context
    )


# ==========================================
# CHI TIẾT LỊCH SỬ MÔ PHỎNG
# ==========================================

@login_required
@permission_required(
    "simulation.view_faultsimulationhistory",
    raise_exception=True
)
@require_GET
def fault_history_detail(request, pk):

    history = get_object_or_404(

        get_history_queryset(request.user),

        pk=pk

    )

    can_view_alert = request.user.has_perm(
        "alerts.view_alert"
    )

    can_create_alert = (
        can_view_alert
        and request.user.has_perm(
            "alerts.add_alert"
        )
    )

    alert = None

    if can_view_alert:

        alert = Alert.objects.filter(

            alert_key=f"simulation:history:{history.pk}",

            source="simulation"

        ).first()

    context = {

        "history": history,

        "result": history.result_data,

        "alert": alert,

        "can_create_alert": can_create_alert,

    }

    return render(

        request,

        "simulation/fault_history_detail.html",

        context

    )


# ==========================================
# TẠO CẢNH BÁO MÔ PHỎNG
# ==========================================

@login_required
@permission_required(
    (
        "simulation.view_faultsimulationhistory",
        "alerts.view_alert",
        "alerts.add_alert",
    ),
    raise_exception=True
)
@require_POST
def fault_create_alert(request, pk):

    history = get_object_or_404(

        get_history_queryset(request.user),

        pk=pk

    )

    alert, created = create_simulation_alert(
        history
    )

    if created:

        messages.success(

            request,

            f"Đã tạo cảnh báo mô phỏng "
            f"cho {history.target_code}."

        )

    else:

        messages.info(

            request,

            "Lần mô phỏng này đã có cảnh báo. "
            "Hệ thống không tạo thêm cảnh báo trùng lặp."

        )

    return redirect(

        "simulation:fault_history_detail",

        pk=history.pk

    )