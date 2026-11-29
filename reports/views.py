
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.http import require_GET

from .services import (
    REPORT_TYPES,
    get_summary,
    get_report,
    export_excel,
)


# =====================================
# KIỂM TRA QUYỀN ADMIN
# =====================================

def require_admin(user):

    if not user.is_superuser:

        raise PermissionDenied(
            "Chỉ quản trị viên được truy cập báo cáo."
        )


# =====================================
# TRUNG TÂM BÁO CÁO
# =====================================

@login_required
@require_GET
def index(request):

    require_admin(request.user)

    summary = get_summary()

    report_icons = {
        "devices": "bi-router",
        "subscribers": "bi-people",
        "fiber": "bi-diagram-3",
        "optical": "bi-lightning-charge",
        "simulation": "bi-hdd-network",
        "alerts": "bi-bell",
        "incidents": "bi-tools",
        "maintenance": "bi-calendar-check",
        "technicians": "bi-person-gear",
    }

    report_descriptions = {
        "devices": "Thống kê thiết bị OLT, ODF, Splitter và ONT.",
        "subscribers": "Thông tin thuê bao, gói cước và trạng thái.",
        "fiber": "Chiều dài, suy hao và trạng thái tuyến cáp.",
        "optical": "Phân tích ngân sách công suất quang.",
        "simulation": "Lịch sử và mức độ ảnh hưởng của sự cố mô phỏng.",
        "alerts": "Thống kê cảnh báo và tình trạng xử lý.",
        "incidents": "Theo dõi sự cố và thời gian khắc phục.",
        "maintenance": "Kế hoạch và kết quả bảo trì.",
        "technicians": "Thống kê công việc của kỹ thuật viên.",
    }

    reports = []

    for key, name in REPORT_TYPES.items():

        reports.append({
            "key": key,
            "name": name,
            "icon": report_icons[key],
            "description": report_descriptions[key],
        })

    chart_data = {
        "devices": [
            summary["olts"],
            summary["odfs"],
            summary["splitters"],
            summary["onts"],
        ],

        "operations": [
            summary["simulations"],
            summary["alerts"],
            summary["incidents"],
            summary["maintenance"],
        ],
    }

    return render(
        request,
        "reports/index.html",
        {
            "summary": summary,
            "reports": reports,
            "chart_data": chart_data,
        }
    )


# =====================================
# XEM CHI TIẾT BÁO CÁO
# =====================================

@login_required
@require_GET
def detail(request, report_type):

    require_admin(request.user)

    if report_type not in REPORT_TYPES:

        raise Http404("Không tìm thấy báo cáo.")

    headers, rows = get_report(report_type)

    keyword = request.GET.get("q", "").strip()

    if keyword:

        rows = [
            row for row in rows

            if any(
                keyword.casefold() in str(value).casefold()
                for value in row
                if value is not None
            )
        ]

    total = len(rows)

    page = Paginator(rows, 15).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "reports/detail.html",
        {
            "title": REPORT_TYPES[report_type],
            "report_type": report_type,
            "headers": headers,
            "page": page,
            "total": total,
            "keyword": keyword,
        }
    )


# =====================================
# XUẤT EXCEL
# =====================================

@login_required
@require_GET
def download(request, report_type):

    require_admin(request.user)

    if (
        report_type != "all"
        and report_type not in REPORT_TYPES
    ):

        raise Http404("Loại báo cáo không hợp lệ.")

    output = export_excel(report_type)

    timestamp = timezone.localtime(
        timezone.now()
    ).strftime("%Y%m%d_%H%M%S")

    filename = (
        f"GPON_{report_type}_{timestamp}.xlsx"
    )

    response = FileResponse(
        output,
        as_attachment=True,
        filename=filename,
        content_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        )
    )

    response["Cache-Control"] = "no-store"

    return response
