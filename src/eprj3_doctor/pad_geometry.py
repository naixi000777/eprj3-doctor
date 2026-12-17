"""原生焊盘路径（POLYGON）的语法校验与二维几何工具。

原生 ``defaultPad.padType == "POLYGON"`` 不使用 width/height，而是用 ``path``
描述外形。该字段是扁平数组，支持：

- ``["CIRCLE", cx, cy, r]``：整圆；
- 以两个数值坐标为起点、后接 ``L`` / ``ARC`` / ``CARC`` / ``C`` 指令的
  不间断路径。``POLYGON`` 不支持 ``["R", ...]`` 矩形简写。

本模块把“语法是否合法”和“当前版本能否计算精确几何”分开：

- 结构错误/非有限数/退化零面积路径 -> ``MALFORMED``（拒收）；
- 语法合法、但属于当前尚未支持的曲线指令 -> ``UNSUPPORTED_NATIVE_VARIANT``
  （同样隔离，不冒充已解析成功，也不误报为文件损坏）；
- 线性 ``L`` 多边形与 ``CIRCLE`` -> 返回原始路径、顶点和外接矩形。

模块只用标准库，不依赖工程解析器，供日志 schema 校验、IR 构建与规则层共用。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence

MALFORMED = "MALFORMED"
UNSUPPORTED_NATIVE_VARIANT = "UNSUPPORTED_NATIVE_VARIANT"

_UNSUPPORTED_CURVE_COMMANDS = frozenset({"ARC", "CARC", "C"})
_SUPPORTED_COMMANDS = frozenset({"L", "ARC", "CARC", "C"})


@dataclass(slots=True, frozen=True)
class PadPathAnalysis:
    """单个 POLYGON ``path`` 的分析结果。"""

    issue_kind: str | None = None
    message: str | None = None
    geometry_type: str | None = None
    raw_path: list[Any] | None = None
    points_mil: tuple[tuple[float, float], ...] | None = None
    circle_mil: tuple[float, float, float] | None = None
    bbox_mil: tuple[float, float, float, float] | None = None
    closed: bool = False

    @property
    def ok(self) -> bool:
        return self.issue_kind is None and self.geometry_type is not None


def _fail(message: str) -> PadPathAnalysis:
    return PadPathAnalysis(issue_kind=MALFORMED, message=message)


def _is_json_number(value: Any) -> bool:
    """path 坐标只接受 JSON 有限数值；bool/字符串/NaN/Infinity 都不是原生数值。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _bbox_of_points(points: Sequence[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def analyze_pad_path(path: Any) -> PadPathAnalysis:
    """校验并分类原生 POLYGON 路径。

    线性多边形自动闭合（与原生“首尾自动闭合”一致）；返回值中的
    ``points_mil`` 保留路径给出的原始顶点顺序，末点是否重复由 ``closed`` 表示。
    """
    if not isinstance(path, list) or not path:
        return _fail("必须是非空数组")

    if path[0] == "CIRCLE":
        if len(path) != 4:
            return _fail("CIRCLE 形式必须恰为 [\"CIRCLE\", cx, cy, r]")
        if not all(_is_json_number(v) for v in path[1:]):
            return _fail("CIRCLE 的 cx/cy/r 必须是有限数值")
        cx, cy, r = (float(v) for v in path[1:])
        if r <= 0:
            return _fail("CIRCLE 半径 r 必须大于 0")
        return PadPathAnalysis(
            geometry_type="circle",
            raw_path=list(path),
            circle_mil=(cx, cy, r),
            bbox_mil=(cx - r, cy - r, cx + r, cy + r),
            closed=True,
        )

    if path[0] == "R":
        return _fail("POLYGON 不支持 [\"R\", ...] 矩形简写；只接受 CIRCLE 或起点+指令序列")
    if not _is_json_number(path[0]):
        return _fail("首元素必须是指令名或有限数值起点")
    if len(path) < 2 or not _is_json_number(path[1]):
        return _fail("起点必须包含两个有限数值坐标")

    points: list[tuple[float, float]] = [(float(path[0]), float(path[1]))]
    i = 2
    saw_command = False
    curve_commands: list[str] = []
    if i >= len(path):
        return _fail("路径缺少 L/ARC/CARC/C 指令段")

    while i < len(path):
        cmd = path[i]
        if not isinstance(cmd, str):
            return _fail(f"索引 {i} 期望指令名，实际为 {type(cmd).__name__}")
        if cmd not in _SUPPORTED_COMMANDS:
            return _fail(f"未知或不适用于 POLYGON 的路径指令 {cmd!r}")
        saw_command = True
        i += 1

        if cmd == "L":
            start = i
            while i < len(path) and not isinstance(path[i], str):
                if not _is_json_number(path[i]):
                    return _fail(f"L 参数索引 {i} 必须是有限数值")
                i += 1
            coords = [float(v) for v in path[start:i]]
            if not coords or len(coords) % 2 != 0:
                return _fail("L 指令必须跟至少一组 x,y 数值对")
            for j in range(0, len(coords), 2):
                points.append((coords[j], coords[j + 1]))
            continue

        if cmd in ("ARC", "CARC"):
            if i + 3 > len(path) or not all(_is_json_number(v) for v in path[i : i + 3]):
                return _fail(f"{cmd} 指令必须跟 angle,endX,endY 三个有限数值")
            curve_commands.append(cmd)
            i += 3
            continue

        # C：三阶贝塞尔。原生文档为“起点 + C + 每段 3 个后续点”。
        start = i
        while i < len(path) and not isinstance(path[i], str):
            if not _is_json_number(path[i]):
                return _fail(f"C 参数索引 {i} 必须是有限数值")
            i += 1
        count = i - start
        if count < 6 or count % 6 != 0:
            return _fail("C 指令每段必须包含 6 个有限数值（两个控制点与一个终点坐标）")
        curve_commands.append(cmd)

    if not saw_command:
        return _fail("路径必须包含至少一个指令段")

    if curve_commands:
        cmds = "/".join(dict.fromkeys(curve_commands))
        return PadPathAnalysis(
            issue_kind=UNSUPPORTED_NATIVE_VARIANT,
            message=(
                f"path 使用合法但当前未支持的曲线指令 {cmds}；"
                "目前只能精确计算 L 线性多边形与 CIRCLE 的几何，不能以近似 bbox 冒充完整支持"
            ),
        )

    if len(points) < 3:
        return _fail("线性多边形至少需要 3 个顶点")
    if len(set(points)) < 3:
        return _fail("线性多边形必须有至少 3 个不同顶点")
    area2 = 0.0
    for idx, (x1, y1) in enumerate(points):
        x2, y2 = points[(idx + 1) % len(points)]
        area2 += x1 * y2 - x2 * y1
    if abs(area2) <= 1e-12:
        return _fail("线性多边形面积为 0（退化/共线）")

    closed = math.isclose(points[0][0], points[-1][0], rel_tol=0.0, abs_tol=1e-9) and math.isclose(
        points[0][1], points[-1][1], rel_tol=0.0, abs_tol=1e-9
    )
    return PadPathAnalysis(
        geometry_type="polygon",
        raw_path=list(path),
        points_mil=tuple(points),
        bbox_mil=_bbox_of_points(points),
        closed=closed,
    )


def _point_strictly_in_rect(
    point: Sequence[float], rect: tuple[float, float, float, float], eps: float = 1e-12
) -> bool:
    x, y = point
    return rect[0] + eps < x < rect[2] - eps and rect[1] + eps < y < rect[3] - eps


def _point_on_segment(
    px: float,
    py: float,
    ax: float,
    ay: float,
    bx: float,
    by: float,
    eps: float = 1e-9,
) -> bool:
    cross = (px - ax) * (by - ay) - (py - ay) * (bx - ax)
    if abs(cross) > eps:
        return False
    return (
        min(ax, bx) - eps <= px <= max(ax, bx) + eps
        and min(ay, by) - eps <= py <= max(ay, by) + eps
    )


def _point_in_polygon_strict(point: Sequence[float], polygon: Sequence[Sequence[float]]) -> bool:
    """射线法；边界上的点不算严格内部，与既有严格 box 相交语义一致。"""
    pts = list(polygon)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < 3:
        return False
    px, py = float(point[0]), float(point[1])
    n = len(pts)
    for idx in range(n):
        ax, ay = pts[idx]
        bx, by = pts[(idx + 1) % n]
        if _point_on_segment(px, py, ax, ay, bx, by):
            return False
    inside = False
    for idx in range(n):
        ax, ay = pts[idx]
        bx, by = pts[(idx + 1) % n]
        if (ay > py) != (by > py):
            x_cross = ax + (py - ay) * (bx - ax) / (by - ay)
            if px < x_cross:
                inside = not inside
    return inside


def _segment_enters_rect_interior(
    p: Sequence[float], q: Sequence[float], rect: tuple[float, float, float, float]
) -> bool:
    """Liang–Barsky 裁剪到闭矩形；裁剪段中点严格落在矩形内部才判定有面积相交。"""
    xmin, ymin, xmax, ymax = rect
    if xmin >= xmax or ymin >= ymax:
        return False
    x0, y0 = float(p[0]), float(p[1])
    dx = float(q[0]) - x0
    dy = float(q[1]) - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in (
        (-dx, x0 - xmin),
        (dx, xmax - x0),
        (-dy, y0 - ymin),
        (dy, ymax - y0),
    ):
        if abs(pk) <= 1e-15:
            if qk < 0:
                return False
            continue
        r = qk / pk
        if pk < 0:
            if r > t1:
                return False
            if r > t0:
                t0 = r
        else:
            if r < t0:
                return False
            if r < t1:
                t1 = r
    if t1 <= t0 + 1e-15:
        return False
    tm = (t0 + t1) / 2.0
    mx, my = x0 + tm * dx, y0 + tm * dy
    eps = 1e-12
    return xmin + eps < mx < xmax - eps and ymin + eps < my < ymax - eps


def polygon_intersects_rect(
    points: Sequence[Sequence[float]], rect: tuple[float, float, float, float]
) -> bool:
    """线性简单/凹多边形与轴对齐矩形是否有严格内部重叠（边/点相切不算）。

    该判定用于丝印压焊盘的精确多边形分支，避免用凹形多边形的外接矩形
    把位于凹口空白处的丝印误报为压焊盘。
    """
    pts = [tuple(float(v) for v in p) for p in points]
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < 3:
        return False
    xmin, ymin, xmax, ymax = (float(v) for v in rect)
    if xmin >= xmax or ymin >= ymax:
        return False
    if any(_point_strictly_in_rect(p, (xmin, ymin, xmax, ymax)) for p in pts):
        return True
    for corner in ((xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax)):
        if _point_in_polygon_strict(corner, pts):
            return True
    n = len(pts)
    for idx in range(n):
        if _segment_enters_rect_interior(pts[idx], pts[(idx + 1) % n], (xmin, ymin, xmax, ymax)):
            return True
    return False
