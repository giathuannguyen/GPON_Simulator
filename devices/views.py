
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.http import Http404
from django.contrib import messages

from .models import (
    Area, OLT, PONPort, ODF,
    ODFPort, Splitter, SplitterPort, ONT
)

from .forms import (
    AreaForm, OLTForm, PONPortForm,
    ODFForm, ODFPortForm, SplitterForm,
    SplitterPortForm, ONTForm
)

from subscribers.models import Subscriber
from subscribers.forms import SubscriberForm

from topology.models import FiberSegment
from topology.forms import FiberSegmentForm


# ==========================================
# CẤU HÌNH CÁC ĐỐI TƯỢNG QUẢN LÝ
# ==========================================

DEVICE_CONFIG = {
    "area": (Area, AreaForm, "Khu vực"),

    "olt": (OLT, OLTForm, "Thiết bị OLT"),

    "pon": (PONPort, PONPortForm, "Cổng PON"),

    "odf": (ODF, ODFForm, "Thiết bị ODF"),

    "odf-port": (
        ODFPort, ODFPortForm, "Cổng ODF"
    ),

    "splitter": (
        Splitter, SplitterForm, "Bộ chia quang"
    ),

    "splitter-port": (
        SplitterPort, SplitterPortForm, "Cổng Splitter"
    ),

    "ont": (ONT, ONTForm, "Thiết bị ONT"),

    "subscriber": (
        Subscriber, SubscriberForm, "Quản lý thuê bao"
    ),

    "fiber": (
        FiberSegment, FiberSegmentForm, "Tuyến cáp quang"
    ),
}


# ==========================================
# CÁC HÀM HỖ TRỢ
# ==========================================

def get_config(device_type):

    if device_type not in DEVICE_CONFIG:
        raise Http404("Loại thiết bị không tồn tại.")

    return DEVICE_CONFIG[device_type]


def has_permission(request, model, action):

    permission = (
        f"{model._meta.app_label}."
        f"{action}_{model._meta.model_name}"
    )

    return request.user.has_perm(permission)


def check_permission(request, model, action):

    if not has_permission(request, model, action):
        raise PermissionDenied


def get_fields(model):

    return [
        field for field in model._meta.fields
        if field.name not in [
            "id", "created_at", "updated_at"
        ]
    ]


def get_value(obj, field):

    display = getattr(
        obj,
        f"get_{field.name}_display",
        None
    )

    if callable(display):
        return display()

    value = getattr(obj, field.name)

    return value if value is not None else "—"


# ==========================================
# DANH SÁCH VÀ TÌM KIẾM
# ==========================================

@login_required
def device_list(request, device_type):

    model, form_class, title = get_config(device_type)

    check_permission(request, model, "view")

    queryset = model.objects.all().order_by("id")

    keyword = request.GET.get("q", "").strip()

    status = request.GET.get("status", "")

    fields = get_fields(model)

    field_names = [
        field.name for field in fields
    ]

    # Tìm kiếm

    if keyword:

        query = Q()

        for name in [
            "code",
            "name",
            "serial_number",
            "full_name",
            "phone",
            "address"
        ]:

            if name in field_names:

                query |= Q(**{
                    f"{name}__icontains": keyword
                })

        if model == PONPort:

            query |= Q(
                olt__code__icontains=keyword
            )

        elif model == ODFPort:

            query |= Q(
                odf__code__icontains=keyword
            )

        elif model == SplitterPort:

            query |= Q(
                splitter__code__icontains=keyword
            )

        queryset = queryset.filter(query)

    # Lọc trạng thái

    if status and "status" in field_names:

        queryset = queryset.filter(
            status=status
        )

    status_choices = (
        model._meta.get_field("status").choices
        if "status" in field_names else []
    )

    # Các cột hiển thị

    column_config = {
        "area": [
            "code", "name", "address"
        ],

        "olt": [
            "code", "name", "area",
            "ip_address", "status"
        ],

        "ont": [
            "code", "name", "area",
            "serial_number", "status"
        ],

        "subscriber": [
            "code", "full_name", "phone",
            "area", "status"
        ],

        "fiber": [
            "code", "name", "fiber_type",
            "length_km", "status"
        ],
    }

    selected_fields = column_config.get(device_type)

    if selected_fields:

        columns = [
            model._meta.get_field(name)
            for name in selected_fields
        ]

    else:

        columns = fields[:5]

    # Phân trang

    paginator = Paginator(queryset, 10)

    page = paginator.get_page(
        request.GET.get("page")
    )

    rows = []

    for obj in page.object_list:

        rows.append({
            "id": obj.pk,
            "values": [
                get_value(obj, field)
                for field in columns
            ]
        })

    context = {
        "title": title,

        "device_type": device_type,

        "columns": [
            field.verbose_name
            for field in columns
        ],

        "rows": rows,

        "page": page,

        "keyword": keyword,

        "status": status,

        "status_choices": status_choices,

        "has_status": "status" in field_names,

        "total": paginator.count,

        "can_add": has_permission(
            request, model, "add"
        ),

        "can_change": has_permission(
            request, model, "change"
        ),

        "can_delete": has_permission(
            request, model, "delete"
        ),
    }

    return render(
        request,
        "devices/list.html",
        context
    )


# ==========================================
# THÊM MỚI
# ==========================================

@login_required
def device_create(request, device_type):

    model, form_class, title = get_config(device_type)

    check_permission(request, model, "add")

    form = form_class(
        request.POST
        if request.method == "POST"
        else None
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Thêm dữ liệu thành công."
        )

        return redirect(
            "devices:list",
            device_type=device_type
        )

    return render(
        request,
        "devices/form.html",
        {
            "form": form,
            "title": f"Thêm {title}",
            "device_type": device_type,
        }
    )


# ==========================================
# CẬP NHẬT
# ==========================================

@login_required
def device_update(request, device_type, pk):

    model, form_class, title = get_config(device_type)

    check_permission(request, model, "change")

    obj = get_object_or_404(model, pk=pk)

    form = form_class(
        request.POST
        if request.method == "POST"
        else None,
        instance=obj
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Cập nhật thành công."
        )

        return redirect(
            "devices:list",
            device_type=device_type
        )

    return render(
        request,
        "devices/form.html",
        {
            "form": form,
            "title": f"Cập nhật {title}",
            "device_type": device_type,
        }
    )


# ==========================================
# XEM CHI TIẾT
# ==========================================

@login_required
def device_detail(request, device_type, pk):

    model, form_class, title = get_config(device_type)

    check_permission(request, model, "view")

    obj = get_object_or_404(model, pk=pk)

    details = [
        {
            "label": field.verbose_name,
            "value": get_value(obj, field)
        }
        for field in get_fields(model)
    ]

    # Hiển thị suy hao tuyến cáp quang

    if model == FiberSegment:

        details.extend([
            {
                "label": "Suy hao Downstream (1490 nm)",
                "value": f"{obj.downstream_loss:.3f} dB"
            },

            {
                "label": "Suy hao Upstream (1310 nm)",
                "value": f"{obj.upstream_loss:.3f} dB"
            }
        ])

    return render(
        request,
        "devices/detail.html",
        {
            "title": title,
            "object": obj,
            "details": details,
            "device_type": device_type,
        }
    )


# ==========================================
# XÓA DỮ LIỆU
# ==========================================

@login_required
def device_delete(request, device_type, pk):

    model, form_class, title = get_config(device_type)

    check_permission(request, model, "delete")

    obj = get_object_or_404(model, pk=pk)

    if request.method == "POST":

        try:

            obj.delete()

            messages.success(
                request,
                "Xóa dữ liệu thành công."
            )

        except ProtectedError:

            messages.error(
                request,
                "Không thể xóa vì dữ liệu đang có liên kết."
            )

        return redirect(
            "devices:list",
            device_type=device_type
        )

    return render(
        request,
        "devices/confirm_delete.html",
        {
            "object": obj,
            "title": title,
            "device_type": device_type,
        }
    )
