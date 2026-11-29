
import json
import math

from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import (
    login_required,
    permission_required
)
from django.views.decorators.http import (
    require_GET,
    require_POST
)
from django.db import transaction

from devices.models import Area
from .models import NetworkNode, Connection


def get_node_info(node):

    if node.pon_port_id:
        device = node.pon_port.olt
        return {
            "type": "pon",
            "label": f"{device.code} / PON {node.pon_port.port_number}",
            "area_id": device.area_id,
            "status": node.pon_port.status
            if device.status == "active"
            else device.status
        }

    if node.odf_port_id:
        device = node.odf_port.odf
        return {
            "type": "odf",
            "label": f"{device.code} / Port {node.odf_port.port_number}",
            "area_id": device.area_id,
            "status": node.odf_port.status
            if device.status == "active"
            else device.status
        }

    if node.splitter_port_id:
        port = node.splitter_port
        device = port.splitter

        return {
            "type": "splitter",
            "label": (
                f"{device.code}\n"
                f"1:{device.split_ratio} - "
                f"{port.port_type} {port.port_number}"
            ),
            "area_id": device.area_id,
            "status": port.status
            if device.status == "active"
            else device.status
        }

    if node.ont_id:
        return {
            "type": "ont",
            "label": node.ont.code,
            "area_id": node.ont.area_id,
            "status": node.ont.status
        }

    return {
        "type": "unknown",
        "label": node.name,
        "area_id": None,
        "status": "inactive"
    }


@login_required
@permission_required(
    "topology.view_networknode",
    raise_exception=True
)
@permission_required(
    "topology.view_connection",
    raise_exception=True
)
def index(request):

    areas = Area.objects.all().order_by("name")

    return render(
        request,
        "topology/index.html",
        {"areas": areas}
    )


@login_required
@permission_required(
    "topology.view_networknode",
    raise_exception=True
)
@permission_required(
    "topology.view_connection",
    raise_exception=True
)
@require_GET
def topology_data(request):

    area_id = request.GET.get("area", "")

    if area_id and not area_id.isdigit():
        return JsonResponse(
            {"error": "Khu vực không hợp lệ."},
            status=400
        )

    nodes = NetworkNode.objects.select_related(
        "pon_port__olt",
        "odf_port__odf",
        "splitter_port__splitter",
        "ont"
    ).all()

    elements = []
    node_ids = set()

    for node in nodes:

        info = get_node_info(node)

        if area_id:
            if str(info["area_id"]) != area_id:
                continue

        node_ids.add(node.pk)

        elements.append({
            "data": {
                "id": f"n{node.pk}",
                "db_id": node.pk,
                "code": node.code,
                "name": node.name,
                **info
            },
            "position": {
                "x": float(node.position_x),
                "y": float(node.position_y)
            }
        })

    connections = Connection.objects.filter(
        source_id__in=node_ids,
        target_id__in=node_ids
    ).select_related("fiber")

    for connection in connections:

        fiber = connection.fiber

        elements.append({
            "data": {
                "id": f"e{connection.pk}",
                "source": f"n{connection.source_id}",
                "target": f"n{connection.target_id}",

                "label": (
                    f"{fiber.length_km} km"
                    if fiber else ""
                ),

                "fiber_code": (
                    fiber.code if fiber else "Nội bộ"
                ),

                "length": (
                    float(fiber.length_km)
                    if fiber else 0
                ),

                "downstream_loss": (
                    float(fiber.downstream_loss)
                    if fiber else 0
                ),

                "upstream_loss": (
                    float(fiber.upstream_loss)
                    if fiber else 0
                ),

                "status": (
                    "inactive"
                    if not connection.is_active
                    else fiber.status
                    if fiber else "active"
                )
            }
        })

    return JsonResponse({
        "elements": elements,
        "total_nodes": len(node_ids),
        "total_connections": len(elements) - len(node_ids),
        "can_edit": request.user.has_perm(
            "topology.change_networknode"
        )
    })


@login_required
@permission_required(
    "topology.change_networknode",
    raise_exception=True
)
@require_POST
def save_positions(request):

    try:
        data = json.loads(request.body)

        positions = data["positions"]

        if not isinstance(positions, list):
            raise ValueError

        if len(positions) > 10000:
            raise ValueError

        updates = []

        for item in positions:

            node_id = int(item["id"])
            x = float(item["x"])
            y = float(item["y"])

            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError

            if abs(x) > 100000 or abs(y) > 100000:
                raise ValueError

            updates.append((node_id, x, y))

        with transaction.atomic():

            for node_id, x, y in updates:

                count = NetworkNode.objects.filter(
                    pk=node_id
                ).update(
                    position_x=x,
                    position_y=y
                )

                if count != 1:
                    raise ValueError

        return JsonResponse({
            "success": True,
            "message": "Đã lưu vị trí sơ đồ."
        })

    except (
        ValueError, TypeError, KeyError,
        AttributeError, OverflowError
    ):

        return JsonResponse({
            "success": False,
            "message": "Dữ liệu vị trí không hợp lệ."
        }, status=400)
