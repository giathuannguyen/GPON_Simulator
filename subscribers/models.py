
from django.db import models
from devices.models import Area, ONT


class Subscriber(models.Model):
    STATUS_CHOICES = [
        ("active", "Đang sử dụng"),
        ("suspended", "Tạm ngưng"),
        ("cancelled", "Đã hủy"),
    ]

    code = models.CharField(
        "Mã thuê bao",
        max_length=50,
        unique=True
    )

    full_name = models.CharField(
        "Tên khách hàng",
        max_length=150
    )

    phone = models.CharField(
        "Số điện thoại",
        max_length=20,
        blank=True
    )

    address = models.CharField(
        "Địa chỉ",
        max_length=255
    )

    area = models.ForeignKey(
        Area,
        on_delete=models.PROTECT,
        verbose_name="Khu vực"
    )

    ont = models.OneToOneField(
        ONT,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="subscriber"
    )

    package_name = models.CharField(
        "Gói cước",
        max_length=100,
        blank=True
    )

    download_speed = models.PositiveIntegerField(
        "Tốc độ tải xuống (Mbps)",
        default=150
    )

    upload_speed = models.PositiveIntegerField(
        "Tốc độ tải lên (Mbps)",
        default=150
    )

    status = models.CharField(
        "Trạng thái",
        max_length=20,
        choices=STATUS_CHOICES,
        default="active"
    )

    installation_date = models.DateField(
        "Ngày lắp đặt",
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Thuê bao"
        verbose_name_plural = "Thuê bao"

    def __str__(self):
        return f"{self.code} - {self.full_name}"
