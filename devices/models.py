
from django.db import models
from django.core.validators import MinValueValidator


class DeviceStatus(models.TextChoices):
    ACTIVE = "active", "Hoạt động"
    INACTIVE = "inactive", "Ngừng hoạt động"
    MAINTENANCE = "maintenance", "Bảo trì"
    FAULT = "fault", "Sự cố"


class Area(models.Model):
    code = models.CharField("Mã khu vực", max_length=30, unique=True)
    name = models.CharField("Tên khu vực", max_length=150)
    address = models.CharField("Địa chỉ", max_length=255, blank=True)
    description = models.TextField("Mô tả", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Khu vực"
        verbose_name_plural = "Khu vực"

    def __str__(self):
        return self.name


class BaseDevice(models.Model):
    code = models.CharField("Mã thiết bị", max_length=50, unique=True)
    name = models.CharField("Tên thiết bị", max_length=150)

    area = models.ForeignKey(
        Area,
        on_delete=models.PROTECT,
        verbose_name="Khu vực"
    )

    manufacturer = models.CharField(
        "Nhà sản xuất", max_length=100, blank=True
    )

    model = models.CharField(
        "Model", max_length=100, blank=True
    )

    location = models.CharField(
        "Vị trí lắp đặt", max_length=255, blank=True
    )

    status = models.CharField(
        "Trạng thái",
        max_length=20,
        choices=DeviceStatus.choices,
        default=DeviceStatus.ACTIVE
    )

    description = models.TextField("Ghi chú", blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self.code} - {self.name}"


class OLT(BaseDevice):
    ip_address = models.GenericIPAddressField(
        "Địa chỉ IP", null=True, blank=True
    )

    pon_port_count = models.PositiveIntegerField(
        "Số cổng PON",
        default=8,
        validators=[MinValueValidator(1)]
    )

    class Meta:
        verbose_name = "OLT"
        verbose_name_plural = "Thiết bị OLT"


class PONPort(models.Model):
    olt = models.ForeignKey(
        OLT,
        on_delete=models.PROTECT,
        related_name="pon_ports"
    )

    port_number = models.PositiveIntegerField(
        "Số cổng",
        validators=[MinValueValidator(1)]
    )

    tx_power = models.FloatField(
        "Công suất phát (dBm)",
        default=3.0
    )

    status = models.CharField(
        max_length=20,
        choices=DeviceStatus.choices,
        default=DeviceStatus.ACTIVE
    )

    class Meta:
        verbose_name = "Cổng PON"
        verbose_name_plural = "Cổng PON"

        constraints = [
            models.UniqueConstraint(
                fields=["olt", "port_number"],
                name="unique_olt_pon_port"
            )
        ]

    def __str__(self):
        return f"{self.olt.code}/PON-{self.port_number}"


class ODF(BaseDevice):
    port_count = models.PositiveIntegerField(
        "Số cổng",
        default=24,
        validators=[MinValueValidator(1)]
    )

    class Meta:
        verbose_name = "ODF"
        verbose_name_plural = "Thiết bị ODF"


class ODFPort(models.Model):
    odf = models.ForeignKey(
        ODF,
        on_delete=models.PROTECT,
        related_name="ports"
    )

    port_number = models.PositiveIntegerField(
        "Số cổng",
        validators=[MinValueValidator(1)]
    )

    status = models.CharField(
        max_length=20,
        choices=DeviceStatus.choices,
        default=DeviceStatus.ACTIVE
    )

    class Meta:
        verbose_name = "Cổng ODF"
        verbose_name_plural = "Cổng ODF"

        constraints = [
            models.UniqueConstraint(
                fields=["odf", "port_number"],
                name="unique_odf_port"
            )
        ]

    def __str__(self):
        return f"{self.odf.code}/PORT-{self.port_number}"


class Splitter(BaseDevice):
    SPLIT_RATIOS = [
        (2, "1:2"),
        (4, "1:4"),
        (8, "1:8"),
        (16, "1:16"),
        (32, "1:32"),
        (64, "1:64"),
    ]

    split_ratio = models.PositiveIntegerField(
        "Tỷ lệ chia",
        choices=SPLIT_RATIOS,
        default=8
    )

    insertion_loss = models.FloatField(
        "Suy hao bộ chia (dB)",
        default=10.5,
        validators=[MinValueValidator(0)]
    )

    level = models.PositiveSmallIntegerField(
        "Cấp chia",
        choices=[(1, "Cấp 1"), (2, "Cấp 2")],
        default=1
    )

    class Meta:
        verbose_name = "Splitter"
        verbose_name_plural = "Bộ chia quang"


class SplitterPort(models.Model):
    splitter = models.ForeignKey(
        Splitter,
        on_delete=models.PROTECT,
        related_name="ports"
    )

    port_number = models.PositiveIntegerField(
        "Số cổng"
    )

    port_type = models.CharField(
        "Loại cổng",
        max_length=10,
        choices=[
            ("input", "Đầu vào"),
            ("output", "Đầu ra")
        ],
        default="output"
    )

    status = models.CharField(
        max_length=20,
        choices=DeviceStatus.choices,
        default=DeviceStatus.ACTIVE
    )

    class Meta:
        verbose_name = "Cổng Splitter"
        verbose_name_plural = "Cổng Splitter"

        constraints = [
            models.UniqueConstraint(
                fields=["splitter", "port_type", "port_number"],
                name="unique_splitter_port"
            )
        ]

    def __str__(self):
        return (
            f"{self.splitter.code}/"
            f"{self.port_type}-{self.port_number}"
        )


class ONT(BaseDevice):
    serial_number = models.CharField(
        "Serial Number",
        max_length=100,
        unique=True
    )

    rx_power = models.FloatField(
        "Công suất thu (dBm)",
        null=True,
        blank=True
    )

    tx_power = models.FloatField(
        "Công suất phát (dBm)",
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "ONT"
        verbose_name_plural = "Thiết bị ONT"
