"""E008 physical copper connectivity for a conservative, fully modelled net subset.

The module is deliberately independent from the benchmark oracle.  It consumes
only Doctor's IR and builds a same-net contact graph in millimetres.

Supported copper geometry (the only objects admitted to the graph):
- copper pads: plated, normal RECT, ELLIPSE or OVAL pads at any finite rotation
  angle (CCW world convention matching project_parser) without holes on a known
  outer layer, closed native POLYGON pads (``geometry_type="polygon"`` with
  ``closed=True`` and finite vertices, or ``geometry_type="circle"`` with finite
  ``circle_mm``), plus plated ROUND or SLOT through-hole pads with a Multi(12)
  span whose outer copper is RECT, ELLIPSE, OVAL or closed POLYGON and fully
  contains the hole/slot geometry.  Plated holes spanning all layers are
  modelled as solid outer copper for same-net contact across Top/Bottom and
  Inner1..Inner32, like the existing through-via;
- pad copper must have no rounded RECT corner, material offset beyond the
  contact tolerance, or special-pad structure; unclosed/malformed POLYGON pads
  and unknown hole shapes remain indeterminate;
- LINE tracks on Top (1), Bottom (2), or Inner1..Inner32 (15..46) copper layers,
  positive finite width;
- circular-arc DOT tracks (``arc_type="DOT"``) on Top/Bottom/Inner1..Inner32
  copper layers, positive finite width and valid non-zero sweep
  (``0 < |angle| < 360``);
- SOLID copper pours (``POUR``) backed by explicit solid-fill poured geometry
  (``POURED`` with ``fill=True, strokeWidth=0``) on Top/Bottom/Inner1..Inner32,
  evaluated with the even-odd rule across outer boundary + inner holes and
  distinct ``pourFill`` islands;
- circular NORMAL through-vias with a known full Multi(12) span, positive
  finite outer diameter.  The via is modelled as a solid disk of its outer
  diameter for contact purposes across Top/Bottom and Inner1..Inner32 (the
  drill hole is not subtracted).

Everything else on a candidate net (CENT/unknown ARC, unpoured POUR without
POURED, non-SOLID or stroked/grid POUR, POLY/FILL, POLYGON or other unusual
pads, blind/buried/unknown-span vias, missing or non-copper layers,
unknown/non-finite numeric fields) makes the *whole net* indeterminate: no
open-circuit finding is emitted for that net and it is not counted as checked.
Unrouted multi-pad nets belong to E007 and are excluded here.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from .units import POURED_UNIT_TO_MM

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
    if kind in ("line", "arc"):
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
# Circular-arc (DOT) and poured-copper (POUR/POURED) exact planar geometry


def _boxes_disjoint(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> bool:
    return a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]


def _expand_bbox(
    bbox: tuple[float, float, float, float], margin: float
) -> tuple[float, float, float, float]:
    return bbox[0] - margin, bbox[1] - margin, bbox[2] + margin, bbox[3] + margin


def _angle_on_arc(phi: float, start_angle: float, sweep: float, eps: float = 1e-12) -> bool:
    two_pi = 2.0 * math.pi
    if sweep > 0.0:
        d = (phi - start_angle) % two_pi
        return d <= sweep + eps or d >= two_pi - eps
    d = (start_angle - phi) % two_pi
    return d <= -sweep + eps or d >= two_pi - eps


def _reconstruct_dot_arc(
    sx: float, sy: float, ex: float, ey: float, angle_deg: float
) -> dict[str, Any] | None:
    if not all(math.isfinite(v) for v in (sx, sy, ex, ey, angle_deg)):
        return None
    if abs(angle_deg) <= 1e-9 or abs(angle_deg) >= 360.0 - 1e-9:
        return None
    dx = ex - sx
    dy = ey - sy
    chord = math.hypot(dx, dy)
    if chord <= 1e-9:
        return None
    theta = math.radians(angle_deg)
    half = theta / 2.0
    sin_h = math.sin(half)
    if abs(sin_h) <= 1e-12:
        return None
    h = (chord / 2.0) * (math.cos(half) / sin_h)
    cx = (sx + ex) / 2.0 + h * (-dy / chord)
    cy = (sy + ey) / 2.0 + h * (dx / chord)
    r = chord / (2.0 * abs(sin_h))
    if not (math.isfinite(cx) and math.isfinite(cy) and math.isfinite(r) and r > 0.0):
        return None
    start_angle = math.atan2(sy - cy, sx - cx)
    xs = [sx, ex]
    ys = [sy, ey]
    for card in (0.0, math.pi / 2.0, math.pi, -math.pi / 2.0):
        if _angle_on_arc(card, start_angle, theta):
            xs.append(cx + r * math.cos(card))
            ys.append(cy + r * math.sin(card))
    return {
        "sx": sx,
        "sy": sy,
        "ex": ex,
        "ey": ey,
        "cx": cx,
        "cy": cy,
        "r": r,
        "start_angle": start_angle,
        "sweep": theta,
        "bbox": (min(xs), min(ys), max(xs), max(ys)),
    }


def _split_arc_y_monotone(arc: dict[str, Any]) -> list[dict[str, Any]]:
    cx, cy, r = arc["cx"], arc["cy"], arc["r"]
    start_angle, sweep = arc["start_angle"], arc["sweep"]
    abs_sweep = abs(sweep)
    two_pi = 2.0 * math.pi
    deltas: list[float] = [0.0, abs_sweep]
    for target in (math.pi / 2.0, -math.pi / 2.0):
        d = (target - start_angle) % two_pi if sweep > 0.0 else (start_angle - target) % two_pi
        if 1e-9 < d < abs_sweep - 1e-9:
            deltas.append(d)
    deltas.sort()
    sign = 1.0 if sweep > 0.0 else -1.0
    pieces: list[dict[str, Any]] = []
    for idx in range(len(deltas) - 1):
        d0, d1 = deltas[idx], deltas[idx + 1]
        if d1 - d0 <= 1e-12:
            continue
        a0 = start_angle + sign * d0
        a1 = start_angle + sign * d1
        amid = start_angle + sign * ((d0 + d1) / 2.0)
        pieces.append(
            {
                "sx": cx + r * math.cos(a0),
                "sy": cy + r * math.sin(a0),
                "ex": cx + r * math.cos(a1),
                "ey": cy + r * math.sin(a1),
                "cx": cx,
                "cy": cy,
                "r": r,
                "right_side": math.cos(amid) >= 0.0,
            }
        )
    return pieces


def _point_arc_distance(px: float, py: float, arc: dict[str, Any]) -> float:
    cx, cy, r = arc["cx"], arc["cy"], arc["r"]
    d = math.hypot(px - cx, py - cy)
    if d <= 1e-15:
        return r
    phi = math.atan2(py - cy, px - cx)
    if _angle_on_arc(phi, arc["start_angle"], arc["sweep"]):
        return abs(d - r)
    return min(math.hypot(px - arc["sx"], py - arc["sy"]), math.hypot(px - arc["ex"], py - arc["ey"]))


def _segment_arc_distance(
    ax: float, ay: float, bx: float, by: float, arc: dict[str, Any]
) -> float:
    cx, cy, r = arc["cx"], arc["cy"], arc["r"]
    dx, dy = bx - ax, by - ay
    fx, fy = ax - cx, ay - cy
    a_coef = dx * dx + dy * dy
    if a_coef <= 1e-18:
        return _point_arc_distance(ax, ay, arc)
    b_coef = 2.0 * (fx * dx + fy * dy)
    c_coef = fx * fx + fy * fy - r * r
    disc = b_coef * b_coef - 4.0 * a_coef * c_coef
    if disc >= -1e-12:
        sq = math.sqrt(max(0.0, disc))
        for t in ((-b_coef - sq) / (2.0 * a_coef), (-b_coef + sq) / (2.0 * a_coef)):
            if -1e-12 <= t <= 1.0 + 1e-12:
                tc = max(0.0, min(1.0, t))
                ix, iy = ax + tc * dx, ay + tc * dy
                if _angle_on_arc(math.atan2(iy - cy, ix - cx), arc["start_angle"], arc["sweep"]):
                    return 0.0
    t_foot = max(0.0, min(1.0, ((cx - ax) * dx + (cy - ay) * dy) / a_coef))
    pcx, pcy = ax + t_foot * dx, ay + t_foot * dy
    return min(
        _point_arc_distance(ax, ay, arc),
        _point_arc_distance(bx, by, arc),
        _point_arc_distance(pcx, pcy, arc),
        _point_segment_distance(arc["sx"], arc["sy"], ax, ay, bx, by),
        _point_segment_distance(arc["ex"], arc["ey"], ax, ay, bx, by),
    )


def _arc_arc_distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    c1x, c1y, r1 = a["cx"], a["cy"], a["r"]
    c2x, c2y, r2 = b["cx"], b["cy"], b["r"]
    dx, dy = c2x - c1x, c2y - c1y
    d = math.hypot(dx, dy)
    if d <= 1e-12:
        a_end = a["start_angle"] + a["sweep"]
        b_end = b["start_angle"] + b["sweep"]
        if (
            _angle_on_arc(a["start_angle"], b["start_angle"], b["sweep"])
            or _angle_on_arc(a_end, b["start_angle"], b["sweep"])
            or _angle_on_arc(b["start_angle"], a["start_angle"], a["sweep"])
            or _angle_on_arc(b_end, a["start_angle"], a["sweep"])
        ):
            return abs(r1 - r2)
    else:
        if abs(r1 - r2) - 1e-12 <= d <= r1 + r2 + 1e-12:
            a_len = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d)
            h_sq = r1 * r1 - a_len * a_len
            if h_sq >= -1e-12:
                h = math.sqrt(max(0.0, h_sq))
                ux, uy = dx / d, dy / d
                px, py = c1x + a_len * ux, c1y + a_len * uy
                for sign in (1.0, -1.0):
                    ix, iy = px + sign * h * (-uy), py + sign * h * ux
                    if (
                        _angle_on_arc(math.atan2(iy - c1y, ix - c1x), a["start_angle"], a["sweep"])
                        and _angle_on_arc(math.atan2(iy - c2y, ix - c2x), b["start_angle"], b["sweep"])
                    ):
                        return 0.0
    best = min(
        _point_arc_distance(a["sx"], a["sy"], b),
        _point_arc_distance(a["ex"], a["ey"], b),
        _point_arc_distance(b["sx"], b["sy"], a),
        _point_arc_distance(b["ex"], b["ey"], a),
    )
    if d > 1e-12:
        ux, uy = dx / d, dy / d
        for s1 in (1.0, -1.0):
            p1x, p1y = c1x + s1 * r1 * ux, c1y + s1 * r1 * uy
            if not _angle_on_arc(math.atan2(p1y - c1y, p1x - c1x), a["start_angle"], a["sweep"]):
                continue
            for s2 in (1.0, -1.0):
                p2x, p2y = c2x + s2 * r2 * ux, c2y + s2 * r2 * uy
                if _angle_on_arc(math.atan2(p2y - c2y, p2x - c2x), b["start_angle"], b["sweep"]):
                    best = min(best, math.hypot(p1x - p2x, p1y - p2y))
    return best


def _transform_point_to_local(
    px: float, py: float, node: dict[str, Any]
) -> tuple[float, float]:
    dx = px - node["cx"]
    dy = py - node["cy"]
    if not node.get("rotated"):
        return dx, dy
    cos_a = node["cos_rot"]
    sin_a = node["sin_rot"]
    return dx * cos_a + dy * sin_a, -dx * sin_a + dy * cos_a


def _transform_arc_to_local(arc: dict[str, Any], node: dict[str, Any]) -> dict[str, Any]:
    cx, cy = _transform_point_to_local(arc["cx"], arc["cy"], node)
    sx, sy = _transform_point_to_local(arc["sx"], arc["sy"], node)
    ex, ey = _transform_point_to_local(arc["ex"], arc["ey"], node)
    start_angle = arc["start_angle"] - (node["rot_rad"] if node.get("rotated") else 0.0)
    return {
        "sx": sx,
        "sy": sy,
        "ex": ex,
        "ey": ey,
        "cx": cx,
        "cy": cy,
        "r": arc["r"],
        "start_angle": start_angle,
        "sweep": arc["sweep"],
    }


def _point_ellipse_distance(px: float, py: float, rx: float, ry: float) -> float:
    ax, ay = abs(px), abs(py)
    if (ax / rx) ** 2 + (ay / ry) ** 2 <= 1.0 + 1e-12:
        return 0.0
    if abs(rx - ry) <= 1e-12:
        return max(0.0, math.hypot(ax, ay) - rx)
    if ax <= 1e-15:
        return max(0.0, ay - ry)
    if ay <= 1e-15:
        return max(0.0, ax - rx)
    rx2, ry2 = rx * rx, ry * ry
    t_lo = -min(rx2, ry2) + 1e-15
    t_hi = max(rx * ax, ry * ay)
    t = max(t_lo * 0.5, 0.0)
    for _ in range(40):
        f = (rx * ax / (t + rx2)) ** 2 + (ry * ay / (t + ry2)) ** 2 - 1.0
        if abs(f) <= 1e-13:
            break
        if f > 0.0:
            t_lo = t
        else:
            t_hi = t
        df = -2.0 * ((rx * ax) ** 2 / (t + rx2) ** 3 + (ry * ay) ** 2 / (t + ry2) ** 3)
        if abs(df) <= 1e-24:
            t = 0.5 * (t_lo + t_hi)
            continue
        t_next = t - f / df
        if t_next <= t_lo or t_next >= t_hi:
            t = 0.5 * (t_lo + t_hi)
        else:
            t = t_next
    ex = rx2 * ax / (t + rx2)
    ey = ry2 * ay / (t + ry2)
    return math.hypot(ax - ex, ay - ey)


def _arc_rect_distance(arc: dict[str, Any], pad: dict[str, Any]) -> float:
    local = _transform_arc_to_local(arc, pad)
    hw, hh = pad["hw"], pad["hh"]
    if (abs(local["sx"]) <= hw + 1e-12 and abs(local["sy"]) <= hh + 1e-12) or (
        abs(local["ex"]) <= hw + 1e-12 and abs(local["ey"]) <= hh + 1e-12
    ):
        return 0.0
    corners = ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))
    return min(
        _segment_arc_distance(
            corners[i][0], corners[i][1], corners[(i + 1) % 4][0], corners[(i + 1) % 4][1], local
        )
        for i in range(4)
    )


def _arc_ellipse_distance(arc: dict[str, Any], pad: dict[str, Any]) -> float:
    local = _transform_arc_to_local(arc, pad)
    rx, ry = pad["rx"], pad["ry"]
    if abs(rx - ry) <= 1e-12:
        return max(0.0, _point_arc_distance(0.0, 0.0, local) - rx)
    if (local["sx"] / rx) ** 2 + (local["sy"] / ry) ** 2 <= 1.0 + 1e-12 or (
        local["ex"] / rx
    ) ** 2 + (local["ey"] / ry) ** 2 <= 1.0 + 1e-12:
        return 0.0
    cx, cy, r = local["cx"], local["cy"], local["r"]
    a0, sweep = local["start_angle"], local["sweep"]

    def pt(u: float) -> tuple[float, float]:
        ang = a0 + u * sweep
        return cx + r * math.cos(ang), cy + r * math.sin(ang)

    def g_val(u: float) -> float:
        x, y = pt(u)
        return (x / rx) ** 2 + (y / ry) ** 2 - 1.0

    def d_val(u: float) -> float:
        x, y = pt(u)
        return _point_ellipse_distance(x, y, rx, ry)

    n_samples = max(36, int(math.ceil(abs(sweep) / math.radians(3.0))))
    us = [k / n_samples for k in range(n_samples + 1)]
    gs = [g_val(u) for u in us]
    if min(gs) <= 1e-12:
        return 0.0
    ds = [d_val(u) for u in us]
    best = min(ds)

    brackets: set[tuple[float, float]] = set()
    for k in range(1, n_samples):
        if gs[k] <= gs[k - 1] and gs[k] <= gs[k + 1]:
            brackets.add((us[k - 1], us[k + 1]))
        if ds[k] <= ds[k - 1] and ds[k] <= ds[k + 1]:
            brackets.add((us[k - 1], us[k + 1]))
    top_g = sorted(range(1, n_samples), key=lambda k: gs[k])[:4]
    for k in top_g:
        brackets.add((us[k - 1], us[k + 1]))

    inv_phi = (math.sqrt(5.0) - 1.0) / 2.0
    for lo0, hi0 in brackets:
        lo, hi = lo0, hi0
        c_u = hi - inv_phi * (hi - lo)
        d_u = lo + inv_phi * (hi - lo)
        fc, fd = g_val(c_u), g_val(d_u)
        for _ in range(42):
            if fc < fd:
                hi, d_u, fd = d_u, c_u, fc
                c_u = hi - inv_phi * (hi - lo)
                fc = g_val(c_u)
            else:
                lo, c_u, fc = c_u, d_u, fd
                d_u = lo + inv_phi * (hi - lo)
                fd = g_val(d_u)
        if min(fc, fd, g_val(0.5 * (lo + hi))) <= 1e-12:
            return 0.0

        lo, hi = lo0, hi0
        c_u = hi - inv_phi * (hi - lo)
        d_u = lo + inv_phi * (hi - lo)
        fc, fd = d_val(c_u), d_val(d_u)
        for _ in range(42):
            if fc < fd:
                hi, d_u, fd = d_u, c_u, fc
                c_u = hi - inv_phi * (hi - lo)
                fc = d_val(c_u)
            else:
                lo, c_u, fc = c_u, d_u, fd
                d_u = lo + inv_phi * (hi - lo)
                fd = d_val(d_u)
        best = min(best, fc, fd, d_val(0.5 * (lo + hi)))
    return best


def _arc_pad_distance(arc: dict[str, Any], pad: dict[str, Any]) -> float:
    if pad.get("shape_kind") == "ellipse":
        return _arc_ellipse_distance(arc, pad)
    return _arc_rect_distance(arc, pad)


def _parse_poured_subpath_to_ring(subpath_mm: Any) -> dict[str, Any] | None:
    if not isinstance(subpath_mm, list) or not subpath_mm:
        return None
    segments: list[tuple[float, float, float, float, tuple[float, float, float, float]]] = []
    arcs: list[dict[str, Any]] = []
    if subpath_mm[0] == "CIRCLE":
        if len(subpath_mm) != 4:
            return None
        cx = _num(subpath_mm[1])
        cy = _num(subpath_mm[2])
        r = _num(subpath_mm[3])
        if cx is None or cy is None or r is None or r <= 0.0:
            return None
        a1 = _reconstruct_dot_arc(cx + r, cy, cx - r, cy, 180.0)
        a2 = _reconstruct_dot_arc(cx - r, cy, cx + r, cy, 180.0)
        if a1 is None or a2 is None:
            return None
        arcs.extend((a1, a2))
        first_point = (cx + r, cy)
        ring_bbox = (cx - r, cy - r, cx + r, cy + r)
    else:
        if len(subpath_mm) < 2:
            return None
        x0 = _num(subpath_mm[0])
        y0 = _num(subpath_mm[1])
        if x0 is None or y0 is None:
            return None
        first_point = (x0, y0)
        cur_x, cur_y = x0, y0
        i = 2
        while i < len(subpath_mm):
            tok = subpath_mm[i]
            if tok == "L":
                i += 1
                count = 0
                while i < len(subpath_mm) and not isinstance(subpath_mm[i], str):
                    if i + 1 >= len(subpath_mm):
                        return None
                    nx = _num(subpath_mm[i])
                    ny = _num(subpath_mm[i + 1])
                    if nx is None or ny is None:
                        return None
                    if math.hypot(nx - cur_x, ny - cur_y) > 1e-12:
                        segments.append(
                            (cur_x, cur_y, nx, ny, (min(cur_x, nx), min(cur_y, ny), max(cur_x, nx), max(cur_y, ny)))
                        )
                    cur_x, cur_y = nx, ny
                    i += 2
                    count += 1
                if count == 0:
                    return None
            elif tok == "ARC":
                if i + 3 >= len(subpath_mm):
                    return None
                ang = _num(subpath_mm[i + 1])
                ex = _num(subpath_mm[i + 2])
                ey = _num(subpath_mm[i + 3])
                if ang is None or ex is None or ey is None:
                    return None
                arc = _reconstruct_dot_arc(cur_x, cur_y, ex, ey, ang)
                if arc is None:
                    return None
                arcs.append(arc)
                cur_x, cur_y = ex, ey
                i += 4
            else:
                return None
        if math.hypot(cur_x - x0, cur_y - y0) > 1e-9:
            segments.append(
                (cur_x, cur_y, x0, y0, (min(cur_x, x0), min(cur_y, y0), max(cur_x, x0), max(cur_y, y0)))
            )
        if not arcs and len(segments) < 3:
            return None
        xs = [s[0] for s in segments] + [s[2] for s in segments]
        ys = [s[1] for s in segments] + [s[3] for s in segments]
        for a in arcs:
            ab = a["bbox"]
            xs.extend((ab[0], ab[2]))
            ys.extend((ab[1], ab[3]))
        if not xs or not ys:
            return None
        ring_bbox = (min(xs), min(ys), max(xs), max(ys))
        if ring_bbox[2] - ring_bbox[0] <= 1e-12 or ring_bbox[3] - ring_bbox[1] <= 1e-12:
            return None

    y_monotone_arcs: list[dict[str, Any]] = []
    for a in arcs:
        y_monotone_arcs.extend(_split_arc_y_monotone(a))
    return {
        "bbox": ring_bbox,
        "first_point": first_point,
        "segments": segments,
        "arcs": arcs,
        "y_monotone_arcs": y_monotone_arcs,
    }


def _point_in_ring(px: float, py: float, ring: dict[str, Any]) -> bool:
    rxmin, rymin, rxmax, rymax = ring["bbox"]
    if py < rymin - 1e-12 or py > rymax + 1e-12 or px > rxmax + 1e-12:
        return False
    crossings = 0
    for ax, ay, bx, by, _ in ring["segments"]:
        if (ay > py) != (by > py):
            x_int = ax + (py - ay) * (bx - ax) / (by - ay)
            if x_int > px:
                crossings += 1
    for ma in ring["y_monotone_arcs"]:
        sy, ey = ma["sy"], ma["ey"]
        if (sy > py) != (ey > py):
            dy = py - ma["cy"]
            dx = math.sqrt(max(0.0, ma["r"] * ma["r"] - dy * dy))
            x_int = ma["cx"] + dx if ma["right_side"] else ma["cx"] - dx
            if x_int > px:
                crossings += 1
    return (crossings % 2) == 1


def _point_in_pour(px: float, py: float, pour: dict[str, Any]) -> bool:
    pxmin, pymin, pxmax, pymax = pour["bbox"]
    if px < pxmin - 1e-12 or px > pxmax + 1e-12 or py < pymin - 1e-12 or py > pymax + 1e-12:
        return False
    inside = False
    for ring in pour["rings"]:
        if _point_in_ring(px, py, ring):
            inside = not inside
    return inside


def _node_bbox(node: dict[str, Any]) -> tuple[float, float, float, float]:
    cached = node.get("_bbox")
    if cached is not None:
        return cached
    kind = node["kind"]
    if kind == "pour":
        bb = node["bbox"]
    elif kind == "arc":
        bb = node["bbox"]
    elif kind == "via":
        cx, cy, r = node["cx"], node["cy"], node["r"]
        bb = (cx - r, cy - r, cx + r, cy + r)
    elif kind == "line":
        hw = node["half_width"]
        bb = (
            min(node["ax"], node["bx"]) - hw,
            min(node["ay"], node["by"]) - hw,
            max(node["ax"], node["bx"]) + hw,
            max(node["ay"], node["by"]) + hw,
        )
    elif node.get("shape_kind") == "polygon":
        bb = node["bbox"]
    else:  # pad
        cx, cy = node["cx"], node["cy"]
        if node.get("shape_kind") == "ellipse":
            ext = max(node["rx"], node["ry"]) if node.get("rotated") else None
            hx = ext if ext is not None else node["rx"]
            hy = ext if ext is not None else node["ry"]
        else:
            if node.get("rotated"):
                ext = math.hypot(node["hw"], node["hh"])
                hx, hy = ext, ext
            else:
                hx, hy = node["hw"], node["hh"]
        bb = (cx - hx, cy - hy, cx + hx, cy + hy)
    node["_bbox"] = bb
    return bb


def _point_touches_pad(px: float, py: float, pad: dict[str, Any], tol: float) -> bool:
    lx, ly = _transform_point_to_local(px, py, pad)
    if pad.get("shape_kind") == "ellipse":
        return _point_ellipse_distance(lx, ly, pad["rx"], pad["ry"]) <= tol + _FLOAT_EPS
    dx = max(abs(lx) - pad["hw"], 0.0)
    dy = max(abs(ly) - pad["hh"], 0.0)
    return math.hypot(dx, dy) <= tol + _FLOAT_EPS


def _segment_touches_pad(
    ax: float, ay: float, bx: float, by: float, pad: dict[str, Any], tol: float
) -> bool:
    if not pad.get("rotated") and pad.get("shape_kind") != "ellipse":
        return _segment_rect_distance(ax, ay, bx, by, pad) <= tol + _FLOAT_EPS
    return _convex_contact(
        {"kind": "line", "ax": ax, "ay": ay, "bx": bx, "by": by, "half_width": 0.0},
        pad,
        tol,
    )


def _pour_touches_node(pour: dict[str, Any], other: dict[str, Any], tol: float) -> bool:
    ob = _expand_bbox(_node_bbox(other), tol + _FLOAT_EPS)
    if _boxes_disjoint(pour["bbox"], ob):
        return False
    okind = other["kind"]
    other_is_region = okind == "pour" or other.get("shape_kind") == "polygon"
    other_r = _core_radius(other)
    margin = other_r + tol + _FLOAT_EPS

    # 1. Witness point of `other` inside `pour`
    if other_is_region:
        for r in other["rings"]:
            if _point_in_pour(r["first_point"][0], r["first_point"][1], pour):
                return True
        for r in pour["rings"]:
            if _point_in_pour(r["first_point"][0], r["first_point"][1], other):
                return True
    elif okind in ("pad", "via"):
        if _point_in_pour(other["cx"], other["cy"], pour):
            return True
    elif okind == "line":
        if _point_in_pour(other["ax"], other["ay"], pour) or _point_in_pour(other["bx"], other["by"], pour):
            return True
    elif okind == "arc":
        if _point_in_pour(other["sx"], other["sy"], pour) or _point_in_pour(other["ex"], other["ey"], pour):
            return True

    # 2. Boundary of `pour` vs `other`
    for ring in pour["rings"]:
        if _boxes_disjoint(ring["bbox"], ob):
            continue
        for ax, ay, bx, by, sbbox in ring["segments"]:
            if _boxes_disjoint(sbbox, ob):
                continue
            if other_is_region:
                sb_exp = _expand_bbox(sbbox, tol + _FLOAT_EPS)
                for oring in other["rings"]:
                    if _boxes_disjoint(oring["bbox"], sb_exp):
                        continue
                    for oax, oay, obx, oby, osb in oring["segments"]:
                        if not _boxes_disjoint(osb, sb_exp):
                            if _segment_segment_distance(ax, ay, bx, by, oax, oay, obx, oby) <= margin:
                                return True
                    for oarc in oring["arcs"]:
                        if not _boxes_disjoint(oarc["bbox"], sb_exp):
                            if _segment_arc_distance(ax, ay, bx, by, oarc) <= margin:
                                return True
            elif okind == "via":
                if _point_segment_distance(other["cx"], other["cy"], ax, ay, bx, by) <= margin:
                    return True
            elif okind == "line":
                if _segment_segment_distance(ax, ay, bx, by, other["ax"], other["ay"], other["bx"], other["by"]) <= margin:
                    return True
            elif okind == "arc":
                if _segment_arc_distance(ax, ay, bx, by, other) <= margin:
                    return True
            elif okind == "pad":
                if _segment_touches_pad(ax, ay, bx, by, other, tol):
                    return True

        for r_arc in ring["arcs"]:
            if _boxes_disjoint(r_arc["bbox"], ob):
                continue
            if other_is_region:
                ab_exp = _expand_bbox(r_arc["bbox"], tol + _FLOAT_EPS)
                for oring in other["rings"]:
                    if _boxes_disjoint(oring["bbox"], ab_exp):
                        continue
                    for oax, oay, obx, oby, osb in oring["segments"]:
                        if not _boxes_disjoint(osb, ab_exp):
                            if _segment_arc_distance(oax, oay, obx, oby, r_arc) <= margin:
                                return True
                    for oarc in oring["arcs"]:
                        if not _boxes_disjoint(oarc["bbox"], ab_exp):
                            if _arc_arc_distance(r_arc, oarc) <= margin:
                                return True
            elif okind == "via":
                if _point_arc_distance(other["cx"], other["cy"], r_arc) <= margin:
                    return True
            elif okind == "line":
                if _segment_arc_distance(other["ax"], other["ay"], other["bx"], other["by"], r_arc) <= margin:
                    return True
            elif okind == "arc":
                if _arc_arc_distance(r_arc, other) <= margin:
                    return True
            elif okind == "pad":
                if _arc_pad_distance(r_arc, other) <= margin:
                    return True

    # 3. Tiny pour island completely inside a pad or via
    if okind == "via":
        for ring in pour["rings"]:
            fx, fy = ring["first_point"]
            if math.hypot(fx - other["cx"], fy - other["cy"]) <= other["r"] + tol + _FLOAT_EPS:
                return True
    elif okind == "pad" and not other_is_region:
        for ring in pour["rings"]:
            fx, fy = ring["first_point"]
            if _point_touches_pad(fx, fy, other, tol):
                return True
    return False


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


def _build_polygon_pad_ring(raw_points: Any) -> dict[str, Any] | None:
    """Build a closed straight-segment ring from IR polygon_points_mm."""
    if not isinstance(raw_points, list) or len(raw_points) < 3:
        return None
    pts: list[tuple[float, float]] = []
    for pt in raw_points:
        if not isinstance(pt, (list, tuple)) or len(pt) != 2:
            return None
        px, py = _num(pt[0]), _num(pt[1])
        if px is None or py is None:
            return None
        if not pts or math.hypot(px - pts[-1][0], py - pts[-1][1]) > 1e-12:
            pts.append((px, py))
    if len(pts) >= 2 and math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]) <= 1e-9:
        pts.pop()
    if len(pts) < 3:
        return None
    segments: list[tuple[float, float, float, float, tuple[float, float, float, float]]] = []
    n = len(pts)
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        if math.hypot(bx - ax, by - ay) > 1e-12:
            segments.append((ax, ay, bx, by, (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))))
    if len(segments) < 3:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    bbox = (min(xs), min(ys), max(xs), max(ys))
    if bbox[2] - bbox[0] <= 1e-12 or bbox[3] - bbox[1] <= 1e-12:
        return None
    return {
        "bbox": bbox,
        "first_point": pts[0],
        "segments": segments,
        "arcs": [],
        "y_monotone_arcs": [],
    }


def _slot_capsule_fits_outer(
    hole_w: float,
    hole_h: float,
    rel_angle_deg: float,
    outer_shape: str,
    width: float | None,
    height: float | None,
    poly_ring: dict[str, Any] | None,
    circle_mm: tuple[float, float, float] | None,
    pad_cx: float,
    pad_cy: float,
    rot_rad: float,
) -> bool:
    """Verify a SLOT capsule lies strictly inside the pad outer copper."""
    sr = min(hole_w, hole_h) / 2.0
    sl = abs(hole_w - hole_h) / 2.0
    if hole_w >= hole_h:
        ux, uy = sl, 0.0
    else:
        ux, uy = 0.0, sl
    rad = math.radians(rel_angle_deg)
    cr, sn = math.cos(rad), math.sin(rad)
    rx, ry = ux * cr - uy * sn, ux * sn + uy * cr
    p1 = (rx, ry)
    p2 = (-rx, -ry)

    if outer_shape == "RECT":
        assert width is not None and height is not None
        hw, hh = width / 2.0, height / 2.0
        return all(abs(px) + sr < hw - _FLOAT_EPS and abs(py) + sr < hh - _FLOAT_EPS for px, py in (p1, p2))
    if outer_shape == "OVAL":
        assert width is not None and height is not None
        r_out = min(width, height) / 2.0
        l_out = abs(width - height) / 2.0
        if width >= height:
            ax, ay, bx, by = -l_out, 0.0, l_out, 0.0
        else:
            ax, ay, bx, by = 0.0, -l_out, 0.0, l_out
        return all(_point_segment_distance(px, py, ax, ay, bx, by) + sr < r_out - _FLOAT_EPS for px, py in (p1, p2))
    if outer_shape == "ELLIPSE":
        assert width is not None and height is not None
        erx, ery = width / 2.0, height / 2.0
        for px, py in (p1, p2):
            for k in range(64):
                theta = (2.0 * math.pi * k) / 64.0
                sx = px + sr * math.cos(theta)
                sy = py + sr * math.sin(theta)
                if (sx / erx) ** 2 + (sy / ery) ** 2 >= 1.0 - _FLOAT_EPS:
                    return False
        return True
    if outer_shape == "POLYGON":
        cw, sw = math.cos(rot_rad), math.sin(rot_rad)
        wp1 = (pad_cx + p1[0] * cw - p1[1] * sw, pad_cy + p1[0] * sw + p1[1] * cw)
        wp2 = (pad_cx + p2[0] * cw - p2[1] * sw, pad_cy + p2[0] * sw + p2[1] * cw)
        if circle_mm is not None:
            ccx, ccy, cr_out = circle_mm
            return all(math.hypot(wx - ccx, wy - ccy) + sr < cr_out - _FLOAT_EPS for wx, wy in (wp1, wp2))
        if poly_ring is not None:
            if not (_point_in_ring(wp1[0], wp1[1], poly_ring) and _point_in_ring(wp2[0], wp2[1], poly_ring)):
                return False
            for ax, ay, bx, by, _ in poly_ring["segments"]:
                if _segment_segment_distance(wp1[0], wp1[1], wp2[0], wp2[1], ax, ay, bx, by) <= sr + _FLOAT_EPS:
                    return False
            return True
    return False


def _lookup_component(
    pad: dict[str, Any], comp_by_id: dict[Any, dict[str, Any]]
) -> dict[str, Any] | None:
    cid = str(pad.get("component_id"))
    scope_key = _scope_key_of(pad)
    comp = comp_by_id.get((scope_key, cid))
    if comp is not None:
        return comp
    if scope_key == ("__unscoped__", ""):
        return comp_by_id.get(cid)
    return None


def _model_pad(
    pad: dict[str, Any],
    comp_by_id: dict[Any, dict[str, Any]],
    tol: float,
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """Return (node, reason, detail); node is None when unsupported/ambiguous."""
    if not isinstance(pad, dict):
        return None, "invalid_pad_record", "焊盘记录不是对象，无法建模。"
    shape = pad.get("shape")
    if shape not in ("RECT", "ELLIPSE", "OVAL", "POLYGON"):
        return (
            None,
            "unsupported_pad_shape",
            f"焊盘形状 {shape!r} 不在支持的 RECT/ELLIPSE/OVAL/POLYGON 子集内（未知异形记为不可判定）。",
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

    poly_ring: dict[str, Any] | None = None
    poly_circle: tuple[float, float, float] | None = None
    if shape == "POLYGON":
        gtype = pad.get("geometry_type")
        if gtype == "circle":
            cm = pad.get("circle_mm")
            if not isinstance(cm, (list, tuple)) or len(cm) != 3:
                return None, "unsupported_pad_shape", "POLYGON circle 焊盘缺少有效 circle_mm 几何。"
            ccx, ccy, cr = _num(cm[0]), _num(cm[1]), _num(cm[2])
            if ccx is None or ccy is None or cr is None or cr <= 0:
                return None, "unsupported_pad_shape", "POLYGON circle 焊盘圆心或半径非法。"
            poly_circle = (ccx, ccy, cr)
        elif gtype == "polygon":
            if pad.get("closed") is not True:
                return None, "unsupported_pad_shape", "POLYGON 焊盘未闭合或缺少 closed=True 标记，保守不判定。"
            poly_ring = _build_polygon_pad_ring(pad.get("polygon_points_mm"))
            if poly_ring is None:
                return None, "unsupported_pad_shape", "POLYGON 焊盘缺少有效 polygon_points_mm 闭合顶点序列。"
        else:
            return None, "unsupported_pad_shape", f"POLYGON 焊盘 geometry_type={gtype!r} 未支持，保守不判定。"

    hole_w = _num(pad.get("hole_width_mm", 0.0))
    hole_h = _num(pad.get("hole_height_mm", 0.0))
    if hole_w is None or hole_h is None or hole_w < 0 or hole_h < 0:
        return None, "unsupported_pad_hole", "焊盘孔尺寸缺失或非法，无法确认无孔或通孔几何。"
    through_hole = hole_w > 0 or hole_h > 0
    hole_type_upper = ""
    hole_rel_angle = 0.0
    if through_hole:
        hole_type = pad.get("hole_type")
        if not isinstance(hole_type, str) or hole_type.strip().upper() not in ("ROUND", "SLOT"):
            return (
                None,
                "unsupported_pad_hole_or_slot",
                f"焊盘 hole_type={hole_type!r} 不是支持的 ROUND/SLOT 通孔；未知孔形不在 E008 子集内。",
            )
        hole_type_upper = hole_type.strip().upper()
        if hole_type_upper == "ROUND":
            if hole_w <= 0 or hole_h <= 0 or abs(hole_w - hole_h) > tol + _FLOAT_EPS:
                return (
                    None,
                    "unsupported_pad_hole_or_slot",
                    "通孔宽高不是正有限且相等的圆孔，无法按圆形贯通孔建模。",
                )
        else:
            if hole_w <= 0 or hole_h <= 0:
                return (
                    None,
                    "unsupported_pad_hole_or_slot",
                    "槽孔宽高不是正有限数值，无法按 SLOT 贯通槽孔建模。",
                )
            rel_raw = pad.get("hole_relative_angle_deg", 0.0)
            if rel_raw is None:
                return None, "unsupported_pad_hole_or_slot", "槽孔 relativeAngle 缺失或未知。"
            rel_parsed = _num(rel_raw)
            if rel_parsed is None:
                return None, "unsupported_pad_hole_or_slot", "槽孔 relativeAngle 非有限数值。"
            hole_rel_angle = rel_parsed % 360.0
        if hole_type_upper == "SLOT":
            hole_corner = _optional_zero("hole_corner_radius_mm")
            if hole_corner is None or abs(hole_corner) > tol + _FLOAT_EPS:
                return (
                    None,
                    "unsupported_pad_hole_or_slot",
                    "通孔带非法或非零的孔角结构，贯通孔模型未覆盖。",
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
        return None, "unsupported_pad_variant", "带非零圆角的焊盘不在支持的铜形子集内。"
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
                f"通孔焊盘 layer_id={layer_id!r} 不是 Multi(12)，贯通范围不明确。",
            )
        if source == "footprint_instance":
            comp = _lookup_component(pad, comp_by_id)
            comp_layer = _layer((comp or {}).get("layer_id"))
            if comp is None or comp_layer not in (1, 2):
                return None, "unsupported_pad_layer", "封装实例的父器件缺失或层未知，无法确认通孔所在外层。"
        elif source not in (None, "standalone"):
            return None, "unsupported_pad_layer", f"焊盘来源 {source!r} 的通孔层映射未建模。"
        layers = ALL_COPPER_LAYER_IDS
    elif source == "footprint_instance":
        comp = _lookup_component(pad, comp_by_id)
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

    width: float | None = None
    height: float | None = None
    if shape == "POLYGON":
        if poly_circle is not None:
            cx, cy = poly_circle[0], poly_circle[1]
        else:
            assert poly_ring is not None
            raw_cx = _num(pad.get("center_x_mm"))
            raw_cy = _num(pad.get("center_y_mm"))
            if raw_cx is not None and raw_cy is not None:
                cx, cy = raw_cx, raw_cy
            else:
                bb = poly_ring["bbox"]
                cx, cy = (bb[0] + bb[2]) / 2.0, (bb[1] + bb[3]) / 2.0
    else:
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
        # Plated holes inside the outer copper are omitted from same-net contact,
        # matching the solid-disk through-via convention.  Outer geometry must
        # nevertheless strictly contain the complete drill/slot shape.
        if hole_type_upper == "ROUND":
            radius = hole_w / 2.0
            if shape == "RECT":
                assert width is not None and height is not None
                fits = radius < width / 2.0 - _FLOAT_EPS and radius < height / 2.0 - _FLOAT_EPS
            elif shape == "POLYGON":
                if poly_circle is not None:
                    fits = radius < poly_circle[2] - _FLOAT_EPS
                else:
                    assert poly_ring is not None
                    fits = _point_in_ring(cx, cy, poly_ring) and all(
                        _point_segment_distance(cx, cy, ax, ay, bx, by) > radius + _FLOAT_EPS
                        for ax, ay, bx, by, _ in poly_ring["segments"]
                    )
            else:
                assert width is not None and height is not None
                fits = radius < min(width, height) / 2.0 - _FLOAT_EPS
            if not fits:
                return None, "invalid_pad_hole_geometry", "圆形钻孔未完整落在焊盘外铜形内部。"
        else:
            if not _slot_capsule_fits_outer(
                hole_w,
                hole_h,
                hole_rel_angle,
                shape,
                width,
                height,
                poly_ring,
                poly_circle,
                cx,
                cy,
                math.radians(rem),
            ):
                return None, "invalid_pad_hole_geometry", "槽孔未完整落在焊盘外铜形内部。"

    if shape == "POLYGON":
        if poly_circle is not None:
            return (
                {
                    "kind": "pad",
                    "id": str(pad.get("id")),
                    "layers": layers,
                    "cx": cx,
                    "cy": cy,
                    "rotated": False,
                    "shape_kind": "ellipse",
                    "rx": poly_circle[2],
                    "ry": poly_circle[2],
                    "obj": pad,
                },
                None,
                None,
            )
        assert poly_ring is not None
        return (
            {
                "kind": "pad",
                "id": str(pad.get("id")),
                "layers": layers,
                "cx": cx,
                "cy": cy,
                "rotated": False,
                "shape_kind": "polygon",
                "rings": [poly_ring],
                "bbox": poly_ring["bbox"],
                "obj": pad,
            },
            None,
            None,
        )

    assert width is not None and height is not None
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
        layer_id = _layer(trk.get("layer_id"))
        if layer_id not in ALL_COPPER_LAYER_IDS:
            return (
                None,
                "unsupported_arc_layer",
                f"ARC layer_id={layer_id!r} 不是已建模的铜层 Top(1)/Bottom(2)/Inner1-32(15-46)。",
            )
        arc_type = trk.get("arc_type")
        if not isinstance(arc_type, str) or arc_type.strip().upper() != "DOT":
            return (
                None,
                "unsupported_arc_type",
                f"ARC arc_type={arc_type!r} 不是已建模的两点圆弧 DOT（CENT 或未知类型保守不判定）。",
            )
        width = _num(trk.get("width_mm"))
        sx = _num(trk.get("start_x_mm"))
        sy = _num(trk.get("start_y_mm"))
        ex = _num(trk.get("end_x_mm"))
        ey = _num(trk.get("end_y_mm"))
        angle = _num(trk.get("angle"))
        if (
            width is None
            or width <= 0
            or sx is None
            or sy is None
            or ex is None
            or ey is None
            or angle is None
        ):
            return None, "invalid_arc_geometry", "ARC 线宽、端点坐标或圆弧角缺失、非有限或线宽不大于零。"
        arc_geom = _reconstruct_dot_arc(sx, sy, ex, ey, angle)
        if arc_geom is None:
            return None, "invalid_arc_geometry", "ARC 几何退化（angle 为 0/±360 或起终点重合），无法重建圆弧。"
        half_w = width / 2.0
        return (
            {
                "kind": "arc",
                "id": str(trk.get("id")),
                "layers": frozenset((layer_id,)),
                "layer": layer_id,
                "half_width": half_w,
                "obj": trk,
                "sx": arc_geom["sx"],
                "sy": arc_geom["sy"],
                "ex": arc_geom["ex"],
                "ey": arc_geom["ey"],
                "cx": arc_geom["cx"],
                "cy": arc_geom["cy"],
                "r": arc_geom["r"],
                "start_angle": arc_geom["start_angle"],
                "sweep": arc_geom["sweep"],
                "bbox": _expand_bbox(arc_geom["bbox"], half_w),
            },
            None,
            None,
        )
    if kind == "VIA":
        via_type = trk.get("via_type")
        if not isinstance(via_type, str) or via_type.strip().upper() not in ("NORMAL", "SUTURE"):
            return (
                None,
                "unsupported_via_type",
                f"过孔 via_type={via_type!r} 不是可确认贯通范围的 NORMAL/SUTURE 通孔（盲/埋/未知范围均不判定）。",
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


def _model_pour(
    pour: dict[str, Any],
) -> tuple[list[dict[str, Any]] | None, str | None, str | None]:
    if not isinstance(pour, dict):
        return None, "invalid_pour_record", "POUR 记录不是对象，无法建模。"
    layer_id = _layer(pour.get("layer_id"))
    if layer_id not in ALL_COPPER_LAYER_IDS:
        return (
            None,
            "unsupported_pour_layer",
            f"POUR layer_id={layer_id!r} 不是已建模的铜层 Top(1)/Bottom(2)/Inner1-32(15-46)。",
        )
    pour_type = pour.get("pour_type")
    if not isinstance(pour_type, str) or pour_type.strip().upper() != "SOLID":
        return (
            None,
            "unsupported_pour_type",
            f"POUR pour_type={pour_type!r} 不是实心覆铜 SOLID（网格/线填充保守不判定）。",
        )
    if pour.get("has_poured") is not True:
        return None, "unpoured_copper_pour", "POUR 缺少已计算的 POURED 铜皮结果，无法确认实际避让与挖空。"
    fills = pour.get("fills")
    if not isinstance(fills, list) or not fills:
        return None, "empty_poured_fill", "POURED 不含任何有效 pourFill 铜区。"

    pour_id = str(pour.get("id"))
    nodes: list[dict[str, Any]] = []
    solid_nodes: list[dict[str, Any]] = []
    spoke_nodes: list[dict[str, Any]] = []
    has_solid_fill = any(
        isinstance(x, dict) and x.get("valid") is not False and x.get("fill") is True
        for x in fills
    )
    for idx, f_item in enumerate(fills):
        if not isinstance(f_item, dict) or f_item.get("valid") is False:
            return None, "invalid_poured_geometry", "POURED 包含畸形或含未支持指令的 pourFill 路径。"
        sw = _num(f_item.get("stroke_width_raw", f_item.get("stroke_width_mm", 0.0)))
        if sw is None or sw < 0:
            return None, "unsupported_poured_fill_variant", "POURED 包含非法 strokeWidth，保守不判定。"
        paths_mm = f_item.get("paths_mm")
        if not isinstance(paths_mm, list) or not paths_mm:
            return None, "invalid_poured_geometry", "POURED pourFill 缺少 paths_mm 子路径。"
        if f_item.get("fill") is not True:
            # 花焊盘热释放十字连线（thermal relief spoke）：仅当同父 SOLID POUR 已有实心覆铜
            # 且 strokeWidth > 0、子路径全为直线段 L 时按同层铜线建模；纯描边/网格/圆弧仍保守不判定。
            if not (has_solid_fill and sw > 1e-12):
                return None, "unsupported_poured_fill_variant", "POURED 包含非实心填充（fill!=True）的描边铜区。"
            half_w = (sw * POURED_UNIT_TO_MM) / 2.0
            for sidx, sp in enumerate(paths_mm):
                if not isinstance(sp, list) or len(sp) < 5 or isinstance(sp[0], str):
                    return None, "unsupported_poured_fill_variant", "POURED 描边项不是可建模的热焊盘直线段。"
                sx0, sy0 = _num(sp[0]), _num(sp[1])
                if sx0 is None or sy0 is None:
                    return None, "invalid_poured_geometry", "POURED 热焊盘线段起点非法。"
                cur_x, cur_y = sx0, sy0
                j = 2
                seg_idx = 0
                while j < len(sp):
                    if sp[j] != "L":
                        return None, "unsupported_poured_fill_variant", "POURED 描边项含非直线指令，保守不判定。"
                    j += 1
                    cnt = 0
                    while j < len(sp) and not isinstance(sp[j], str):
                        if j + 1 >= len(sp):
                            return None, "invalid_poured_geometry", "POURED 热焊盘线段坐标截断。"
                        nx, ny = _num(sp[j]), _num(sp[j + 1])
                        if nx is None or ny is None:
                            return None, "invalid_poured_geometry", "POURED 热焊盘线段终点非法。"
                        if math.hypot(nx - cur_x, ny - cur_y) > 1e-12:
                            spoke_nodes.append(
                                {
                                    "kind": "line",
                                    "id": f"{pour_id}#spoke{idx}_{sidx}_{seg_idx}",
                                    "layers": frozenset((layer_id,)),
                                    "layer": layer_id,
                                    "ax": cur_x,
                                    "ay": cur_y,
                                    "bx": nx,
                                    "by": ny,
                                    "half_width": half_w,
                                    "obj": pour,
                                }
                            )
                            seg_idx += 1
                        cur_x, cur_y = nx, ny
                        j += 2
                        cnt += 1
                    if cnt == 0:
                        return None, "invalid_poured_geometry", "POURED 热焊盘线段缺少顶点。"
                if seg_idx == 0:
                    return None, "unsupported_poured_fill_variant", "POURED 描边项不包含有效直线段。"
            continue
        if abs(sw) > 1e-12:
            return None, "unsupported_poured_fill_variant", "POURED 包含非零 strokeWidth 描边铜区，保守不判定。"
        rings: list[dict[str, Any]] = []
        for sp in paths_mm:
            ring = _parse_poured_subpath_to_ring(sp)
            if ring is None:
                return None, "invalid_poured_geometry", "POURED 子路径包含非法或未支持几何指令。"
            rings.append(ring)
        fill_bbox = (
            min(r["bbox"][0] for r in rings),
            min(r["bbox"][1] for r in rings),
            max(r["bbox"][2] for r in rings),
            max(r["bbox"][3] for r in rings),
        )
        node_id = f"{pour_id}#fill{idx}" if len(fills) > 1 else pour_id
        solid_nodes.append(
            {
                "kind": "pour",
                "id": node_id,
                "pour_id": pour_id,
                "fill_index": idx,
                "layers": frozenset((layer_id,)),
                "layer": layer_id,
                "rings": rings,
                "bbox": fill_bbox,
                "obj": pour,
            }
        )
    nodes.extend(solid_nodes)
    nodes.extend(spoke_nodes)

    outline = pour.get("outline_bbox_mm")
    if isinstance(outline, list) and len(outline) == 4:
        nums = [_num(v) for v in outline]
        if all(v is not None for v in nums):
            ox1, oy1, ox2, oy2 = nums  # type: ignore[misc]
            margin = max(_num(pour.get("width_mm")) or 0.0, 0.5) + _FLOAT_EPS
            for n in solid_nodes:
                fx1, fy1, fx2, fy2 = n["bbox"]
                if fx1 < ox1 - margin or fx2 > ox2 + margin or fy1 < oy1 - margin or fy2 > oy2 + margin:
                    return (
                        None,
                        "pour_bounds_unit_mismatch",
                        "POURED 铜皮外接框超出父 POUR 边框范围（疑似单位口径不一致），保守不判定。",
                    )
    return nodes, None, None


def _nodes_touch(a: dict[str, Any], b: dict[str, Any], tol: float) -> bool:
    if a["layers"].isdisjoint(b["layers"]):
        return False
    if _boxes_disjoint(_expand_bbox(_node_bbox(a), tol + _FLOAT_EPS), _node_bbox(b)):
        return False
    ka, kb = a["kind"], b["kind"]
    if ka == "pour" or a.get("shape_kind") == "polygon":
        return _pour_touches_node(a, b, tol)
    if kb == "pour" or b.get("shape_kind") == "polygon":
        return _pour_touches_node(b, a, tol)
    if ka == "arc" and kb == "arc":
        return _arc_arc_distance(a, b) <= a["half_width"] + b["half_width"] + tol + _FLOAT_EPS
    if ka == "arc" and kb == "line":
        return _segment_arc_distance(b["ax"], b["ay"], b["bx"], b["by"], a) <= a["half_width"] + b["half_width"] + tol + _FLOAT_EPS
    if ka == "line" and kb == "arc":
        return _nodes_touch(b, a, tol)
    if ka == "arc" and kb == "via":
        return _point_arc_distance(b["cx"], b["cy"], a) <= a["half_width"] + b["r"] + tol + _FLOAT_EPS
    if ka == "via" and kb == "arc":
        return _nodes_touch(b, a, tol)
    if ka == "arc" and kb == "pad":
        return _arc_pad_distance(a, b) <= a["half_width"] + tol + _FLOAT_EPS
    if ka == "pad" and kb == "arc":
        return _nodes_touch(b, a, tol)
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

    pours_by_key: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
    for pour in pcb.get("pours", []) or []:
        if not isinstance(pour, dict):
            continue
        net_name = _net(pour.get("net_name"))
        if net_name:
            key = (_scope_key_of(pour), net_name)
            routed_keys.add(key)
            pours_by_key[key].append(pour)

    unmodeled = _unmodeled_copper_by_key(pcb)
    comp_by_id: dict[Any, dict[str, Any]] = {}
    for comp in pcb.get("components", []) or []:
        if not isinstance(comp, dict) or comp.get("id") is None:
            continue
        cid = str(comp.get("id"))
        skey = _scope_key_of(comp)
        comp_by_id[(skey, cid)] = comp
        if skey == ("__unscoped__", ""):
            comp_by_id[cid] = comp
        else:
            comp_by_id.setdefault(cid, comp)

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
        for pour in pours_by_key.get(key, []):
            pour_nodes, reason, detail = _model_pour(pour)
            if pour_nodes is None:
                problems.append(
                    _indeterminate("POUR", pour, net_name, reason or "unsupported_pour", detail or "", scope_key)
                )
            else:
                nodes.extend(pour_nodes)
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
        arc_count = sum(1 for n in nodes if n["kind"] == "arc")
        via_count = sum(1 for n in nodes if n["kind"] == "via")
        pour_count = sum(1 for n in nodes if n["kind"] == "pour")
        routed_count = line_count + arc_count + via_count + pour_count
        findings.append(
            {
                "net_name": net_name,
                "first_pad": first_pad,
                "component_count": len(components),
                "components": components,
                "pad_count": len(net_pads),
                "line_count": line_count,
                "arc_count": arc_count,
                "via_count": via_count,
                "pour_count": pour_count,
                "routed_object_count": routed_count,
                "tolerance_mm": tol,
                "extra": {
                    "issue": "open_circuit",
                    "coverage_subset": "same_net_routed_copper_contact_graph",
                    "net_name": net_name,
                    "connectivity_components": len(components),
                    "component_count": len(components),
                    "pad_count": len(net_pads),
                    "line_count": line_count,
                    "arc_count": arc_count,
                    "via_count": via_count,
                    "pour_count": pour_count,
                    "routed_object_count": routed_count,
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
