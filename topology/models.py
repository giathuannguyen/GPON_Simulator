
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator

from devices.models import (
    Area, PONPort, ODFPort, SplitterPort, ONT
)


class NetworkNode(models.Model):

    code = models.CharField(
        "Mã nút", max_length=100, unique=True
    )

    name = models.CharField(
        "Tên nút", max_length=150
    )

    pon_port = models.OneToOneField(
        PONPort, on_delete=models.PROTECT,
        null=True, blank=True
    )

    odf_port = models.OneToOneField(
        ODFPort, on_delete=models.PROTECT,
        null=True, blank=True
    )

    splitter_port = models.OneToOneField(
        SplitterPort, on_delete=models.PROTECT,
        null=True, blank=True
    )

    ont = models.OneToOneField(
        ONT, on_delete=models.PROTECT,
        null=True, blank=True
    )

    position_x = models.FloatField(default=0)
    position_y = models.FloatField(default=0)

    def clean(self):
        devices = [
            self.pon_port_id,
            self.odf_port_id,
            self.splitter_port_id,
            self.ont_id
        ]

        if sum(value is not None for value in devices) != 1:
            raise ValidationError(
                "Mỗi nút phải đại diện cho đúng một cổng hoặc ONT."
            )

    class Meta:
        verbose_name = "Nút mạng"
        verbose_name_plural = "Nút mạng"

    def __str__(self):
        return self.code


class FiberSegment(models.Model):

    FIBER_TYPES = [
        ("feeder", "Cáp trục Feeder"),
        ("distribution", "Cáp phân phối"),
        ("drop", "Cáp thuê bao"),
        ("patch", "Dây nhảy quang"),
    ]

    STATUS_CHOICES = [
        ("active", "Hoạt động"),
        ("broken", "Đứt cáp"),
        ("maintenance", "Bảo trì"),
    ]

    code = models.CharField(
        "Mã tuyến cáp", max_length=50, unique=True
    )

    name = models.CharField(
        "Tên tuyến cáp", max_length=150
    )

    area = models.ForeignKey(
        Area, on_delete=models.PROTECT
    )

    fiber_type = models.CharField(
        "Loại cáp",
        max_length=20,
        choices=FIBER_TYPES,
        default="distribution"
    )

    length_km = models.FloatField(
        "Chiều dài (km)",
        validators=[MinValueValidator(0)]
    )

    attenuation_1490 = models.FloatField(
        "Hệ số suy hao 1490 nm (dB/km)",
        default=0.25,
        validators=[MinValueValidator(0)]
    )

    attenuation_1310 = models.FloatField(
        "Hệ số suy hao 1310 nm (dB/km)",
        default=0.35,
        validators=[MinValueValidator(0)]
    )

    splice_count = models.PositiveIntegerField(
        "Số mối hàn", default=0
    )

    splice_loss = models.FloatField(
        "Suy hao mỗi mối hàn (dB)",
        default=0.1,
        validators=[MinValueValidator(0)]
    )

    connector_count = models.PositiveIntegerField(
        "Số đầu nối", default=0
    )

    connector_loss = models.FloatField(
        "Suy hao mỗi đầu nối (dB)",
        default=0.3,
        validators=[MinValueValidator(0)]
    )

    status = models.CharField(
        "Trạng thái",
        max_length=20,
        choices=STATUS_CHOICES,
        default="active"
    )

    description = models.TextField(
        "Ghi chú", blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def downstream_loss(self):
        return round(
            self.length_km * self.attenuation_1490
            + self.splice_count * self.splice_loss
            + self.connector_count * self.connector_loss,
            3
        )

    @property
    def upstream_loss(self):
        return round(
            self.length_km * self.attenuation_1310
            + self.splice_count * self.splice_loss
            + self.connector_count * self.connector_loss,
            3
        )

    class Meta:
        verbose_name = "Tuyến cáp quang"
        verbose_name_plural = "Tuyến cáp quang"

    def __str__(self):
        return f"{self.code} - {self.name}"


class Connection(models.Model):

    source = models.ForeignKey(
        NetworkNode,
        on_delete=models.PROTECT,
        related_name="outgoing_connections",
        verbose_name="Nút nguồn"
    )

    target = models.ForeignKey(
        NetworkNode,
        on_delete=models.PROTECT,
        related_name="incoming_connections",
        verbose_name="Nút đích"
    )

    fiber = models.OneToOneField(
        FiberSegment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Tuyến cáp"
    )

    is_active = models.BooleanField(
        "Đang kết nối", default=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if not self.source_id or not self.target_id:
            return

        if self.source_id == self.target_id:
            raise ValidationError(
                "Không thể kết nối một nút với chính nó."
            )

        if self.source.ont_id:
            raise ValidationError(
                "ONT phải là thiết bị đầu cuối."
            )

        if self.target.pon_port_id:
            raise ValidationError(
                "Cổng PON không được làm nút đích."
            )

        # Kiểm tra vòng lặp bằng DFS
        visited = set()
        stack = [self.target_id]

        while stack:
            node_id = stack.pop()

            if node_id == self.source_id:
                raise ValidationError(
                    "Kết nối này tạo vòng lặp mạng."
                )

            if node_id in visited:
                continue

            visited.add(node_id)

            next_nodes = Connection.objects.filter(
                source_id=node_id
            ).exclude(pk=self.pk).values_list(
                "target_id", flat=True
            )

            stack.extend(next_nodes)

    class Meta:
        verbose_name = "Kết nối mạng"
        verbose_name_plural = "Kết nối mạng"

        constraints = [
            models.UniqueConstraint(
                fields=["source", "target"],
                name="unique_network_connection"
            ),
            models.UniqueConstraint(
                fields=["target"],
                name="unique_network_parent"
            ),
            models.CheckConstraint(
                condition=~models.Q(
                    source=models.F("target")
                ),
                name="prevent_self_connection"
            )
        ]

    def __str__(self):
        return f"{self.source} -> {self.target}"
