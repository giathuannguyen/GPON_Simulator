
from topology.models import NetworkNode, Connection


class OpticalBudgetError(Exception):
    pass


def find_optical_path(ont_id):
    """
    Truy ngược đường truyền từ ONT đến cổng PON.
    """

    current = NetworkNode.objects.filter(
        ont_id=ont_id
    ).first()

    if current is None:
        raise OpticalBudgetError(
            "ONT chưa được kết nối vào sơ đồ mạng."
        )

    nodes = []
    connections = []
    visited = set()

    while True:

        if current.pk in visited:
            raise OpticalBudgetError(
                "Phát hiện vòng lặp trong sơ đồ mạng."
            )

        visited.add(current.pk)
        nodes.append(current)

        if current.pon_port_id:
            break

        incoming = list(
            Connection.objects.filter(
                target=current
            ).select_related("source", "fiber")[:2]
        )

        if not incoming:
            raise OpticalBudgetError(
                "Không tìm thấy đường truyền đến OLT."
            )

        if len(incoming) > 1:
            raise OpticalBudgetError(
                "Nút mạng có nhiều kết nối đầu vào."
            )

        connection = incoming[0]

        connections.append(connection)

        current = connection.source

    nodes.reverse()
    connections.reverse()

    return nodes, connections


def calculate_optical_budget(
    ont_id,
    margin=3.0,
    budget_min=13.0,
    budget_max=28.0
):

    nodes, connections = find_optical_path(ont_id)

    total_distance = 0.0
    fiber_down = 0.0
    fiber_up = 0.0

    splice_loss = 0.0
    connector_loss = 0.0
    splitter_loss = 0.0

    splice_count = 0
    connector_count = 0

    splitters = set()
    details = []
    warnings = []

    for connection in connections:

        if not connection.is_active:
            warnings.append(
                f"Kết nối {connection.pk} không hoạt động."
            )

        fiber = connection.fiber

        if fiber is None:
            continue

        length = float(fiber.length_km)

        down = length * float(
            fiber.attenuation_1490
        )

        up = length * float(
            fiber.attenuation_1310
        )

        splice = (
            fiber.splice_count
            * float(fiber.splice_loss)
        )

        connector = (
            fiber.connector_count
            * float(fiber.connector_loss)
        )

        total_distance += length

        fiber_down += down
        fiber_up += up

        splice_loss += splice
        connector_loss += connector

        splice_count += fiber.splice_count
        connector_count += fiber.connector_count

        if fiber.status != "active":
            warnings.append(
                f"Tuyến cáp {fiber.code} không hoạt động."
            )

        details.append({
            "name": fiber.code,
            "type": "Cáp quang",
            "distance": round(length, 3),
            "down": round(
                down + splice + connector, 3
            ),
            "up": round(
                up + splice + connector, 3
            )
        })

    for node in nodes:

        device = None
        port = None

        if node.pon_port_id:
            port = node.pon_port
            device = port.olt

        elif node.odf_port_id:
            port = node.odf_port
            device = port.odf

        elif node.splitter_port_id:
            port = node.splitter_port
            device = port.splitter

        elif node.ont_id:
            device = node.ont

        if device and device.status != "active":
            warnings.append(
                f"Thiết bị {device.code} không hoạt động."
            )

        if port and port.status != "active":
            warnings.append(
                f"Cổng tại {node.code} không hoạt động."
            )

        if node.splitter_port_id:

            splitter = node.splitter_port.splitter

            if splitter.pk in splitters:
                continue

            splitters.add(splitter.pk)

            loss = float(splitter.insertion_loss)

            splitter_loss += loss

            details.append({
                "name": splitter.code,
                "type": f"Splitter 1:{splitter.split_ratio}",
                "distance": 0,
                "down": round(loss, 3),
                "up": round(loss, 3)
            })

    physical_down = (
        fiber_down
        + splice_loss
        + connector_loss
        + splitter_loss
    )

    physical_up = (
        fiber_up
        + splice_loss
        + connector_loss
        + splitter_loss
    )

    design_down = physical_down + margin
    design_up = physical_up + margin

    pon = nodes[0].pon_port
    ont = nodes[-1].ont

    olt_tx = float(pon.tx_power)

    ont_tx = (
        float(ont.tx_power)
        if ont.tx_power is not None
        else None
    )

    ont_rx = olt_tx - physical_down

    olt_rx = (
        ont_tx - physical_up
        if ont_tx is not None
        else None
    )

    passed = (
        physical_down >= budget_min
        and physical_up >= budget_min
        and design_down <= budget_max
        and design_up <= budget_max
    )

    warnings = list(dict.fromkeys(warnings))

    return {
        "olt": pon.olt.code,
        "pon": pon.port_number,
        "ont": ont.code,

        "distance": round(total_distance, 3),

        "splice_count": splice_count,
        "connector_count": connector_count,
        "splitter_count": len(splitters),

        "fiber_down": round(fiber_down, 2),
        "fiber_up": round(fiber_up, 2),

        "splice_loss": round(splice_loss, 2),
        "connector_loss": round(connector_loss, 2),
        "splitter_loss": round(splitter_loss, 2),

        "physical_down": round(physical_down, 2),
        "physical_up": round(physical_up, 2),

        "design_down": round(design_down, 2),
        "design_up": round(design_up, 2),

        "margin": margin,
        "budget_min": budget_min,
        "budget_max": budget_max,

        "remaining_down": round(
            budget_max - design_down, 2
        ),

        "remaining_up": round(
            budget_max - design_up, 2
        ),

        "olt_tx": olt_tx,
        "ont_tx": ont_tx,

        "ont_rx": round(ont_rx, 2),

        "olt_rx": (
            round(olt_rx, 2)
            if olt_rx is not None
            else None
        ),

        "passed": passed,
        "path_active": not warnings,

        "warnings": warnings,
        "details": details,

        "path": [
            node.code for node in nodes
        ]
    }
