
from collections import defaultdict, deque

from devices.models import OLT, ODF, Splitter, ONT
from topology.models import NetworkNode, Connection, FiberSegment
from subscribers.models import Subscriber


class FaultSimulationError(Exception):
    pass


# Các loại sự cố được hỗ trợ
FAULT_MODELS = {
    "fiber": FiberSegment,
    "olt": OLT,
    "odf": ODF,
    "splitter": Splitter,
    "ont": ONT,
}


def node_is_active(node):
    """
    Kiểm tra trạng thái thiết bị và cổng mạng.
    """

    if node.pon_port_id:
        return (
            node.pon_port.status == "active"
            and node.pon_port.olt.status == "active"
        )

    if node.odf_port_id:
        return (
            node.odf_port.status == "active"
            and node.odf_port.odf.status == "active"
        )

    if node.splitter_port_id:
        return (
            node.splitter_port.status == "active"
            and node.splitter_port.splitter.status == "active"
        )

    if node.ont_id:
        return node.ont.status == "active"

    return False


def bfs(graph, roots, blocked_nodes=None):
    """
    Duyệt đồ thị bằng thuật toán BFS.

    graph: danh sách kề
    roots: danh sách cổng PON nguồn
    blocked_nodes: các nút bị hỏng
    """

    blocked_nodes = set(blocked_nodes or [])

    visited = set()

    queue = deque()

    for root in roots:
        if root not in blocked_nodes:
            visited.add(root)
            queue.append(root)

    while queue:

        current = queue.popleft()

        for neighbor in graph.get(current, []):

            if neighbor in blocked_nodes:
                continue

            if neighbor not in visited:

                visited.add(neighbor)

                queue.append(neighbor)

    return visited


def simulate_fault(fault_type, target_id):
    """
    Mô phỏng sự cố mạng GPON.

    Không cập nhật trạng thái thiết bị trong MySQL.
    """

    # 1. Kiểm tra loại sự cố

    model = FAULT_MODELS.get(fault_type)

    if model is None:
        raise FaultSimulationError(
            "Loại sự cố không hợp lệ."
        )

    try:
        target_id = int(target_id)
    except (ValueError, TypeError):
        raise FaultSimulationError(
            "Thiết bị hoặc tuyến cáp không hợp lệ."
        )

    target = model.objects.filter(
        pk=target_id
    ).first()

    if target is None:
        raise FaultSimulationError(
            "Không tìm thấy đối tượng mô phỏng."
        )

    # 2. Lấy toàn bộ nút mạng

    nodes = list(
        NetworkNode.objects.select_related(
            "pon_port__olt",
            "odf_port__odf",
            "splitter_port__splitter",
            "ont",
        )
    )

    node_map = {
        node.id: node
        for node in nodes
    }

    active_nodes = {
        node.id
        for node in nodes
        if node_is_active(node)
    }

    # 3. Xác định các cổng PON nguồn

    roots = [
        node.id
        for node in nodes
        if node.pon_port_id
        and node.id in active_nodes
    ]

    # 4. Lấy danh sách kết nối

    connections = list(
        Connection.objects.select_related(
            "fiber"
        )
    )

    # 5. Xác định các nút bị sự cố

    blocked_nodes = set()

    for node in nodes:

        if fault_type == "olt":

            if (
                node.pon_port_id
                and node.pon_port.olt_id == target_id
            ):
                blocked_nodes.add(node.id)

        elif fault_type == "odf":

            if (
                node.odf_port_id
                and node.odf_port.odf_id == target_id
            ):
                blocked_nodes.add(node.id)

        elif fault_type == "splitter":

            if (
                node.splitter_port_id
                and node.splitter_port.splitter_id == target_id
            ):
                blocked_nodes.add(node.id)

        elif fault_type == "ont":

            if node.ont_id == target_id:
                blocked_nodes.add(node.id)

    # 6. Xác định kết nối cáp bị đứt

    blocked_edges = set()

    if fault_type == "fiber":

        blocked_edges = {
            connection.id
            for connection in connections
            if connection.fiber_id == target_id
        }

        if not blocked_edges:
            raise FaultSimulationError(
                "Tuyến cáp chưa được kết nối vào sơ đồ mạng."
            )

    elif not blocked_nodes:

        raise FaultSimulationError(
            "Thiết bị chưa được kết nối vào sơ đồ mạng."
        )

    # 7. Xây dựng hai đồ thị

    normal_graph = defaultdict(list)

    fault_graph = defaultdict(list)

    for connection in connections:

        source = connection.source_id

        target_node = connection.target_id

        # Bỏ qua kết nối vốn không hoạt động

        if not connection.is_active:
            continue

        if (
            source not in active_nodes
            or target_node not in active_nodes
        ):
            continue

        if (
            connection.fiber_id
            and connection.fiber.status != "active"
        ):
            continue

        # Đồ thị trước sự cố

        normal_graph[source].append(
            target_node
        )

        # Đồ thị sau sự cố

        if connection.id in blocked_edges:
            continue

        if (
            source in blocked_nodes
            or target_node in blocked_nodes
        ):
            continue

        fault_graph[source].append(
            target_node
        )

    # 8. Chạy BFS trước và sau sự cố

    reachable_before = bfs(
        normal_graph,
        roots
    )

    reachable_after = bfs(
        fault_graph,
        roots,
        blocked_nodes
    )

    # 9. Xác định các nút mất kết nối

    affected_node_ids = (
        reachable_before - reachable_after
    )

    # 10. Xác định ONT bị ảnh hưởng

    affected_ont_ids = {
        node_map[node_id].ont_id
        for node_id in affected_node_ids
        if node_map[node_id].ont_id
    }

    online_ont_ids = {
        node_map[node_id].ont_id
        for node_id in reachable_after
        if node_map[node_id].ont_id
    }

    affected_onts = ONT.objects.filter(
        id__in=affected_ont_ids
    ).order_by("code")

    # 11. Lấy danh sách thuê bao

    subscribers = Subscriber.objects.filter(
        ont_id__in=affected_ont_ids
    ).select_related(
        "ont",
        "area"
    ).order_by("code")

    subscriber_data = []

    for subscriber in subscribers:

        subscriber_data.append({
            "code": subscriber.code,
            "full_name": subscriber.full_name,
            "phone": subscriber.phone,
            "address": subscriber.address,
            "area": subscriber.area.name,
            "ont": subscriber.ont.code,
            "package": subscriber.package_name,
            "status": subscriber.status,
        })

    # 12. Xác định các kết nối bị ảnh hưởng

    affected_edge_ids = set(blocked_edges)

    for connection in connections:

        if (
            connection.source_id in affected_node_ids
            or connection.target_id in affected_node_ids
        ):
            affected_edge_ids.add(
                connection.id
            )

    # 13. Danh sách ONT đã mất kết nối
    # từ trước khi mô phỏng

    total_onts = ONT.objects.count()

    before_ont_ids = {
        node_map[node_id].ont_id
        for node_id in reachable_before
        if node_map[node_id].ont_id
    }

    offline_before = (
        total_onts - len(before_ont_ids)
    )

    # 14. Tính tỷ lệ ảnh hưởng

    affected_count = len(affected_ont_ids)

    affected_percent = (
        round(
            affected_count / len(before_ont_ids) * 100,
            2
        )
        if before_ont_ids else 0
    )

    # 15. Trả về kết quả mô phỏng

    return {

        "fault_type": fault_type,

        "target_id": target_id,

        "target_code": target.code,

        "target_name": target.name,

        "total_onts": total_onts,

        "online_before": len(before_ont_ids),

        "offline_before": offline_before,

        "online_after": len(online_ont_ids),

        "offline_after": (
            total_onts - len(online_ont_ids)
        ),

        "affected_onts": affected_count,

        "affected_subscribers": len(
            subscriber_data
        ),

        "affected_active_subscribers": sum(
            1 for item in subscriber_data
            if item["status"] == "active"
        ),

        "affected_percent": affected_percent,

        "affected_nodes": len(
            affected_node_ids
        ),

        "affected_connections": len(
            affected_edge_ids
        ),

        "blocked_node_ids": sorted(
            blocked_nodes
        ),

        "blocked_edge_ids": sorted(
            blocked_edges
        ),

        "affected_node_ids": sorted(
            affected_node_ids
        ),

        "affected_edge_ids": sorted(
            affected_edge_ids
        ),

        "ont_list": [
            {
                "id": ont.id,
                "code": ont.code,
                "name": ont.name,
            }
            for ont in affected_onts
        ],

        "subscribers": subscriber_data,
    }
