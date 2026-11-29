
from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import (
    Area, OLT, PONPort, ODF, ODFPort,
    Splitter, SplitterPort, ONT
)

from subscribers.models import Subscriber

from topology.models import (
    NetworkNode, FiberSegment, Connection
)


class Command(BaseCommand):

    help = "Tạo dữ liệu mô phỏng hệ thống mạng GPON"

    def create_node(self, code, name, **kwargs):
        node, _ = NetworkNode.objects.get_or_create(
            code=code,
            defaults={"name": name, **kwargs}
        )

        node.full_clean()
        return node

    def connect(self, source, target, fiber=None):
        connection = Connection.objects.filter(
            source=source,
            target=target
        ).first()

        if connection is None:
            connection = Connection(
                source=source,
                target=target,
                fiber=fiber
            )

            connection.full_clean()
            connection.save()

        return connection

    def create_fiber(
        self, code, area, fiber_type,
        length, splices, connectors
    ):
        fiber, _ = FiberSegment.objects.get_or_create(
            code=code,
            defaults={
                "name": code,
                "area": area,
                "fiber_type": fiber_type,
                "length_km": length,
                "attenuation_1490": 0.25,
                "attenuation_1310": 0.35,
                "splice_count": splices,
                "splice_loss": 0.1,
                "connector_count": connectors,
                "connector_loss": 0.3,
            }
        )

        return fiber

    @transaction.atomic
    def handle(self, *args, **options):

        areas = [
            ("PT", "Phan Thiết"),
            ("BB", "Bắc Bình"),
            ("HTB", "Hàm Thuận Bắc"),
        ]

        subscriber_counts = [
            [8, 4, 4, 4],
            [4, 4, 4, 4],
            [4, 4, 3, 3],
        ]

        subscriber_index = 0

        for area_index, (area_code, area_name) in enumerate(areas):

            # 1. Tạo khu vực

            area, _ = Area.objects.get_or_create(
                code=area_code,
                defaults={
                    "name": area_name,
                    "description": "Khu vực mô phỏng GPON"
                }
            )

            # 2. Tạo OLT

            olt, _ = OLT.objects.get_or_create(
                code=f"OLT-{area_code}-01",
                defaults={
                    "name": f"OLT {area_name}",
                    "area": area,
                    "manufacturer": "Demo",
                    "model": "GPON OLT",
                    "ip_address": f"192.168.{area_index + 10}.1",
                    "pon_port_count": 8,
                    "location": f"Nhà trạm {area_name}"
                }
            )

            # 3. Tạo 8 cổng PON

            pon_ports = []

            for number in range(1, 9):
                port, _ = PONPort.objects.get_or_create(
                    olt=olt,
                    port_number=number,
                    defaults={"tx_power": 3.0}
                )

                pon_ports.append(port)

            # 4. Tạo 2 ODF cho mỗi khu vực

            odfs = []

            for number in range(1, 3):

                odf, _ = ODF.objects.get_or_create(
                    code=f"ODF-{area_code}-{number:02d}",
                    defaults={
                        "name": f"ODF {area_name} {number}",
                        "area": area,
                        "port_count": 24
                    }
                )

                odfs.append(odf)

                for port_number in range(1, 25):
                    ODFPort.objects.get_or_create(
                        odf=odf,
                        port_number=port_number
                    )

            # 5. Tạo 4 Splitter cho mỗi khu vực

            for split_index in range(4):

                prefix = f"{area_code}-{split_index + 1:02d}"

                splitter, _ = Splitter.objects.get_or_create(
                    code=f"SPL-{prefix}",
                    defaults={
                        "name": f"Splitter {prefix}",
                        "area": area,
                        "split_ratio": 8,
                        "insertion_loss": 10.5,
                        "level": 1
                    }
                )

                input_port, _ = SplitterPort.objects.get_or_create(
                    splitter=splitter,
                    port_number=1,
                    port_type="input"
                )

                input_node = self.create_node(
                    f"NODE-SPL-{prefix}-IN",
                    f"Splitter {prefix} đầu vào",
                    splitter_port=input_port
                )

                # Nút PON

                pon_node = self.create_node(
                    f"NODE-PON-{prefix}",
                    f"PON {prefix}",
                    pon_port=pon_ports[split_index]
                )

                # Nút ODF

                odf = odfs[split_index // 2]

                odf_port = ODFPort.objects.get(
                    odf=odf,
                    port_number=(split_index % 2) + 1
                )

                odf_node = self.create_node(
                    f"NODE-ODF-{prefix}",
                    f"ODF {prefix}",
                    odf_port=odf_port
                )

                # Dây nhảy OLT -> ODF

                patch = self.create_fiber(
                    f"PATCH-{prefix}",
                    area, "patch",
                    0.01, 0, 2
                )

                self.connect(
                    pon_node, odf_node, patch
                )

                # Cáp trục ODF -> Splitter

                feeder = self.create_fiber(
                    f"FEEDER-{prefix}",
                    area, "feeder",
                    5.99, 4, 1
                )

                self.connect(
                    odf_node, input_node, feeder
                )

                # 6. Tạo 8 cổng đầu ra Splitter

                output_nodes = []

                for number in range(1, 9):

                    output_port, _ = (
                        SplitterPort.objects.get_or_create(
                            splitter=splitter,
                            port_number=number,
                            port_type="output"
                        )
                    )

                    output_node = self.create_node(
                        f"NODE-SPL-{prefix}-OUT-{number}",
                        f"Splitter {prefix} cổng {number}",
                        splitter_port=output_port
                    )

                    output_nodes.append(output_node)

                    # Liên kết nội bộ bộ chia quang

                    self.connect(input_node, output_node)

                # 7. Tạo ONT và thuê bao

                ont_count = subscriber_counts[
                    area_index
                ][split_index]

                for number in range(1, ont_count + 1):

                    subscriber_index += 1

                    ont_code = f"ONT-{subscriber_index:03d}"

                    ont, _ = ONT.objects.get_or_create(
                        code=ont_code,
                        defaults={
                            "name": f"ONT thuê bao {subscriber_index}",
                            "area": area,
                            "manufacturer": "Demo",
                            "model": "GPON ONT",
                            "serial_number": (
                                f"DEMO{subscriber_index:08d}"
                            ),
                            "rx_power": -11.3,
                            "tx_power": 2.0,
                        }
                    )

                    ont_node = self.create_node(
                        f"NODE-{ont_code}",
                        ont_code,
                        ont=ont
                    )

                    drop = self.create_fiber(
                        f"DROP-{subscriber_index:03d}",
                        area, "drop",
                        2.0, 2, 1
                    )

                    self.connect(
                        output_nodes[number - 1],
                        ont_node,
                        drop
                    )

                    Subscriber.objects.get_or_create(
                        code=f"TB-{subscriber_index:03d}",
                        defaults={
                            "full_name": (
                                f"Khách hàng mẫu {subscriber_index:03d}"
                            ),
                            "address": f"Địa chỉ mẫu - {area_name}",
                            "area": area,
                            "ont": ont,
                            "package_name": "Internet Demo",
                            "download_speed": 150,
                            "upload_speed": 150,
                            "status": "active"
                        }
                    )

        self.stdout.write(
            self.style.SUCCESS(
                "TAO DU LIEU GPON THANH CONG!"
            )
        )

        self.stdout.write(f"Khu vuc: {Area.objects.count()}")
        self.stdout.write(f"OLT: {OLT.objects.count()}")
        self.stdout.write(f"PON: {PONPort.objects.count()}")
        self.stdout.write(f"ODF: {ODF.objects.count()}")
        self.stdout.write(f"ODF Port: {ODFPort.objects.count()}")
        self.stdout.write(f"Splitter: {Splitter.objects.count()}")
        self.stdout.write(f"Splitter Port: {SplitterPort.objects.count()}")
        self.stdout.write(f"ONT: {ONT.objects.count()}")
        self.stdout.write(f"Thue bao: {Subscriber.objects.count()}")
        self.stdout.write(f"Nut mang: {NetworkNode.objects.count()}")
        self.stdout.write(f"Tuyen cap: {FiberSegment.objects.count()}")
        self.stdout.write(f"Ket noi: {Connection.objects.count()}")
