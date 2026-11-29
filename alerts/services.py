
from django.db import transaction

from devices.models import OLT, ODF, Splitter, ONT
from topology.models import FiberSegment

from simulation.services import (
    calculate_optical_budget,
    OpticalBudgetError,
)

from .models import Alert


def create_alert(
    key,
    title,
    description,
    severity,
    device_type,
    device_code,
    area=None,
    affected_onts=None,
):

    alert, created = Alert.objects.get_or_create(

        alert_key=key,

        defaults={

            "title": title,
            "description": description,
            "severity": severity,
            "device_type": device_type,
            "device_code": device_code,
            "area": area,
            "affected_onts": affected_onts,
            "source": "system",
            "status": "new",

        }

    )

    if not created:

        alert.title = title
        alert.description = description
        alert.severity = severity
        alert.area = area
        alert.affected_onts = affected_onts

        # Mở lại cảnh báo nếu đã xử lý
        # nhưng nguyên nhân vẫn tồn tại.

        if alert.status == "resolved":

            alert.status = "new"
            alert.resolved_at = None
            alert.handled_by = None
            alert.resolution_note = ""

        alert.save()

    return created


@transaction.atomic
def scan_network():

    created_count = 0
    detected_count = 0
    optical_errors = 0

    # ==================================
    # 1. KIỂM TRA TRẠNG THÁI THIẾT BỊ
    # ==================================

    device_models = [

        ("olt", "OLT", OLT),
        ("odf", "ODF", ODF),
        ("splitter", "Splitter", Splitter),
        ("ont", "ONT", ONT),

    ]

    for device_type, label, model in device_models:

        devices = model.objects.select_related("area")

        for device in devices:

            if device.status == "fault":

                severity = (
                    "high"
                    if device_type == "ont"
                    else "critical"
                )

                created = create_alert(

                    key=f"system:{device_type}:{device.id}:fault",

                    title=f"{label} {device.code} gặp sự cố",

                    description=(
                        f"Thiết bị {device.name} "
                        f"tại khu vực {device.area.name} "
                        f"đang có trạng thái lỗi."
                    ),

                    severity=severity,

                    device_type=device_type,

                    device_code=device.code,

                    area=device.area,

                    affected_onts=(
                        1 if device_type == "ont" else None
                    ),

                )

            elif device.status == "maintenance":

                created = create_alert(

                    key=f"system:{device_type}:{device.id}:maintenance",

                    title=f"{device.code} đang bảo trì",

                    description=(
                        f"Thiết bị {device.name} "
                        f"đang trong trạng thái bảo trì."
                    ),

                    severity="info",

                    device_type=device_type,

                    device_code=device.code,

                    area=device.area,

                )

            elif device.status == "inactive":

                created = create_alert(

                    key=f"system:{device_type}:{device.id}:inactive",

                    title=f"{device.code} không hoạt động",

                    description=(
                        f"Thiết bị {device.name} "
                        f"đang ở trạng thái ngừng hoạt động."
                    ),

                    severity="high",

                    device_type=device_type,

                    device_code=device.code,

                    area=device.area,

                )

            else:

                continue

            detected_count += 1
            created_count += int(created)

    # ==================================
    # 2. KIỂM TRA TUYẾN CÁP QUANG
    # ==================================

    fibers = FiberSegment.objects.select_related("area")

    for fiber in fibers:

        if fiber.status == "broken":

            created = create_alert(

                key=f"system:fiber:{fiber.id}:broken",

                title=f"Đứt tuyến cáp {fiber.code}",

                description=(
                    f"Tuyến cáp {fiber.name} "
                    f"có chiều dài {fiber.length_km} km "
                    f"đang ở trạng thái đứt cáp."
                ),

                severity="critical",

                device_type="fiber",

                device_code=fiber.code,

                area=fiber.area,

            )

        elif fiber.status == "maintenance":

            created = create_alert(

                key=f"system:fiber:{fiber.id}:maintenance",

                title=f"Tuyến cáp {fiber.code} đang bảo trì",

                description=(
                    f"Tuyến cáp {fiber.name} "
                    f"đang được bảo trì."
                ),

                severity="info",

                device_type="fiber",

                device_code=fiber.code,

                area=fiber.area,

            )

        else:

            continue

        detected_count += 1
        created_count += int(created)

    # ==================================
    # 3. KIỂM TRA SUY HAO QUANG
    # ==================================

    onts = ONT.objects.select_related("area").filter(
        status="active"
    )

    for ont in onts:

        try:

            result = calculate_optical_budget(

                ont.id,

                margin=3.0,

                budget_min=13.0,

                budget_max=28.0,

            )

        except OpticalBudgetError:

            optical_errors += 1
            continue

        # Kiểm tra đường truyền không hoạt động

        if not result["path_active"]:

            created = create_alert(

                key=f"system:ont:{ont.id}:disconnected",

                title=f"{ont.code} mất đường kết nối",

                description=(
                    "Đường truyền từ OLT đến ONT "
                    "có thiết bị hoặc kết nối không hoạt động."
                ),

                severity="high",

                device_type="ont",

                device_code=ont.code,

                area=ont.area,

                affected_onts=1,

            )

            detected_count += 1
            created_count += int(created)

            continue

        # Kiểm tra ngân sách suy hao

        if not result["passed"]:

            created = create_alert(

                key=f"system:ont:{ont.id}:optical_budget",

                title=f"Ngân sách quang không đạt - {ont.code}",

                description=(
                    f"Suy hao thiết kế downstream: "
                    f"{result['design_down']:.2f} dB. "
                    f"Upstream: "
                    f"{result['design_up']:.2f} dB. "
                    f"Không đạt điều kiện ngân sách "
                    f"quang B+ đang áp dụng."
                ),

                severity="high",

                device_type="ont",

                device_code=ont.code,

                area=ont.area,

                affected_onts=None,

            )

            detected_count += 1
            created_count += int(created)

        elif min(
            result["remaining_down"],
            result["remaining_up"]
        ) <= 2.0:

            created = create_alert(

                key=f"system:ont:{ont.id}:near_limit",

                title=f"Suy hao gần giới hạn - {ont.code}",

                description=(
                    f"Ngân sách quang còn lại downstream: "
                    f"{result['remaining_down']:.2f} dB. "
                    f"Upstream: "
                    f"{result['remaining_up']:.2f} dB."
                ),

                severity="warning",

                device_type="ont",

                device_code=ont.code,

                area=ont.area,

            )

            detected_count += 1
            created_count += int(created)

    return {

        "detected": detected_count,

        "created": created_count,

        "optical_errors": optical_errors,

    }
# ==========================================
# TẠO CẢNH BÁO TỪ LỊCH SỬ MÔ PHỎNG BFS
# ==========================================

def get_simulation_severity(affected_onts):

    if affected_onts >= 20:
        return "critical"

    if affected_onts >= 8:
        return "high"

    if affected_onts >= 1:
        return "warning"

    return "info"


@transaction.atomic
def create_simulation_alert(history):

    severity = get_simulation_severity(
        history.affected_onts
    )

    device_models = {
        "fiber": FiberSegment,
        "olt": OLT,
        "odf": ODF,
        "splitter": Splitter,
        "ont": ONT,
    }

    model = device_models.get(history.fault_type)

    area = None

    if model is not None:

        device = model.objects.select_related(
            "area"
        ).filter(
            pk=history.target_id,
            code=history.target_code
        ).first()

        if device is not None:
            area = device.area

    title = (
        f"[Mô phỏng] "
        f"{history.get_fault_type_display()} "
        f"- {history.target_code}"
    )

    description = (
        f"Cảnh báo từ lịch sử mô phỏng "
        f"#{history.pk}.\n\n"

        f"Đối tượng: {history.target_name}\n"
        f"Mã đối tượng: {history.target_code}\n"
        f"Tổng ONT: {history.total_onts}\n"
        f"ONT trước sự cố: {history.online_before}\n"
        f"ONT sau sự cố: {history.online_after}\n"
        f"ONT bị ảnh hưởng: {history.affected_onts}\n"
        f"Thuê bao bị ảnh hưởng: "
        f"{history.affected_subscribers}\n"
        f"Tỷ lệ ảnh hưởng: "
        f"{history.affected_percent:.2f}%\n\n"

        "Đây là kết quả mô phỏng giả định, "
        "không phải sự cố mạng thực tế."
    )

    alert, created = Alert.objects.get_or_create(

        alert_key=f"simulation:history:{history.pk}",

        defaults={
            "title": title[:255],
            "description": description,
            "severity": severity,
            "status": "new",
            "source": "simulation",
            "device_type": history.fault_type,
            "device_code": history.target_code,
            "area": area,
            "affected_onts": history.affected_onts,
        }

    )

    return alert, created