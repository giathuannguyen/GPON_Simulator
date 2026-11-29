
import uuid

from django.db import models
from django.conf import settings
from django.utils import timezone

from devices.models import Area
from alerts.models import Alert


def generate_incident_code():
    return "SC-" + uuid.uuid4().hex[:12].upper()


def generate_maintenance_code():
    return "BT-" + uuid.uuid4().hex[:12].upper()


# =====================================
# QUẢN LÝ SỰ CỐ
# =====================================

class Incident(models.Model):

    PRIORITY_CHOICES = [
        ("critical", "Khẩn cấp"),
        ("high", "Cao"),
        ("medium", "Trung bình"),
        ("low", "Thấp"),
    ]

    STATUS_CHOICES = [
        ("new", "Mới tiếp nhận"),
        ("assigned", "Đã phân công"),
        ("in_progress", "Đang xử lý"),
        ("resolved", "Đã khắc phục"),
        ("closed", "Đã đóng"),
    ]

    code = models.CharField(
        "Mã sự cố",
        max_length=30,
        unique=True,
        default=generate_incident_code,
        editable=False
    )

    title = models.CharField(
        "Tên sự cố",
        max_length=255
    )

    description = models.TextField(
        "Mô tả sự cố"
    )

    alert = models.ForeignKey(
        Alert,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incidents",
        verbose_name="Cảnh báo liên quan"
    )

    area = models.ForeignKey(
        Area,
        on_delete=models.PROTECT,
        verbose_name="Khu vực"
    )

    device_type = models.CharField(
        "Loại thiết bị",
        max_length=50,
        blank=True
    )

    device_code = models.CharField(
        "Mã thiết bị",
        max_length=100,
        blank=True
    )

    priority = models.CharField(
        "Mức độ ưu tiên",
        max_length=20,
        choices=PRIORITY_CHOICES,
        default="medium"
    )

    status = models.CharField(
        "Trạng thái",
        max_length=20,
        choices=STATUS_CHOICES,
        default="new"
    )

    affected_onts = models.PositiveIntegerField(
        "Số ONT bị ảnh hưởng",
        null=True,
        blank=True
    )

    affected_subscribers = models.PositiveIntegerField(
        "Số thuê bao bị ảnh hưởng",
        null=True,
        blank=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_incidents",
        verbose_name="Người tạo"
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_incidents",
        verbose_name="Kỹ thuật viên"
    )

    root_cause = models.TextField(
        "Nguyên nhân sự cố",
        blank=True
    )

    resolution = models.TextField(
        "Phương án khắc phục",
        blank=True
    )

    created_at = models.DateTimeField(
        "Thời gian tiếp nhận",
        auto_now_add=True
    )

    started_at = models.DateTimeField(
        "Thời gian bắt đầu xử lý",
        null=True,
        blank=True
    )

    resolved_at = models.DateTimeField(
        "Thời gian khắc phục",
        null=True,
        blank=True
    )

    closed_at = models.DateTimeField(
        "Thời gian đóng sự cố",
        null=True,
        blank=True
    )

    updated_at = models.DateTimeField(
        "Cập nhật lần cuối",
        auto_now=True
    )

    @property
    def processing_minutes(self):

        if not self.started_at:
            return None

        end_time = self.resolved_at or timezone.now()

        return round(
            (end_time - self.started_at).total_seconds() / 60,
            2
        )

    @property
    def resolution_minutes(self):

        if not self.resolved_at:
            return None

        return round(
            (self.resolved_at - self.created_at)
            .total_seconds() / 60,
            2
        )

    class Meta:

        ordering = ["-created_at"]

        verbose_name = "Sự cố"

        verbose_name_plural = "Quản lý sự cố"

    def __str__(self):

        return f"{self.code} - {self.title}"


# =====================================
# NHẬT KÝ XỬ LÝ SỰ CỐ
# =====================================

class IncidentLog(models.Model):

    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        related_name="logs",
        verbose_name="Sự cố"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Người thực hiện"
    )

    action = models.CharField(
        "Hành động",
        max_length=100
    )

    old_status = models.CharField(
        "Trạng thái trước",
        max_length=20,
        blank=True
    )

    new_status = models.CharField(
        "Trạng thái sau",
        max_length=20,
        blank=True
    )

    note = models.TextField(
        "Ghi chú",
        blank=True
    )

    created_at = models.DateTimeField(
        "Thời gian",
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at"]

        verbose_name = "Nhật ký sự cố"

        verbose_name_plural = "Nhật ký xử lý sự cố"

    def __str__(self):

        return f"{self.incident.code} - {self.action}"


# =====================================
# QUẢN LÝ BẢO TRÌ
# =====================================

class Maintenance(models.Model):

    TYPE_CHOICES = [
        ("periodic", "Bảo trì định kỳ"),
        ("corrective", "Bảo trì khắc phục"),
        ("upgrade", "Nâng cấp thiết bị"),
        ("inspection", "Kiểm tra hạ tầng"),
    ]

    STATUS_CHOICES = [
        ("scheduled", "Đã lên lịch"),
        ("in_progress", "Đang thực hiện"),
        ("completed", "Hoàn thành"),
        ("cancelled", "Đã hủy"),
    ]

    code = models.CharField(
        "Mã bảo trì",
        max_length=30,
        unique=True,
        default=generate_maintenance_code,
        editable=False
    )

    title = models.CharField(
        "Tên công việc",
        max_length=255
    )

    maintenance_type = models.CharField(
        "Loại bảo trì",
        max_length=20,
        choices=TYPE_CHOICES,
        default="periodic"
    )

    area = models.ForeignKey(
        Area,
        on_delete=models.PROTECT,
        verbose_name="Khu vực"
    )

    device_type = models.CharField(
        "Loại thiết bị",
        max_length=50,
        blank=True
    )

    device_code = models.CharField(
        "Mã thiết bị",
        max_length=100,
        blank=True
    )

    description = models.TextField(
        "Nội dung bảo trì"
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_tasks",
        verbose_name="Kỹ thuật viên"
    )

    scheduled_start = models.DateTimeField(
        "Thời gian bắt đầu dự kiến"
    )

    scheduled_end = models.DateTimeField(
        "Thời gian kết thúc dự kiến"
    )

    actual_start = models.DateTimeField(
        "Thời gian bắt đầu thực tế",
        null=True,
        blank=True
    )

    actual_end = models.DateTimeField(
        "Thời gian kết thúc thực tế",
        null=True,
        blank=True
    )

    status = models.CharField(
        "Trạng thái",
        max_length=20,
        choices=STATUS_CHOICES,
        default="scheduled"
    )

    result = models.TextField(
        "Kết quả bảo trì",
        blank=True
    )

    created_at = models.DateTimeField(
        "Ngày tạo",
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        "Ngày cập nhật",
        auto_now=True
    )

    class Meta:

        ordering = ["-scheduled_start"]

        verbose_name = "Bảo trì"

        verbose_name_plural = "Quản lý bảo trì"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    scheduled_end__gt=models.F("scheduled_start")
                ),
                name="maintenance_valid_schedule"
            )
        ]

    def __str__(self):

        return f"{self.code} - {self.title}"
