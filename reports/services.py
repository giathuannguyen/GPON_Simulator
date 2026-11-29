
from io import BytesIO

from django.contrib.auth import get_user_model
from django.utils import timezone

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from devices.models import Area, OLT, ODF, Splitter, ONT
from subscribers.models import Subscriber
from topology.models import FiberSegment
from simulation.models import FaultSimulationHistory
from simulation.services import (
    calculate_optical_budget,
    OpticalBudgetError,
)
from alerts.models import Alert
from incidents.models import Incident, Maintenance


User = get_user_model()


# =====================================
# DANH SÁCH LOẠI BÁO CÁO
# =====================================

REPORT_TYPES = {
    "devices": "Thiết bị GPON",
    "subscribers": "Thuê bao",
    "fiber": "Tuyến cáp quang",
    "optical": "Suy hao quang",
    "simulation": "Mô phỏng sự cố",
    "alerts": "Cảnh báo",
    "incidents": "Sự cố",
    "maintenance": "Bảo trì",
    "technicians": "Kỹ thuật viên",
}


# =====================================
# ĐỊNH DẠNG THỜI GIAN
# =====================================

def format_datetime(value):

    if not value:
        return ""

    if timezone.is_aware(value):
        value = timezone.localtime(value)

    return value.strftime("%d/%m/%Y %H:%M")


# =====================================
# THỐNG KÊ TỔNG QUAN
# =====================================

def get_summary():

    return {
        "areas": Area.objects.count(),
        "olts": OLT.objects.count(),
        "odfs": ODF.objects.count(),
        "splitters": Splitter.objects.count(),
        "onts": ONT.objects.count(),
        "subscribers": Subscriber.objects.count(),
        "fibers": FiberSegment.objects.count(),
        "simulations": FaultSimulationHistory.objects.count(),
        "alerts": Alert.objects.count(),
        "incidents": Incident.objects.count(),
        "maintenance": Maintenance.objects.count(),
        "technicians": User.objects.filter(
            groups__name="Technician",
            is_superuser=False
        ).distinct().count(),
    }


# =====================================
# BÁO CÁO THIẾT BỊ
# =====================================

def device_report():

    headers = [
        "Loại thiết bị",
        "Mã thiết bị",
        "Tên thiết bị",
        "Khu vực",
        "Hãng sản xuất",
        "Model",
        "Vị trí",
        "Trạng thái",
    ]

    rows = []

    device_models = [
        ("OLT", OLT),
        ("ODF", ODF),
        ("Splitter", Splitter),
        ("ONT", ONT),
    ]

    for device_type, model in device_models:

        for item in model.objects.select_related(
            "area"
        ).order_by("code"):

            rows.append([
                device_type,
                item.code,
                item.name,
                item.area.name,
                item.manufacturer,
                item.model,
                item.location,
                item.get_status_display(),
            ])

    return headers, rows


# =====================================
# BÁO CÁO THUÊ BAO
# =====================================

def subscriber_report():

    headers = [
        "Mã thuê bao",
        "Họ tên",
        "Khu vực",
        "Mã ONT",
        "Gói cước",
        "Download (Mbps)",
        "Upload (Mbps)",
        "Trạng thái",
    ]

    rows = []

    for item in Subscriber.objects.select_related(
        "area", "ont"
    ).order_by("code"):

        rows.append([
            item.code,
            item.full_name,
            item.area.name,
            item.ont.code if item.ont else "",
            item.package_name,
            item.download_speed,
            item.upload_speed,
            item.get_status_display(),
        ])

    return headers, rows


# =====================================
# BÁO CÁO TUYẾN CÁP QUANG
# =====================================

def fiber_report():

    headers = [
        "Mã tuyến cáp",
        "Tên tuyến cáp",
        "Khu vực",
        "Loại cáp",
        "Chiều dài (km)",
        "Số mối hàn",
        "Số đầu nối",
        "Suy hao 1490nm (dB)",
        "Suy hao 1310nm (dB)",
        "Trạng thái",
    ]

    rows = []

    for item in FiberSegment.objects.select_related(
        "area"
    ).order_by("code"):

        rows.append([
            item.code,
            item.name,
            item.area.name,
            item.get_fiber_type_display(),
            float(item.length_km),
            item.splice_count,
            item.connector_count,
            float(item.downstream_loss),
            float(item.upstream_loss),
            item.get_status_display(),
        ])

    return headers, rows


# =====================================
# BÁO CÁO SUY HAO QUANG
# =====================================

def optical_report():

    headers = [
        "Mã ONT",
        "Khu vực",
        "Khoảng cách (km)",
        "Suy hao Downstream (dB)",
        "Suy hao Upstream (dB)",
        "Thiết kế Downstream (dB)",
        "Thiết kế Upstream (dB)",
        "Dự phòng (dB)",
        "Kết quả ngân sách quang",
        "Trạng thái đường truyền",
        "Ghi chú",
    ]

    rows = []

    for ont in ONT.objects.select_related(
        "area"
    ).order_by("code"):

        try:

            result = calculate_optical_budget(
                ont.id,
                margin=3.0,
                budget_min=13.0,
                budget_max=28.0
            )

            rows.append([
                ont.code,
                ont.area.name,
                result["distance"],
                result["physical_down"],
                result["physical_up"],
                result["design_down"],
                result["design_up"],
                result["margin"],
                "Đạt" if result["passed"] else "Không đạt",
                (
                    "Hoạt động"
                    if result["path_active"]
                    else "Có gián đoạn"
                ),
                "; ".join(result["warnings"]),
            ])

        except OpticalBudgetError as error:

            rows.append([
                ont.code,
                ont.area.name,
                None,
                None,
                None,
                None,
                None,
                3.0,
                "Không tính được",
                "Chưa xác định",
                str(error),
            ])

    return headers, rows


# =====================================
# BÁO CÁO MÔ PHỎNG SỰ CỐ
# =====================================

def simulation_report():

    headers = [
        "ID",
        "Loại sự cố",
        "Thiết bị",
        "Tổng ONT",
        "Online trước",
        "Online sau",
        "ONT ảnh hưởng",
        "Thuê bao ảnh hưởng",
        "Tỷ lệ ảnh hưởng (%)",
        "Người mô phỏng",
        "Thời gian",
    ]

    rows = []

    for item in FaultSimulationHistory.objects.select_related(
        "user"
    ):

        rows.append([
            item.id,
            item.get_fault_type_display(),
            item.target_code,
            item.total_onts,
            item.online_before,
            item.online_after,
            item.affected_onts,
            item.affected_subscribers,
            item.affected_percent,
            item.user.username if item.user else "",
            format_datetime(item.created_at),
        ])

    return headers, rows


# =====================================
# BÁO CÁO CẢNH BÁO
# =====================================

def alert_report():

    headers = [
        "ID",
        "Tên cảnh báo",
        "Thiết bị",
        "Khu vực",
        "Mức độ",
        "Nguồn",
        "Trạng thái",
        "ONT ảnh hưởng",
        "Người xử lý",
        "Ngày tạo",
        "Ngày giải quyết",
    ]

    rows = []

    for item in Alert.objects.select_related(
        "area", "handled_by"
    ):

        rows.append([
            item.id,
            item.title,
            item.device_code,
            item.area.name if item.area else "",
            item.get_severity_display(),
            item.get_source_display(),
            item.get_status_display(),
            item.affected_onts,
            (
                item.handled_by.username
                if item.handled_by else ""
            ),
            format_datetime(item.created_at),
            format_datetime(item.resolved_at),
        ])

    return headers, rows


# =====================================
# BÁO CÁO SỰ CỐ
# =====================================

def incident_report():

    headers = [
        "Mã sự cố",
        "Tên sự cố",
        "Khu vực",
        "Thiết bị",
        "Mức độ ưu tiên",
        "Trạng thái",
        "ONT ảnh hưởng",
        "Thuê bao ảnh hưởng",
        "Kỹ thuật viên",
        "Nguyên nhân",
        "Phương án khắc phục",
        "Thời gian tiếp nhận",
        "Thời gian khắc phục",
        "Thời gian khắc phục (phút)",
    ]

    rows = []

    for item in Incident.objects.select_related(
        "area", "assigned_to"
    ):

        rows.append([
            item.code,
            item.title,
            item.area.name,
            item.device_code,
            item.get_priority_display(),
            item.get_status_display(),
            item.affected_onts,
            item.affected_subscribers,
            (
                item.assigned_to.username
                if item.assigned_to else ""
            ),
            item.root_cause,
            item.resolution,
            format_datetime(item.created_at),
            format_datetime(item.resolved_at),
            item.resolution_minutes,
        ])

    return headers, rows


# =====================================
# BÁO CÁO BẢO TRÌ
# =====================================

def maintenance_report():

    headers = [
        "Mã bảo trì",
        "Tên công việc",
        "Loại bảo trì",
        "Khu vực",
        "Thiết bị",
        "Kỹ thuật viên",
        "Bắt đầu dự kiến",
        "Kết thúc dự kiến",
        "Bắt đầu thực tế",
        "Kết thúc thực tế",
        "Trạng thái",
        "Kết quả",
    ]

    rows = []

    for item in Maintenance.objects.select_related(
        "area", "assigned_to"
    ):

        rows.append([
            item.code,
            item.title,
            item.get_maintenance_type_display(),
            item.area.name,
            item.device_code,
            (
                item.assigned_to.username
                if item.assigned_to else ""
            ),
            format_datetime(item.scheduled_start),
            format_datetime(item.scheduled_end),
            format_datetime(item.actual_start),
            format_datetime(item.actual_end),
            item.get_status_display(),
            item.result,
        ])

    return headers, rows


# =====================================
# BÁO CÁO KỸ THUẬT VIÊN
# =====================================

def technician_report():

    headers = [
        "Tài khoản",
        "Họ tên",
        "Tổng sự cố",
        "Sự cố chưa hoàn thành",
        "Sự cố đã khắc phục",
        "Tổng bảo trì",
        "Bảo trì hoàn thành",
        "Tỷ lệ hoàn thành (%)",
        "Trạng thái tài khoản",
    ]

    rows = []

    technicians = User.objects.filter(
        groups__name="Technician",
        is_superuser=False
    ).distinct().order_by("username")

    for user in technicians:

        incidents = Incident.objects.filter(
            assigned_to=user
        )

        maintenance = Maintenance.objects.filter(
            assigned_to=user
        ).exclude(status="cancelled")

        total_incidents = incidents.count()

        completed_incidents = incidents.filter(
            status__in=["resolved", "closed"]
        ).count()

        total_maintenance = maintenance.count()

        completed_maintenance = maintenance.filter(
            status="completed"
        ).count()

        total_tasks = total_incidents + total_maintenance

        completed_tasks = (
            completed_incidents + completed_maintenance
        )

        completion_rate = (
            round(completed_tasks / total_tasks * 100, 2)
            if total_tasks else None
        )

        rows.append([
            user.username,
            f"{user.last_name} {user.first_name}".strip(),
            total_incidents,
            total_incidents - completed_incidents,
            completed_incidents,
            total_maintenance,
            completed_maintenance,
            completion_rate,
            "Hoạt động" if user.is_active else "Đã khóa",
        ])

    return headers, rows


# =====================================
# ĐIỀU PHỐI BÁO CÁO
# =====================================

REPORT_FUNCTIONS = {
    "devices": device_report,
    "subscribers": subscriber_report,
    "fiber": fiber_report,
    "optical": optical_report,
    "simulation": simulation_report,
    "alerts": alert_report,
    "incidents": incident_report,
    "maintenance": maintenance_report,
    "technicians": technician_report,
}


def get_report(report_type):

    function = REPORT_FUNCTIONS.get(report_type)

    if function is None:

        raise ValueError("Loại báo cáo không hợp lệ.")

    return function()


# =====================================
# GHI DỮ LIỆU AN TOÀN VÀO EXCEL
# =====================================

def write_cell(sheet, row, column, value):

    cell = sheet.cell(
        row=row,
        column=column,
        value=value
    )

    # Không diễn giải dữ liệu văn bản thành công thức Excel
    if isinstance(value, str):
        cell.data_type = "s"

    return cell


# =====================================
# TẠO SHEET EXCEL
# =====================================

def create_sheet(workbook, report_type):

    headers, rows = get_report(report_type)

    sheet = workbook.create_sheet(
        title=REPORT_TYPES[report_type][:31]
    )

    total_columns = len(headers)

    sheet.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=total_columns
    )

    title = sheet.cell(
        row=1,
        column=1,
        value="GPON NETWORK MANAGEMENT & SIMULATOR"
    )

    title.font = Font(
        name="Calibri",
        size=16,
        bold=True,
        color="FFFFFF"
    )

    title.fill = PatternFill(
        "solid",
        fgColor="17365D"
    )

    title.alignment = Alignment(
        horizontal="center",
        vertical="center"
    )

    sheet.row_dimensions[1].height = 35

    sheet.merge_cells(
        start_row=2,
        start_column=1,
        end_row=2,
        end_column=total_columns
    )

    sheet.cell(
        row=2,
        column=1,
        value=f"BÁO CÁO: {REPORT_TYPES[report_type].upper()}"
    ).font = Font(
        size=14,
        bold=True,
        color="17365D"
    )

    sheet.merge_cells(
        start_row=3,
        start_column=1,
        end_row=3,
        end_column=total_columns
    )

    sheet.cell(
        row=3,
        column=1,
        value=f"Ngày xuất: {format_datetime(timezone.now())}"
    )

    sheet.merge_cells(
        start_row=4,
        start_column=1,
        end_row=4,
        end_column=total_columns
    )

    sheet.cell(
        row=4,
        column=1,
        value=(
            "Dữ liệu hệ thống đồ án GPON - "
            "Không phải dữ liệu vận hành thực tế của FPT Telecom."
        )
    )

    header_row = 6

    thin_border = Border(
        bottom=Side(
            style="thin",
            color="DCE3EA"
        )
    )

    # Tiêu đề bảng
    for column, header in enumerate(headers, 1):

        cell = write_cell(
            sheet, header_row, column, header
        )

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            "solid",
            fgColor="2563EB"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    sheet.row_dimensions[header_row].height = 32

    # Nội dung báo cáo
    for row_index, row_data in enumerate(
        rows, header_row + 1
    ):

        for column_index, value in enumerate(row_data, 1):

            cell = write_cell(
                sheet,
                row_index,
                column_index,
                value
            )

            cell.border = thin_border

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

            if row_index % 2 == 0:

                cell.fill = PatternFill(
                    "solid",
                    fgColor="F1F5F9"
                )

            if value in (
                "Đạt",
                "Hoàn thành",
                "Hoạt động",
                "Đã khắc phục",
                "Đã giải quyết",
            ):

                cell.font = Font(
                    color="15803D",
                    bold=True
                )

            elif value in (
                "Không đạt",
                "Khẩn cấp",
                "Đã khóa",
                "Có gián đoạn",
            ):

                cell.font = Font(
                    color="DC2626",
                    bold=True
                )

    # Điều chỉnh độ rộng cột
    for column_index, header in enumerate(headers, 1):

        max_length = len(header)

        for row in rows:

            value = row[column_index - 1]

            if value is not None:

                max_length = max(
                    max_length,
                    len(str(value))
                )

        sheet.column_dimensions[
            get_column_letter(column_index)
        ].width = min(
            max(max_length + 3, 15),
            50
        )

    last_column = get_column_letter(total_columns)

    sheet.auto_filter.ref = (
        f"A{header_row}:{last_column}"
        f"{header_row + len(rows)}"
    )

    sheet.freeze_panes = "A7"

    sheet.sheet_view.showGridLines = False

    return sheet


# =====================================
# XUẤT MỘT HOẶC TOÀN BỘ BÁO CÁO
# =====================================

def export_excel(report_type):

    workbook = Workbook()

    workbook.remove(workbook.active)

    if report_type == "all":

        for key in REPORT_TYPES:

            create_sheet(workbook, key)

    else:

        create_sheet(workbook, report_type)

    output = BytesIO()

    workbook.save(output)

    output.seek(0)

    return output
