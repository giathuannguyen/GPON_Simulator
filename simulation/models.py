
from django.db import models
from django.conf import settings


class FaultSimulationHistory(models.Model):

    FAULT_TYPES = [
        ("fiber", "Đứt cáp quang"),
        ("olt", "Hỏng OLT"),
        ("odf", "Hỏng ODF"),
        ("splitter", "Hỏng Splitter"),
        ("ont", "Hỏng ONT"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fault_simulations",
        verbose_name="Người thực hiện"
    )

    fault_type = models.CharField(
        max_length=20,
        choices=FAULT_TYPES,
        verbose_name="Loại sự cố"
    )

    target_id = models.PositiveIntegerField(
        verbose_name="ID đối tượng"
    )

    target_code = models.CharField(
        max_length=100,
        verbose_name="Mã đối tượng"
    )

    target_name = models.CharField(
        max_length=255,
        verbose_name="Tên đối tượng"
    )

    total_onts = models.PositiveIntegerField(
        default=0,
        verbose_name="Tổng số ONT"
    )

    online_before = models.PositiveIntegerField(
        default=0,
        verbose_name="ONT kết nối trước sự cố"
    )

    online_after = models.PositiveIntegerField(
        default=0,
        verbose_name="ONT kết nối sau sự cố"
    )

    affected_onts = models.PositiveIntegerField(
        default=0,
        verbose_name="ONT bị ảnh hưởng"
    )

    affected_subscribers = models.PositiveIntegerField(
        default=0,
        verbose_name="Thuê bao bị ảnh hưởng"
    )

    affected_percent = models.FloatField(
        default=0,
        verbose_name="Tỷ lệ ảnh hưởng"
    )

    result_data = models.JSONField(
        default=dict,
        verbose_name="Chi tiết kết quả"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Thời gian mô phỏng"
    )

    class Meta:

        verbose_name = "Lịch sử mô phỏng"

        verbose_name_plural = "Lịch sử mô phỏng sự cố"

        ordering = ["-created_at"]

    def __str__(self):

        return (
            f"{self.get_fault_type_display()} "
            f"- {self.target_code}"
        )
