
from django.db import models
from django.conf import settings


class Alert(models.Model):

    SEVERITY_CHOICES = [
        ("critical", "Nghiêm trọng"),
        ("high", "Cao"),
        ("warning", "Cảnh báo"),
        ("info", "Thông tin"),
    ]

    STATUS_CHOICES = [
        ("new", "Chưa xử lý"),
        ("acknowledged", "Đã tiếp nhận"),
        ("resolved", "Đã xử lý"),
    ]

    SOURCE_CHOICES = [
        ("system", "Quét hệ thống"),
        ("simulation", "Mô phỏng"),
    ]

    alert_key = models.CharField(
        max_length=200,
        unique=True
    )

    title = models.CharField(
        max_length=255,
        verbose_name="Tiêu đề cảnh báo"
    )

    description = models.TextField(
        verbose_name="Nội dung cảnh báo"
    )

    severity = models.CharField(
        max_length=20,
        choices=SEVERITY_CHOICES,
        default="warning",
        verbose_name="Mức độ"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="new",
        verbose_name="Trạng thái xử lý"
    )

    source = models.CharField(
        max_length=20,
        choices=SOURCE_CHOICES,
        default="system",
        verbose_name="Nguồn cảnh báo"
    )

    device_type = models.CharField(
        max_length=50,
        verbose_name="Loại đối tượng"
    )

    device_code = models.CharField(
        max_length=100,
        verbose_name="Mã đối tượng"
    )

    area = models.ForeignKey(
        "devices.Area",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Khu vực"
    )

    affected_onts = models.PositiveIntegerField(
        default=0,
        null=True,
        blank=True,
        verbose_name="ONT bị ảnh hưởng"
    )

    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="handled_alerts",
        verbose_name="Người xử lý"
    )

    resolution_note = models.TextField(
        blank=True,
        verbose_name="Ghi chú xử lý"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Thời gian phát hiện"
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Thời gian xử lý"
    )

    class Meta:

        ordering = ["-created_at"]

        verbose_name = "Cảnh báo"

        verbose_name_plural = "Cảnh báo hệ thống"

    def __str__(self):

        return self.title
