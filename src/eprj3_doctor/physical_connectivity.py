"""E008 physical copper connectivity for a conservative, fully modelled net subset.

The module is deliberately independent from the benchmark oracle.  It consumes
only Doctor's IR and builds a same-net contact graph in millimetres.

Supported copper geometry (the only objects admitted to the graph):
- copper pads: plated, normal RECT, ELLIPSE or OVAL pads at any finite rotation
  angle (CCW world convention matching project_parser) without holes on a known
  outer layer, plus plated round-hole through-hole pads with a Multi(12) span
  whose outer copper is RECT, ELLIPSE or OVAL at any finite rotation angle.
  Round plated holes spanning all layers are modelled as solid outer copper for
  same-net contact across Top/Bottom and Inner1..Inner32, like the existing
  through-via;
- pad copper must have no slot, rounded RECT corner, material offset beyond the
  contact tolerance, or special-pad structure;
- LINE tracks on Top (1), Bottom (2), or Inner1..Inner32 (15..46) copper layers,
  positive finite width;
- circular NORMAL through-vias with a known full Multi(12) span, positive
  finite outer diameter.  The via is modelled as a solid disk of its outer
  diameter for contact purposes across Top/Bottom and Inner1..Inner32 (the
  drill hole is not subtracted).

Everything else on a candidate net (ARC, copper pours/POLY/FILL, POLYGON or
other unusual pads, blind/buried/unknown-span vias, missing or non-copper
layers, unknown/non-finite numeric fields) makes the *whole net* indeterminate:
no open-circuit finding is emitted for that net and it is not counted as
checked.  Unrouted multi-pad nets belong to E007 and are excluded here.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

CONTACT_TOLERANCE_MM = 0.001
INNER_COPPER_LAYER_IDS = frozenset(range(15, 47))  # EasyEDA Pro Inner1..Inner32
ALL_COPPER_LAYER_IDS = frozenset((1, 2, *range(15, 47)))
_FLOAT_EPS = 1e-9


def _num(value: Any) -> float | None:
    """Strict finite numeric value (booleans and numeric strings are rejected)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _layer(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _net(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _scope_key_of(obj: dict[str, Any]) -> tuple[str, str]:
    """Same typed scope contract as the rest of the rule engine."""
    pcb_uuid = obj.get("pcb_uuid")
    if pcb_uuid:
        return ("pcb", str(pcb_uuid))
    board_uuid = obj.get("board_uuid")
    if board_uuid:
        return ("board", str(board_uuid))
    return ("__unscoped__", "")


# ---------------------------------------------------------------------------
# Planar distance helpers (all coordinates in mm)


def _point_segment_distance(
    px: float, py: float, ax: float, ay: float, bx: float, by: float
) -> float:
    dx = bx - ax
    dy = by - ay
    den = dx * dx + dy * dy
    if den <= 1e-18:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / den))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _orient(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _on_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> bool:
    return (
        min(ax, bx) - 1e-12 <= px <= max(ax, bx) + 1e-12
        and min(ay, by) - 1e-12 <= py <= max(ay, by) + 1e-12
    )


def _segments_intersect(
    ax: float, ay: float, bx: float, by: float,
    cx: float, cy: float, dx: float, dy: float,
) -> bool:
    o1 = _orient(ax, ay, bx, by, cx, cy)
    o2 = _orient(ax, ay, bx, by, dx, dy)
    o3 = _orient(cx, cy, dx, dy, ax, ay)
    o4 = _orient(cx, cy, dx, dy, bx, by)
    eps = 1e-12
    if ((o1 > eps and o2 < -eps) or (o1 < -eps and o2 > eps)) and (
        (o3 > eps and o4 < -eps) or (o3 < -eps and o4 > eps)
    ):
        return True
    if abs(o1) <= eps and _on_segment(cx, cy, ax, ay, bx, by):
        return True
    if abs(o2) <= eps and _on_segment(dx, dy, ax, ay, bx, by):
        return True
    if abs(o3) <= eps and _on_segment(ax, ay, cx, cy, dx, dy):
        return True
    if abs(o4) <= eps and _on_segment(bx, by, cx, cy, dx, dy):
        return True
    return False


def _segment_segment_distance(
    ax: float, ay: float, bx: float, by: float,
    cx: float, cy: float, dx: float, dy: float,
) -> float:
    if _segments_intersect(ax, ay, bx, by, cx, cy, dx, dy):
        return 0.0
    return min(
        _point_segment_distance(ax, ay, cx, cy, dx, dy),
        _point_segment_distance(bx, by, cx, cy, dx, dy),
        _point_segment_distance(cx, cy, ax, ay, bx, by),
        _point_segment_distance(dx, dy, ax, ay, bx, by),
    )


def _point_rect_distance(px: float, py: float, node: dict[str, Any]) -> float:
    dx = max(abs(px - node["cx"]) - node["hw"], 0.0)
    dy = max(abs(py - node["cy"]) - node["hh"], 0.0)
    return math.hypot(dx, dy)


def _segment_rect_distance(
    ax: float, ay: float, bx: float, by: float, node: dict[str, Any]
) -> float:
    cx, cy, hw, hh = node["cx"], node["cy"], node["hw"], node["hh"]
    # Endpoint inside/on rectangle or segment crossing an edge -> distance zero.
    if abs(ax - cx) <= hw + 1e-12 and abs(ay - cy) <= hh + 1e-12:
        return 0.0
    if abs(bx - cx) <= hw + 1e-12 and abs(by - cy) <= hh + 1e-12:
        return 0.0
    corners = (
        (cx - hw, cy - hh),
        (cx + hw, cy - hh),
        (cx + hw, cy + hh),
        (cx - hw, cy + hh),
    )
    for idx in range(4):
        c1 = corners[idx]
        c2 = corners[(idx + 1) % 4]
        if _segments_intersect(ax, ay, bx, by, c1[0], c1[1], c2[0], c2[1]):
            return 0.0
    return min(
        _point_rect_distance(ax, ay, node),
        _point_rect_distance(bx, by, node),
        *(_point_segment_distance(cx0, cy0, ax, ay, bx, by) for cx0, cy0 in corners),
    )


# ---------------------------------------------------------------------------
# Convex support mappings for true ellipses and contact tests against them.
#
# RECT/RECT, line/RECT, circle/circle and circle/line retain their closed-form
# distance paths below.  ELLIPSE/OVAL copper has no equally simple parallel
# offset formula, so its core is tested with 2-D GJK on exact analytic support
# points.  Line width and via radius remain core margins; contact tolerance is
# added to the same margin.  No polygon/polyline approximation of an ellipse
# enters the result.


def _core_support(node: dict[str, Any], dx: float, dy: float) -> tuple[float, float]:
    """Support point of the zero-radius convex core, for direction (dx, dy)."""
    kind = node["kind"]
    if kind == "line":
        a = (node["ax"], node["ay"])
        b = (node["bx"], node["by"])
        return a if a[0] * dx + a[1] * dy >= b[0] * dx + b[1] * dy else b
    if kind == "via":
        return node["cx"], node["cy"]
    if node.get("rotated"):
        cos_a = node["cos_rot"]
        sin_a = node["sin_rot"]
        # Rotate world query direction by -rot into the pad's local frame.
        ldx = dx * cos_a + dy * sin_a
        ldy = -dx * sin_a + dy * cos_a
        if node.get("shape_kind") == "ellipse":
            rx, ry = node["rx"], node["ry"]
            den = math.hypot(rx * ldx, ry * ldy)
            if den <= 1e-18:
                return node["cx"], node["cy"]
            lx, ly = rx * rx * ldx / den, ry * ry * ldy / den
        else:
            lx = node["hw"] if ldx >= 0.0 else -node["hw"]
            ly = node["hh"] if ldy >= 0.0 else -node["hh"]
        # Rotate local support point by +rot (CCW) back to world coordinates.
        return (
            node["cx"] + lx * cos_a - ly * sin_a,
            node["cy"] + lx * sin_a + ly * cos_a,
        )
    if node.get("shape_kind") == "ellipse":
        rx, ry = node["rx"], node["ry"]
        den = math.hypot(rx * dx, ry * dy)
        if den <= 1e-18:
            return node["cx"], node["cy"]
        return node["cx"] + rx * rx * dx / den, node["cy"] + ry * ry * dy / den
    # Axis-aligned rectangle core.
    return (
        node["cx"] + (node["hw"] if dx >= 0.0 else -node["hw"]),
        node["cy"] + (node["hh"] if dy >= 0.0 else -node["hh"]),
    )


def _core_radius(node: dict[str, Any]) -> float:
    kind = node["kind"]
    if kind == "line":
        return node["half_width"]
    if kind == "via":
        return node["r"]
    return 0.0


def _update_simplex(
    simplex: list[tuple[float, float]], d: tuple[float, float]
) -> tuple[bool, tuple[float, float]]:
    """Reduce a 2-D GJK simplex and choose the next search direction."""
    a = simplex[-1]
    aox, aoy = -a[0], -a[1]
    small = 1e-24
    if len(simplex) == 2:
        b = simplex[0]
        abx, aby = b[0] - a[0], b[1] - a[1]
        if abx * aox + aby * aoy > 0.0:
            # (AB × AO) × AB: perpendicular to AB on the side of the origin.
            d = (aox * (abx * abx + aby * aby) - abx * (aox * abx + aoy * aby),
                 aoy * (abx * abx + aby * aby) - aby * (aox * abx + aoy * aby))
            if d[0] * d[0] + d[1] * d[1] <= small:
                return True, d  # origin lies on this simplex edge
            return False, d
        simplex[:] = [a]
        if aox * aox + aoy * aoy <= small:
            return True, (0.0, 0.0)
        return False, (aox, aoy)

    # Newest A is simplex[-1], older B=simplex[1], C=simplex[0].
    b, c = simplex[1], simplex[0]
    abx, aby = b[0] - a[0], b[1] - a[1]
    acx, acy = c[0] - a[0], c[1] - a[1]
    # Perpendiculars to AB (away from C) and AC (away from B).
    abpx = abx * (acx * abx + acy * aby) - acx * (abx * abx + aby * aby)
    abpy = aby * (acx * abx + acy * aby) - acy * (abx * abx + aby * aby)
    acpx = acx * (abx * acx + aby * acy) - abx * (acx * acx + acy * acy)
    acpy = acy * (abx * acx + aby * acy) - aby * (acx * acx + acy * acy)
    if abpx * aox + abpy * aoy > 0.0:
        simplex[:] = [b, a]
        if abpx * abpx + abpy * abpy <= small:
            return True, (0.0, 0.0)
        return False, (abpx, abpy)
    if acpx * aox + acpy * aoy > 0.0:
        simplex[:] = [c, a]
        if acpx * acpx + acpy * acpy <= small:
            return True, (0.0, 0.0)
        return False, (acpx, acpy)
    return True, (0.0, 0.0)


def _convex_contact(a: dict[str, Any], b: dict[str, Any], tol: float) -> bool:
    """Return whether two convex copper cores are within radius sum + tolerance."""
    margin = _core_radius(a) + _core_radius(b) + tol + _FLOAT_EPS

    def support(dx: float, dy: float) -> tuple[float, float]:
        norm = math.hypot(dx, dy)
        if norm <= 1e-18:
            dx, dy, norm = 1.0, 0.0, 1.0
        ax, ay = _core_support(a, dx, dy)
        bx, by = _core_support(b, -dx, -dy)
        return ax - bx + margin * dx / norm, ay - by + margin * dy / norm

    p = support(1.0, 0.0)
    if p[0] * p[0] + p[1] * p[1] <= 1e-24:
        return True
    simplex = [p]
    d = (-p[0], -p[1])
    for _ in range(96):
        p = support(d[0], d[1])
        if p[0] * d[0] + p[1] * d[1] < -1e-12:
            return False
        # A repeated extreme point means the support plane did not advance:
        # the origin is outside the Minkowski difference.
        if any(math.hypot(p[0] - q[0], p[1] - q[1]) <= 1e-11 for q in simplex):
            return False
        simplex.append(p)
        hit, d = _update_simplex(simplex, d)
        if hit:
            return True
        if d[0] * d[0] + d[1] * d[1] <= 1e-24:
            return True
    # Smooth strictly-convex shapes converge well inside this budget.  If an
    # extreme numerical case exhausts it, err toward contact so E008 does not
    # publish an unproven open-circuit finding.
    return True


# ---------------------------------------------------------------------------
# Conservative object modelling


def _indeterminate(
    kind: str,
    obj: dict[str, Any],
    net_name: str,
    reason: str,
    detail: str,
    scope_key: tuple[str, str],
) -> dict[str, Any]:
    return {
        "object_type": kind,
        "object_id": obj.get("id"),
        "net_name": net_name,
        "pcb_uuid": obj.get("pcb_uuid"),
        "board_uuid": obj.get("board_uuid"),
        "scope": scope_key[0],
        "scope_id": scope_key[1],
        "layer_id": obj.get("layer_id"),
        "file": obj.get("file"),
        "line": obj.get("line"),
        "reason": reason,
        "detail": detail,
    }


def _model_pad(
    pad: dict[str, Any],
    comp_by_id: dict[str, dict[str, Any]],
    tol: float,
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """Return (node, reason, detail); node is None when unsupported/ambiguous."""
    if not isinstance(pad, dict):
        return None, "invalid_pad_record", "焊盘记录不是对象，无法建模。"
    shape = pad.get("shape")
    if shape not in ("RECT", "ELLIPSE", "OVAL"):
        return (
            None,
            "unsupported_pad_shape",
            f"焊盘形状 {shape!r} 不在轴对齐 RECT/ELLIPSE/OVAL 子集内（多边形或未知异形不猜测几何）。",
        )
    if pad.get("pad_type") != "NORMAL":
        return (
            None,
            "unsupported_pad_type",
            f"焊盘 pad_type={pad.get('pad_type')!r} 不是普通 NORMAL 焊盘。",
        )
    if pad.get("plated", True) is not True:
        return None, "unsupported_pad_plating", "焊盘非电镀，不能作为同网络铜导体。"

    def _optional_zero(key: str) -> float | None:
        value = pad.get(key, 0.0)
        if value is None:
            return None
        parsed = _num(value)
        if parsed is None:
            return None
        return parsed

    hole_w = _num(pad.get("hole_width_mm", 0.0))
    hole_h = _num(pad.get("hole_height_mm", 0.0))
    if hole_w is None or hole_h is None or hole_w < 0 or hole_h < 0:
        return None, "unsupported_pad_hole", "焊盘孔尺寸缺失或非法，无法确认无孔或圆形通孔几何。"
    through_hole = hole_w > 0 or hole_h > 0
    if through_hole:
        hole_type = pad.get("hole_type")
        if not isinstance(hole_type, str) or hole_type.strip().upper() != "ROUND":
            return (
                None,
                "unsupported_pad_hole_or_slot",
                f"焊盘 hole_type={hole_type!r} 不是圆形 ROUND 通孔；槽孔及未知孔形不在 E008 子集内。",
            )
        if hole_w <= 0 or hole_h <= 0 or abs(hole_w - hole_h) > tol + _FLOAT_EPS:
            return (
                None,
                "unsupported_pad_hole_or_slot",
                "通孔宽高不是正有限且相等的圆孔，无法按圆形贯通孔建模。",
            )
        hole_corner = _optional_zero("hole_corner_radius_mm")
        if hole_corner is None or abs(hole_corner) > tol + _FLOAT_EPS:
            return (
                None,
                "unsupported_pad_hole_or_slot",
                "通孔带非法或非零的孔角结构，圆形贯通模型未覆盖。",
            )
    if hole_w < 0 or hole_h < 0:
        return None, "unsupported_pad_hole", "焊盘孔尺寸为负。"
    special = pad.get("special_pad_types")
    if special is None:
        special = pad.get("specialPad", [])
    if special not in (None, [], ()):
        return None, "unsupported_pad_variant", "焊盘带 specialPad 特殊结构，无法按简单铜形建模。"

    corner_radius = _optional_zero("corner_radius_mm")
    offset_x = _optional_zero("pad_offset_x_mm")
    offset_y = _optional_zero("pad_offset_y_mm")
    if corner_radius is None or offset_x is None or offset_y is None:
        return None, "unsupported_pad_variant", "焊盘圆角/偏移字段非法，无法确认完整铜形。"
    if corner_radius > _FLOAT_EPS:
        return None, "unsupported_pad_variant", "带非零圆角的焊盘不在轴对齐 RECT/ELLIPSE/OVAL 铜形子集内。"
    # 原生工程有 0.000025–0.000127 mm 量级的浮点 padOffset 噪声；不超过
    # 本规则声明的接触容差时，按居中铜形建模的误差已被容差吸收。
    if abs(offset_x) > tol + _FLOAT_EPS or abs(offset_y) > tol + _FLOAT_EPS:
        return (
            None,
            "unsupported_pad_variant",
            f"焊盘带超出接触容差({tol:g} mm)的 padOffset 偏移，中心与铜形关系未完整建模。",
        )

    rotation_raw = pad.get("rotation_deg", pad.get("rotation", 0.0))
    if rotation_raw is None:
        return None, "unsupported_pad_rotation", "焊盘旋转未知，无法确认铜形朝向。"
    rotation = _num(rotation_raw)
    if rotation is None:
        return None, "unsupported_pad_rotation", "焊盘旋转字段非有限数值。"
    rem = rotation % 360.0
    rotated = min(abs(rem), abs(rem - 360.0), abs(rem - 180.0)) > 1e-6

    layer_id = _layer(pad.get("layer_id"))
    source = pad.get("source")
    if through_hole:
        if layer_id != 12:
            return (
                None,
                "unsupported_pad_layer",
                f"圆形通孔焊盘 layer_id={layer_id!r} 不是 Multi(12)，贯通范围不明确。",
            )
        if source == "footprint_instance":
            comp = comp_by_id.get(str(pad.get("component_id")))
            comp_layer = _layer((comp or {}).get("layer_id"))
            if comp is None or comp_layer not in (1, 2):
                return None, "unsupported_pad_layer", "封装实例的父器件缺失或层未知，无法确认通孔所在外层。"
        elif source not in (None, "standalone"):
            return None, "unsupported_pad_layer", f"焊盘来源 {source!r} 的通孔层映射未建模。"
        layers = ALL_COPPER_LAYER_IDS
    elif source == "footprint_instance":
        comp = comp_by_id.get(str(pad.get("component_id")))
        comp_layer = _layer((comp or {}).get("layer_id"))
        if comp is None or comp_layer != 1 or layer_id != 1:
            return (
                None,
                "unsupported_pad_layer",
                "封装实例的父器件/焊盘层信息缺失或非已知顶层，无法确认实际导电层。",
            )
        layers = frozenset((1,))
    elif source in (None, "standalone"):
        if layer_id not in (1, 2):
            return (
                None,
                "unsupported_pad_layer",
                f"独立焊盘 layer_id={layer_id!r} 不是已建模的 Top(1)/Bottom(2) 外层。",
            )
        layers = frozenset((layer_id,))
    else:
        return None, "unsupported_pad_layer", f"焊盘来源 {source!r} 的层映射未建模。"

    width = _num(pad.get("width_mm"))
    height = _num(pad.get("height_mm"))
    cx = _num(pad.get("center_x_mm"))
    cy = _num(pad.get("center_y_mm"))
    if (
        width is None or height is None or width <= 0 or height <= 0
        or cx is None or cy is None
    ):
        return None, "invalid_pad_geometry", "焊盘宽度/高度/中心坐标缺失、非有限或不大于零。"
    if through_hole:
        # A round plated hole inside the pad is omitted from same-net contact,
        # matching the solid-disk through-via convention: a trace or another
        # pad reaching a normal annulus crosses outer copper.  Outer geometry
        # must nevertheless contain the complete drill circle.
        radius = hole_w / 2.0
        if shape == "RECT":
            fits = radius < width / 2.0 - _FLOAT_EPS and radius < height / 2.0 - _FLOAT_EPS
        else:
            fits = radius < min(width, height) / 2.0 - _FLOAT_EPS
        if not fits:
            return None, "invalid_pad_hole_geometry", "圆形钻孔未完整落在焊盘外铜形内部。"

    node: dict[str, Any] = {
        "kind": "pad",
        "id": str(pad.get("id")),
        "layers": layers,
        "cx": cx,
        "cy": cy,
        "rotated": rotated,
        "obj": pad,
    }
    if rotated:
        rot_rad = math.radians(rem)
        node.update({
            "rot_rad": rot_rad,
            "cos_rot": math.cos(rot_rad),
            "sin_rot": math.sin(rot_rad),
        })
    if shape == "RECT":
        node.update({"shape_kind": "rect", "hw": width / 2.0, "hh": height / 2.0})
    else:
        # Native sized ELLIPSE/OVAL pads are modeled as elliptical copper (with
        # exact analytic rotation via GJK support mapping when rotated).
        node.update({"shape_kind": "ellipse", "rx": width / 2.0, "ry": height / 2.0})
    return node, None, None


def _model_track(
    trk: dict[str, Any],
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    kind = trk.get("type")
    if kind == "ARC":
        return (
            None,
            "unsupported_copper_arc",
            "ARC 圆弧走线几何未建模；同网络存在 ARC 时 E008 不作直线近似。",
        )
    if kind == "VIA":
        via_type = trk.get("via_type")
        if not isinstance(via_type, str) or via_type.strip().upper() != "NORMAL":
            return (
                None,
                "unsupported_via_type",
                f"过孔 via_type={via_type!r} 不是可确认贯通范围的 NORMAL 通孔（盲/埋/未知范围均不判定）。",
            )
        via_shape = trk.get("via_shape", trk.get("shape"))
        if via_shape is not None and (
            not isinstance(via_shape, str)
            or via_shape.strip().upper() not in ("CIRCLE", "ROUND", "NORMAL")
        ):
            return (
                None,
                "unsupported_via_shape",
                f"过孔 via_shape={via_shape!r} 不是已建模的圆形 NORMAL 通孔。",
            )
        via_layer = trk.get("layer_id")
        if via_layer is not None and _layer(via_layer) != 12:
            return (
                None,
                "unsupported_via_span",
                f"过孔 layer_id={via_layer!r} 不是 Multi(12) 或缺失，贯通范围不明确。",
            )
        unused = trk.get("unused_inner_layers")
        if unused not in (None, [], ()):
            return (
                None,
                "unsupported_via_span",
                "过孔带 unused_inner_layers，贯通连接范围无法按完整 Top-Bottom 通孔处理。",
            )
        cx = _num(trk.get("center_x_mm"))
        cy = _num(trk.get("center_y_mm"))
        diameter = _num(trk.get("via_diameter_mm"))
        if cx is None or cy is None or diameter is None or diameter <= 0:
            return None, "invalid_via_geometry", "过孔中心/外径缺失、非有限或不大于零。"
        return (
            {
                "kind": "via",
                "id": str(trk.get("id")),
                "layers": ALL_COPPER_LAYER_IDS,
                "cx": cx,
                "cy": cy,
                "r": diameter / 2.0,
                "obj": trk,
            },
            None,
            None,
        )
    if kind == "LINE":
        layer_id = _layer(trk.get("layer_id"))
        if layer_id not in ALL_COPPER_LAYER_IDS:
            return (
                None,
                "unsupported_line_layer",
                f"LINE layer_id={layer_id!r} 不是已建模的铜层 Top(1)/Bottom(2)/Inner1-32(15-46)。",
            )
        width = _num(trk.get("width_mm"))
        ax = _num(trk.get("start_x_mm"))
        ay = _num(trk.get("start_y_mm"))
        bx = _num(trk.get("end_x_mm"))
        by = _num(trk.get("end_y_mm"))
        if (
            width is None or width <= 0
            or ax is None or ay is None or bx is None or by is None
        ):
            return None, "invalid_line_geometry", "LINE 线宽或端点坐标缺失、非有限、线宽不大于零。"
        return (
            {
                "kind": "line",
                "id": str(trk.get("id")),
                "layers": frozenset((layer_id,)),
                "layer": layer_id,
                "ax": ax,
                "ay": ay,
                "bx": bx,
                "by": by,
                "half_width": width / 2.0,
                "obj": trk,
            },
            None,
            None,
        )
    return None, "unsupported_copper_type", f"未知铜对象类型 {kind!r}。"


def _nodes_touch(a: dict[str, Any], b: dict[str, Any], tol: float) -> bool:
    if a["layers"].isdisjoint(b["layers"]):
        return False
    if (
        a.get("rotated")
        or b.get("rotated")
        or a.get("shape_kind") == "ellipse"
        or b.get("shape_kind") == "ellipse"
    ):
        return _convex_contact(a, b, tol)
    ka, kb = a["kind"], b["kind"]
    if ka == "pad" and kb == "pad":
        dx = max(abs(a["cx"] - b["cx"]) - a["hw"] - b["hw"], 0.0)
        dy = max(abs(a["cy"] - b["cy"]) - a["hh"] - b["hh"], 0.0)
        return math.hypot(dx, dy) <= tol + _FLOAT_EPS
    if ka == "line" and kb == "line":
        gap = _segment_segment_distance(
            a["ax"], a["ay"], a["bx"], a["by"],
            b["ax"], b["ay"], b["bx"], b["by"],
        )
        return gap <= a["half_width"] + b["half_width"] + tol + _FLOAT_EPS
    if ka == "via" and kb == "via":
        return math.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"]) <= a["r"] + b["r"] + tol + _FLOAT_EPS
    if ka == "line" and kb == "via":
        gap = _point_segment_distance(b["cx"], b["cy"], a["ax"], a["ay"], a["bx"], a["by"])
        return gap <= a["half_width"] + b["r"] + tol + _FLOAT_EPS
    if ka == "via" and kb == "line":
        return _nodes_touch(b, a, tol)
    if ka == "pad" and kb == "via":
        return _point_rect_distance(b["cx"], b["cy"], a) <= b["r"] + tol + _FLOAT_EPS
    if ka == "via" and kb == "pad":
        return _nodes_touch(b, a, tol)
    if ka == "line" and kb == "pad":
        gap = _segment_rect_distance(a["ax"], a["ay"], a["bx"], a["by"], b)
        return gap <= a["half_width"] + tol + _FLOAT_EPS
    if ka == "pad" and kb == "line":
        return _nodes_touch(b, a, tol)
    return False


def _connected_components(nodes: list[dict[str, Any]], tol: float) -> list[dict[str, Any]]:
    count = len(nodes)
    parent = list(range(count))

    def find(item: int) -> int:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(left: int, right: int) -> None:
        rl, rr = find(left), find(right)
        if rl != rr:
            parent[rr] = rl

    for i in range(count):
        for j in range(i + 1, count):
            if _nodes_touch(nodes[i], nodes[j], tol):
                union(i, j)

    grouped: dict[int, list[dict[str, Any]]] = {}
    for idx, node in enumerate(nodes):
        grouped.setdefault(find(idx), []).append(node)

    components: list[dict[str, Any]] = []
    for group in grouped.values():
        pad_nodes = [n for n in group if n["kind"] == "pad"]
        pads = []
        for n in pad_nodes:
            obj = n["obj"]
            pads.append(
                {
                    "pad_id": obj.get("id"),
                    "designator": obj.get("component_designator"),
                    "pad_num": obj.get("num"),
                    "x_mm": obj.get("center_x_mm"),
                    "y_mm": obj.get("center_y_mm"),
                    "file": obj.get("file"),
                    "line": obj.get("line"),
                }
            )
        copper_objects = [
            {
                "kind": n["kind"],
                "id": n["obj"].get("id"),
                "file": n["obj"].get("file"),
                "line": n["obj"].get("line"),
            }
            for n in group
        ]
        components.append(
            {
                "pad_ids": [str(n["id"]) for n in pad_nodes],
                "pad_count": len(pad_nodes),
                "pads": pads,
                "copper_objects": copper_objects,
                "copper_object_ids": [f"{c['kind']}:{c['id']}" for c in copper_objects],
                "copper_object_count": len(copper_objects),
                "has_pad": bool(pad_nodes),
            }
        )
    return components


def _unmodeled_copper_by_key(pcb: dict[str, Any]) -> dict[tuple[tuple[str, str], str], list[dict[str, Any]]]:
    result: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
    records: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for doc in pcb.get("documents", []) or []:
        if not isinstance(doc, dict):
            continue
        for rec in doc.get("unmodeled_copper", []) or []:
            if isinstance(rec, dict):
                records.append((rec, doc))
    for rec in pcb.get("unmodeled_copper", []) or []:
        if isinstance(rec, dict):
            records.append((rec, {}))
    for rec, doc in records:
        net_name = _net(rec.get("net_name", rec.get("netName")))
        if not net_name:
            continue
        effective = dict(rec)
        if not effective.get("pcb_uuid"):
            effective["pcb_uuid"] = doc.get("uuid")
        if not effective.get("board_uuid"):
            effective["board_uuid"] = doc.get("board_uuid", doc.get("raw_board_uuid"))
        if not effective.get("file"):
            effective["file"] = doc.get("file")
        result[(_scope_key_of(effective), net_name)].append(effective)
    return result


def evaluate_physical_connectivity(
    ir: dict[str, Any], tolerance_mm: float = CONTACT_TOLERANCE_MM
) -> dict[str, Any]:
    """Evaluate E008 over the IR; returns evaluated nets, raw findings and indeterminate objects."""
    tol = _num(tolerance_mm)
    if tol is None or tol < 0:
        tol = CONTACT_TOLERANCE_MM
    pcb = ir.get("pcb", {}) if isinstance(ir, dict) else {}
    if not isinstance(pcb, dict):
        pcb = {}

    pads_by_key: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
    for pad in pcb.get("pads", []) or []:
        if not isinstance(pad, dict):
            continue
        if not pad.get("plated", True) or pad.get("pad_type") == "HOLE":
            continue
        net_name = _net(pad.get("net_name"))
        if net_name:
            pads_by_key[(_scope_key_of(pad), net_name)].append(pad)

    routed_keys: set[tuple[tuple[str, str], str]] = set()
    tracks_by_key: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
    for trk in pcb.get("tracks", []) or []:
        if not isinstance(trk, dict):
            continue
        if trk.get("type") not in ("LINE", "ARC", "VIA"):
            continue
        net_name = _net(trk.get("net_name"))
        if net_name:
            key = (_scope_key_of(trk), net_name)
            routed_keys.add(key)
            tracks_by_key[key].append(trk)

    unmodeled = _unmodeled_copper_by_key(pcb)
    comp_by_id = {
        str(comp.get("id")): comp
        for comp in (pcb.get("components", []) or [])
        if isinstance(comp, dict) and comp.get("id") is not None
    }

    evaluated: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    indeterminate: list[dict[str, Any]] = []
    skipped_unrouted = 0
    indeterminate_candidate_nets = 0

    for key, net_pads in sorted(pads_by_key.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        scope_key, net_name = key
        if len(net_pads) < 2:
            continue
        if key not in routed_keys:
            skipped_unrouted += 1  # E007's domain, never duplicated here
            continue

        nodes: list[dict[str, Any]] = []
        problems: list[dict[str, Any]] = []
        for pad in net_pads:
            node, reason, detail = _model_pad(pad, comp_by_id, tol)
            if node is None:
                problems.append(
                    _indeterminate("pad", pad, net_name, reason or "unsupported_pad", detail or "", scope_key)
                )
            else:
                nodes.append(node)
        for trk in tracks_by_key.get(key, []):
            node, reason, detail = _model_track(trk)
            if node is None:
                problems.append(
                    _indeterminate(
                        str(trk.get("type") or "track"),
                        trk,
                        net_name,
                        reason or "unsupported_copper",
                        detail or "",
                        scope_key,
                    )
                )
            else:
                nodes.append(node)
        for rec in unmodeled.get(key, []):
            problems.append(
                _indeterminate(
                    str(rec.get("type") or "unmodeled_copper"),
                    rec,
                    net_name,
                    "unmodeled_copper_object",
                    "同网络存在未建模铜对象（铜皮/POUR/POLY/FILL 等）；E008 不把外接框当作完整焊盘等价图。",
                    scope_key,
                )
            )
        if problems:
            indeterminate.extend(problems)
            indeterminate_candidate_nets += 1
            continue

        components = _connected_components(nodes, tol)
        evaluated.append(
            {
                "scope_key": scope_key,
                "net_name": net_name,
                "pad_count": len(net_pads),
                "components": components,
            }
        )
        if len(components) <= 1:
            continue

        first_pad = net_pads[0]
        line_count = sum(1 for n in nodes if n["kind"] == "line")
        via_count = sum(1 for n in nodes if n["kind"] == "via")
        findings.append(
            {
                "net_name": net_name,
                "first_pad": first_pad,
                "component_count": len(components),
                "components": components,
                "pad_count": len(net_pads),
                "line_count": line_count,
                "via_count": via_count,
                "routed_object_count": line_count + via_count,
                "tolerance_mm": tol,
                "extra": {
                    "issue": "open_circuit",
                    "coverage_subset": "same_net_routed_copper_contact_graph",
                    "net_name": net_name,
                    "connectivity_components": len(components),
                    "component_count": len(components),
                    "pad_count": len(net_pads),
                    "line_count": line_count,
                    "via_count": via_count,
                    "routed_object_count": line_count + via_count,
                    "components": components,
                    "tolerance_mm": tol,
                    "scope": "pcb",
                    "pcb_scope": first_pad.get("pcb_uuid"),
                    "pcb_uuid": first_pad.get("pcb_uuid"),
                    "board_uuid": first_pad.get("board_uuid"),
                    "board_scope": str(
                        first_pad.get("pcb_uuid")
                        or first_pad.get("board_uuid")
                        or "__unscoped__"
                    ),
                },
            }
        )

    return {
        "evaluated": evaluated,
        "findings": findings,
        "indeterminate": indeterminate,
        "skipped_unrouted_net_count": skipped_unrouted,
        "candidate_net_count": len(evaluated) + indeterminate_candidate_nets,
        "tolerance_mm": tol,
    }
