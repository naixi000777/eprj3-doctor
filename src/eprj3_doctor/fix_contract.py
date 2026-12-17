"""「查 → 改 → 验」Agent 标准工具契约：确定性修复建议与「工程语义 Diff 修复验收」。

- suggest_fixes(report, ir)：把体检 findings 映射为结构化修复动作（纯确定性几何 /
  集合运算，不调用 AI，不修改任何文件）。risk_level 语义：
  * safe   —— 参数齐全、可由 Agent 经嘉立创 EDA CLI 自动执行（仍建议先备份工程）；
  * manual —— 涉及电气意图 / 选型 / 人为决策，必须弹窗询问用户，不得自动执行。
- finding_fid(finding)：稳定 finding 身份键（rule_id:subtype:object_identity），
  不含行号与中文 message，跨快照 / 行号漂移仍可对齐。
- semantic_diff(before_ir, after_ir, allowed_changes)：工程语义 Diff，逐类别列出
  对象增删与字段变化、网络拓扑指纹对比，并按白名单给出 unexpected_changes。
- verify_fix(...)：在 finding 多集差（resolved/remaining/new/zeroed/scoped_zeroed）
  之上叠加语义 Diff、验证上下文一致性与覆盖度回归，输出四态 verdict
  （PASS / PASS_WITH_REMAINING / FAIL / INCONCLUSIVE），独立判断「工程是否真被修好」，
  拦截「告警归零但设计改坏」的假修复。

本模块只读：输入均为已解析的 report / IR 字典，输出均为可 JSON 序列化的字典。
契约全文见 docs/VERIFIED_FIX.md。
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from typing import Any

from .electrical_value import parse_electrical
from .material_identity import resolve_component_identity

# 丝印平移余量（mm）：大于 rules.py 默认 pad_margin_mm=0.05，保证移动后 W001 必然消除。
CLEARANCE_MM = 0.1

# 语义 Diff 容差：坐标 / 宽度 / 孔径等线性量 0.001mm；角度 0.001°（归一化到 [0,360)）。
GEOM_TOL_MM = 0.001
ANGLE_TOL_DEG = 0.001

# finding 身份键中 extra 对象 id 的优先顺序（与契约文档一致）。
_OBJECT_ID_KEYS = ("component_id", "pad_id", "track_id", "object_id")

# finding 稳定子类型候选键（按序取第一个非空值；无则 "-"）。
_SUBTYPE_KEYS = ("scope", "issue", "pin_number", "kind", "pcb")

# 线性几何字段（mm），按 GEOM_TOL_MM 容差比较；None 视为 0。
_MM_FIELDS = frozenset(
    {
        "x_mm", "y_mm", "center_x_mm", "center_y_mm", "width_mm", "height_mm",
        "hole_width_mm", "hole_height_mm", "hole_diameter_mm", "via_diameter_mm",
        "start_x_mm", "start_y_mm", "end_x_mm", "end_y_mm",
        "min_x_mm", "min_y_mm", "max_x_mm", "max_y_mm",
    }
)
# 角度字段（度），按 ANGLE_TOL_DEG 容差并归一化比较。
_ANGLE_FIELDS = frozenset({"angle", "rotation"})

# 语义投影版本：v2 起器件电气/采购/属性字段、来源归一后的有效身份与完整板框几何
# 均进入 Diff。版本变化时 verification_scope.semantic_projection_version 一并变化。
SEMANTIC_PROJECTION_VERSION = 2

# 各类别参与字段级 Diff 的字段（缺失字段两侧同为 None 时不产生变化）。
_COMPONENT_PCB_FIELDS = (
    "designator", "name", "device_uuid", "footprint_uuid", "footprint_title",
    "value", "manufacturer_part", "supplier_part", "attrs", "embedded_attrs",
    "effective_identity", "layer_id", "angle", "x_mm", "y_mm",
)
_COMPONENT_SCH_FIELDS = (
    "kind", "designator", "name", "device_uuid", "symbol_uuid", "footprint_uuid",
    "value", "manufacturer_part", "supplier_part", "add_into_bom", "global_net_name",
    "attrs", "embedded_attrs", "effective_identity", "rotation", "is_mirror", "x_mm", "y_mm",
)
_PAD_FIELDS = (
    "num", "component_id", "net_name", "layer_id", "pad_type", "shape", "plated",
    "center_x_mm", "center_y_mm", "width_mm", "height_mm", "hole_width_mm", "hole_height_mm",
)
_TRACK_FIELDS = (
    "type", "net_name", "layer_id", "start_x_mm", "start_y_mm", "end_x_mm", "end_y_mm",
    "width_mm", "angle", "center_x_mm", "center_y_mm", "hole_diameter_mm", "via_diameter_mm",
)
_SILK_FIELDS = (
    "text", "layer_id", "angle", "font_size_mil", "x_mm", "y_mm",
    "min_x_mm", "min_y_mm", "max_x_mm", "max_y_mm",
)
_SILK_BBOX_FIELDS = ("min_x_mm", "min_y_mm", "max_x_mm", "max_y_mm")

# 需要语义归一后才比较的器件字段。
_ELECTRICAL_VALUE_FIELDS = frozenset({"value"})
_SEMANTIC_TEXT_FIELDS = frozenset({
    "name", "manufacturer_part", "supplier_part", "footprint_title",
    "add_into_bom", "global_net_name",
})
_ATTR_MAP_FIELDS = frozenset({"attrs", "embedded_attrs", "attributes"})
_EFFECTIVE_IDENTITY_FIELDS = frozenset({"effective_identity"})
_PROJECTED_COMPONENT_FIELDS = _ELECTRICAL_VALUE_FIELDS | _SEMANTIC_TEXT_FIELDS | _ATTR_MAP_FIELDS | _EFFECTIVE_IDENTITY_FIELDS


def _boxes_overlap(
    ax1: float, ay1: float, ax2: float, ay2: float, bx1: float, by1: float, bx2: float, by2: float
) -> bool:
    """与 rules._boxes_overlap 相同的严格相交判定（边界相切不算相交）。"""
    return not (ax2 <= bx1 or ax1 >= bx2 or ay2 <= by1 or ay1 >= by2)


def _pad_box(pad: dict[str, Any], margin: float) -> tuple[float, float, float, float]:
    """焊盘外扩 margin 后的包围盒（与 rules 的丝印压焊盘判定同构）。"""
    pw = max(float(pad.get("width_mm") or 0), 0.1) / 2.0 + margin
    ph = max(float(pad.get("height_mm") or 0), 0.1) / 2.0 + margin
    px = float(pad["center_x_mm"])
    py = float(pad["center_y_mm"])
    return px - pw, py - ph, px + pw, py + ph


def _layer_conflict(silk_layer: Any, pad_layer: Any) -> bool:
    """丝印层与焊盘层是否可能冲突（TopSilk 3→Top 1/Multi 12；BottomSilk 4→Bottom 2/Multi 12）。"""
    if pad_layer == 12:
        return True
    if silk_layer == 3:
        return pad_layer == 1
    if silk_layer == 4:
        return pad_layer == 2
    return True


def _compute_silk_move(silk: dict[str, Any], ir: dict[str, Any]) -> tuple[float, float] | None:
    """计算丝印的最小平移 (dx_mm, dy_mm)：不压任何同层焊盘且在所有板框内，留 CLEARANCE_MM 余量。

    候选方向来自每个压到的焊盘的四条边（左/右/上/下逃逸）与板框夹逼偏移，
    再做 dx×dy 组合以应对多焊盘场景；在全部可行候选中取位移欧氏范数最小者
    （平手时按 |dx|+|dy|、dx、dy 确定性排序）。无可行平移时返回 None。
    """
    pcb = ir.get("pcb", {})
    sx1 = float(silk["min_x_mm"])
    sy1 = float(silk["min_y_mm"])
    sx2 = float(silk["max_x_mm"])
    sy2 = float(silk["max_y_mm"])
    s_layer = silk.get("layer_id")

    pads = [p for p in pcb.get("pads", []) if _layer_conflict(s_layer, p.get("layer_id"))]
    outlines = [
        (float(ob["min_x_mm"]), float(ob["min_y_mm"]), float(ob["max_x_mm"]), float(ob["max_y_mm"]))
        for ob in pcb.get("board_outlines", [])
    ]

    def feasible(dx: float, dy: float, clearance: float) -> bool:
        x1, y1, x2, y2 = sx1 + dx, sy1 + dy, sx2 + dx, sy2 + dy
        for pad in pads:
            if _boxes_overlap(x1, y1, x2, y2, *_pad_box(pad, clearance)):
                return False
        for ox1, oy1, ox2, oy2 in outlines:
            if x1 < ox1 + clearance or y1 < oy1 + clearance or x2 > ox2 - clearance or y2 > oy2 - clearance:
                return False
        return True

    dxs: set[float] = set()
    dys: set[float] = set()
    for pad in pads:
        box = _pad_box(pad, CLEARANCE_MM)
        if not _boxes_overlap(sx1, sy1, sx2, sy2, *box):
            continue
        bx1, by1, bx2, by2 = box
        dxs.add(bx1 - sx2)  # 向左逃逸
        dxs.add(bx2 - sx1)  # 向右逃逸
        dys.add(by1 - sy2)  # 向下逃逸
        dys.add(by2 - sy1)  # 向上逃逸
    for ox1, oy1, ox2, oy2 in outlines:
        if sx1 < ox1 + CLEARANCE_MM:
            dxs.add(ox1 + CLEARANCE_MM - sx1)
        if sx2 > ox2 - CLEARANCE_MM:
            dxs.add(ox2 - CLEARANCE_MM - sx2)
        if sy1 < oy1 + CLEARANCE_MM:
            dys.add(oy1 + CLEARANCE_MM - sy1)
        if sy2 > oy2 - CLEARANCE_MM:
            dys.add(oy2 - CLEARANCE_MM - sy2)

    candidates: set[tuple[float, float]] = {(0.0, 0.0)}
    candidates.update((dx, 0.0) for dx in dxs)
    candidates.update((0.0, dy) for dy in dys)
    candidates.update((dx, dy) for dx in dxs for dy in dys)

    feasible_candidates = [c for c in sorted(candidates) if feasible(c[0], c[1], CLEARANCE_MM)]
    if not feasible_candidates:
        return None
    best = min(
        feasible_candidates,
        key=lambda d: (math.hypot(d[0], d[1]), abs(d[0]) + abs(d[1]), d[0], d[1]),
    )
    # 圆整到 0.0001mm 便于 EDA CLI 使用；圆整后仍须保留 ≥0.099mm 余量（>规则阈值 0.05）。
    rdx, rdy = round(best[0], 4), round(best[1], 4)
    if feasible(rdx, rdy, CLEARANCE_MM - 0.001):
        return rdx, rdy
    return best


def _finding_object_id(finding: dict[str, Any]) -> Any:
    extra = finding.get("extra") or {}
    for key in _OBJECT_ID_KEYS:
        val = extra.get(key)
        if val is not None and val != "":
            return val
    return None


def _base_action(
    finding: dict[str, Any],
    *,
    action: str,
    risk_level: str,
    params: dict[str, Any],
    expected_effect: str,
    precondition: str,
    object_id: Any = None,
) -> dict[str, Any]:
    loc = finding.get("location") or {}
    return {
        "action_id": "",  # 由 suggest_fixes 统一编号
        "rule_id": finding.get("rule_id"),
        "severity": finding.get("severity"),
        "risk_level": risk_level,
        "action": action,
        "target": {
            "file": loc.get("file"),
            "line": loc.get("line"),
            "designator": loc.get("designator"),
            "net_name": loc.get("net_name"),
            "object_id": object_id if object_id is not None else _finding_object_id(finding),
            "x_mm": loc.get("x_mm"),
            "y_mm": loc.get("y_mm"),
        },
        "params": params,
        "expected_effect": expected_effect,
        "precondition": precondition,
        "verify_hint": {"rule_id": finding.get("rule_id"), "designator": loc.get("designator")},
    }


def _designator_prefix(
    finding: dict[str, Any], comp: dict[str, Any] | None, ir: dict[str, Any]
) -> str:
    """按位号前缀推断建议位号的字母部分：finding 位号 → message → 器件库 Designator → 'U'。"""
    des = (finding.get("location") or {}).get("designator")
    if isinstance(des, str):
        m = re.match(r"^([A-Za-z]+)", des.strip())
        if m:
            return m.group(1).upper()
    m = re.search(r"([A-Za-z]+)\?", str(finding.get("message") or ""))
    if m:
        return m.group(1).upper()
    if comp:
        dev = ir.get("devices", {}).get(comp.get("device_uuid") or "") or {}
        lib_des = (dev.get("attributes") or {}).get("Designator")
        if isinstance(lib_des, str):
            m = re.match(r"^([A-Za-z]+)", lib_des.strip())
            if m:
                return m.group(1).upper()
    return "U"


def _next_designator(prefix: str, used: set[str]) -> str:
    """在已用位号集合（含本批次已建议位号）中取同前缀 max+1。"""
    pat = re.compile(re.escape(prefix) + r"(\d+)$", re.IGNORECASE)
    max_n = 0
    for des in used:
        m = pat.fullmatch(des.strip())
        if m:
            max_n = max(max_n, int(m.group(1)))
    n = max_n + 1
    while f"{prefix}{n}" in used:
        n += 1
    suggested = f"{prefix}{n}"
    used.add(suggested)
    return suggested


def _silk_for_finding(
    finding: dict[str, Any], silks: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """按 file+line 精确定位丝印对象，回退到 text+锚点坐标匹配。"""
    loc = finding.get("location") or {}
    extra = finding.get("extra") or {}
    for silk in silks:
        if silk.get("file") == loc.get("file") and silk.get("line") == loc.get("line"):
            return silk
    for silk in silks:
        if (
            silk.get("text") == extra.get("silk_text")
            and silk.get("x_mm") == loc.get("x_mm")
            and silk.get("y_mm") == loc.get("y_mm")
        ):
            return silk
    return None


def suggest_fixes(report: dict[str, Any], ir: dict[str, Any]) -> list[dict[str, Any]]:
    """把体检报告 findings 映射为结构化修复动作列表（纯确定性，只读，不调用 AI）。

    同一丝印对象的 silk_on_pad / silk_out_of_board 两条 finding 合并为一个
    move_silkscreen 动作（一次平移同时解决压焊盘与出板框）。
    未知 / 新增 rule_id 一律兜底为 manual 的 review_finding 通用动作，
    不崩溃、不静默丢弃。
    """
    actions: list[dict[str, Any]] = []
    pcb = ir.get("pcb", {})
    silks = pcb.get("silkscreens", [])
    comps_by_id: dict[str, dict[str, Any]] = {}
    for comp in ir.get("schematics", {}).get("components", []):
        comps_by_id[comp.get("id")] = comp
    for comp in pcb.get("components", []):
        comps_by_id[comp.get("id")] = comp
    used_designators: set[str] = {
        c["designator"].strip()
        for c in comps_by_id.values()
        if isinstance(c.get("designator"), str) and c["designator"].strip()
    }
    moved_silks: set[str] = set()

    for finding in report.get("findings", []):
        rule_id = finding.get("rule_id")
        loc = finding.get("location") or {}
        extra = finding.get("extra") or {}
        action: dict[str, Any] | None = None

        if rule_id == "W001":
            silk = _silk_for_finding(finding, silks)
            if silk is None or silk.get("id") in moved_silks:
                continue
            moved_silks.add(silk.get("id"))
            move = _compute_silk_move(silk, ir)
            if move is not None:
                dx, dy = move
                params = {
                    "object_id": silk.get("id"),
                    "dx_mm": dx,
                    "dy_mm": dy,
                    "clearance_mm": CLEARANCE_MM,
                    "from_x_mm": silk.get("x_mm"),
                    "from_y_mm": silk.get("y_mm"),
                    "to_x_mm": round(float(silk.get("x_mm") or 0) + dx, 6),
                    "to_y_mm": round(float(silk.get("y_mm") or 0) + dy, 6),
                }
                action = _base_action(
                    finding,
                    action="move_silkscreen",
                    risk_level="safe",
                    params=params,
                    expected_effect=(
                        f"丝印 '{silk.get('text')}' 平移 ({dx:+.4f}, {dy:+.4f}) mm 后"
                        f"不再压焊盘且回到板框内（保留 {CLEARANCE_MM}mm 余量），W001 消除"
                    ),
                    precondition=(
                        "备份工程文件；确认丝印对象仍存在且坐标未变；"
                        "按 object_id 定位 STRING/ATTR 图元后修改其 x/y（PCB 坐标单位 mil，1mm=1/0.0254mil）"
                    ),
                    object_id=silk.get("id"),
                )
            else:
                action = _base_action(
                    finding,
                    action="move_silkscreen",
                    risk_level="manual",
                    params={
                        "object_id": silk.get("id"),
                        "guidance": (
                            f"未找到满足 {CLEARANCE_MM}mm 余量的可行平移（焊盘/板框约束过紧），"
                            "请人工调整丝印位置、缩小字号或改用隐藏丝印"
                        ),
                    },
                    expected_effect="人工重排丝印后 W001 消除",
                    precondition="备份工程文件；人工确认丝印可读性与装配辨识度",
                    object_id=silk.get("id"),
                )

        elif rule_id == "E004":
            track_id = extra.get("track_id")
            required = extra.get("required_min_width_mm")
            if track_id is not None and required is not None:
                width = float(required)
                action = _base_action(
                    finding,
                    action="set_track_width",
                    risk_level="safe",
                    params={"track_id": track_id, "width_mm": width},
                    expected_effect=(
                        f"网络 '{loc.get('net_name') or '(无网络)'}' 走线加宽至 {width}mm，"
                        "满足最小线宽/载流要求，E004 消除"
                    ),
                    precondition=(
                        "备份工程文件；确认走线仍存在；加宽后复核与相邻走线/焊盘的间距是否仍满足 DRC"
                    ),
                    object_id=track_id,
                )
            else:
                action = _base_action(
                    finding,
                    action="set_track_width",
                    risk_level="manual",
                    params={"guidance": "finding 缺少 track_id/required_min_width_mm，请人工定位走线并按载流要求加宽"},
                    expected_effect="走线加宽后 E004 消除",
                    precondition="备份工程文件",
                )

        elif rule_id == "E002" and "缺失" in str(finding.get("message") or ""):
            comp_id = extra.get("component_id")
            comp = comps_by_id.get(comp_id)
            prefix = _designator_prefix(finding, comp, ir)
            suggested = _next_designator(prefix, used_designators)
            action = _base_action(
                finding,
                action="assign_designator",
                risk_level="safe",
                params={"component_id": comp_id, "suggested_designator": suggested},
                expected_effect=f"为未编号器件分配位号 {suggested}，E002 缺失项消除",
                precondition=(
                    "备份工程文件；原理图改号后需同步 PCB（更新 PCB 元件位号或重新导入变更），"
                    "否则会引入 E005 不一致"
                ),
                object_id=comp_id,
            )

        elif rule_id == "E002":
            action = _base_action(
                finding,
                action="rename_designator_decision",
                risk_level="manual",
                params={
                    "component_id": extra.get("component_id"),
                    "designator": loc.get("designator"),
                    "count": extra.get("count"),
                    "guidance": (
                        "位号重复需人工决策：确认哪个器件沿用原位号，其余按同类前缀顺延重编号，"
                        "并同时同步原理图与 PCB，避免引入 E005"
                    ),
                },
                expected_effect="重复位号经人工重命名后 E002 消除",
                precondition="备份工程文件；人工确认重命名方案后再执行",
            )

        elif rule_id == "E001":
            if extra.get("pin_number") is not None:
                guidance = (
                    "引脚悬空：在原理图中把该引脚连接到目标网络（导线/网络标签/电源端口），"
                    "或确认无需连接并放置 NC 标记"
                )
            elif extra.get("pad_count") == 1:
                guidance = (
                    f"单端网络 '{loc.get('net_name')}'：确认该网络应连接的其他焊盘并补全布线，"
                    "或合并/删除孤立网络"
                )
            else:
                guidance = (
                    "焊盘未分配网络：在 PCB 中为该焊盘指定网络，"
                    "或确认其为机械安装孔并设置为非金属化孔"
                )
            params: dict[str, Any] = {"guidance": guidance}
            for key in ("pin_number", "pad_id", "pad_num", "page", "pad_count"):
                if extra.get(key) is not None:
                    params[key] = extra[key]
            if loc.get("net_name"):
                params["net_name"] = loc["net_name"]
            action = _base_action(
                finding,
                action="connect_pin_or_net",
                risk_level="manual",
                params=params,
                expected_effect="引脚/焊盘/网络按电气意图连通后 E001 消除",
                precondition="备份工程文件；连接关系必须由人工确认电气意图，不得自动改网",
            )

        elif rule_id == "E003":
            action = _base_action(
                finding,
                action="bind_footprint",
                risk_level="manual",
                params={
                    "designator": loc.get("designator"),
                    "footprint_uuid": extra.get("footprint_uuid"),
                    "scope": extra.get("scope"),
                    "guidance": (
                        "在器件属性中绑定有效封装（从库中选择或新建），"
                        "确认封装焊盘数/引脚映射与符号一致后同步到 PCB"
                    ),
                },
                expected_effect="器件绑定有效封装后 E003 消除",
                precondition="备份工程文件；封装选型须人工确认（尺寸/引脚/极性）",
            )

        elif rule_id == "E005":
            scope_kind = extra.get("scope")
            if scope_kind == "missing_in_pcb":
                guidance = (
                    "原理图器件未出现在 PCB：执行『设计 → 更新/同步到 PCB』导入变更；"
                    "若为位号不一致，先统一两侧位号再同步"
                )
            else:
                guidance = (
                    "PCB 元件在原理图中无对应器件：确认是多余元件（删除）还是位号漂移"
                    "（改回与原理图一致），再重新同步"
                )
            action = _base_action(
                finding,
                action="sync_sch_pcb",
                risk_level="manual",
                params={
                    "component_id": extra.get("component_id"),
                    "designator": loc.get("designator"),
                    "scope": scope_kind,
                    "guidance": guidance,
                },
                expected_effect="原理图与 PCB 位号重新一致后 E005 消除",
                precondition="备份工程文件；同步方向与删改决策须人工确认",
            )

        elif rule_id == "W002":
            action = _base_action(
                finding,
                action="select_lcsc_part",
                risk_level="manual",
                params={
                    "device_title": extra.get("device_title"),
                    "supplier_part": extra.get("supplier_part"),
                    "guidance": (
                        "在立创商城搜索匹配型号并绑定有效 LCSC C 号（Supplier Part），"
                        "或确认该器件不入库（Add into BOM=no）"
                    ),
                },
                expected_effect="器件绑定有效 C 号后 W002 消除，BOM 可直供 SMT 下单",
                precondition="备份工程文件；物料选型须人工确认（库存/价格/封装）",
            )

        elif rule_id == "W003":
            action = _base_action(
                finding,
                action="draw_board_outline",
                risk_level="manual",
                params={
                    "pcb": extra.get("pcb"),
                    "guidance": (
                        "在 PCB 板框层（BOARD_OUTLINE）绘制闭合板框；"
                        "板框确定后重跑体检以启用丝印出板框等检查"
                    ),
                },
                expected_effect="板框绘制完成后 W003 消除，丝印出板框检查恢复可用",
                precondition="备份工程文件；板框尺寸/形状须人工确认（结构/装配约束）",
            )

        else:
            # 未知 / 新增规则兜底（如并行扩充的 E006/W004/W005）：不崩溃、不静默丢弃，
            # 一律降级为 manual 通用审阅动作，交由人工决策。
            action = _base_action(
                finding,
                action="review_finding",
                risk_level="manual",
                params={
                    "rule_id": rule_id,
                    "message": finding.get("message"),
                    "location": dict(loc),
                    "guidance": (
                        f"规则 {rule_id} 暂无自动修复映射：请人工审阅该 finding"
                        f"（{finding.get('message')}）并决定处理方式"
                    ),
                },
                expected_effect="人工处理后该 finding 消除",
                precondition="备份工程文件",
            )

        if action is not None:
            action["action_id"] = f"A{len(actions) + 1:03d}"
            actions.append(action)

    return actions


def _finding_subtype(finding: dict[str, Any]) -> str:
    """稳定子类型：按序取 extra.scope/issue/pin_number/kind/pcb 的第一个非空值，无则 "-"。"""
    extra = finding.get("extra") or {}
    for key in _SUBTYPE_KEYS:
        val = extra.get(key)
        if val is not None and val != "":
            return str(val)
    return "-"


def _finding_object_identity(finding: dict[str, Any]) -> str:
    """对象身份：优先 extra 对象 id；否则 (file, designator, pin_number/num)。

    绝不使用行号与中文 message，保证跨快照 / 行号漂移稳定。
    """
    obj_id = _finding_object_id(finding)
    if obj_id is not None:
        return str(obj_id)
    loc = finding.get("location") or {}
    extra = finding.get("extra") or {}
    file = loc.get("file") or "-"
    des = loc.get("designator") or "-"
    pin = extra.get("pin_number")
    if pin is None or pin == "":
        pin = extra.get("pad_num")
    if pin is None or pin == "":
        pin = loc.get("pin_number")
    pin = "-" if pin is None or pin == "" else str(pin)
    return f"{file}|{des}|{pin}"


def finding_fid(finding: dict[str, Any]) -> str:
    """稳定 finding 身份键 fid = rule_id:subtype:object_identity。

    注意：fid 本身保留原始文件路径大小写（基线快照哈希/信任锚依赖它，不可改动）。
    跨快照匹配请用 finding_match_key / fold_fid_file_case（仅归一文件路径大小写，TD-001）。
    """
    return f"{finding.get('rule_id')}:{_finding_subtype(finding)}:{_finding_object_identity(finding)}"


def fold_fid_file_case(fid: str) -> str:
    """TD-001：仅把 fid 中「文件路径」段大小写归一（小写），用于跨快照匹配。

    客户端保存会把 MCU.esch2→mcu.esch2 / PCB1.epcb2→pcb1.epcb2，文档 UUID 与内容不变，
    但 fid 的文件路径段大小写变化会把同一既有问题误判为新增。此处只归一文件路径段：
      fid = rule_id:subtype:object_identity
      object_identity 为 "file|designator|pin" 时仅小写第一段 file；
      为对象 id（不含 "|"）时原样保留。
    绝不整体 lower()：位号/网名/属性/器件身份可能有真实大小写差异。
    """
    parts = fid.split(":", 2)
    if len(parts) < 3:
        return fid
    rule, subtype, identity = parts
    if "|" in identity:
        segs = identity.split("|")
        segs[0] = segs[0].lower()
        identity = "|".join(segs)
    return f"{rule}:{subtype}:{identity}"


def finding_match_key(finding: dict[str, Any]) -> str:
    """TD-001：跨快照 finding 匹配键（文件路径大小写归一后的 fid）。"""
    return fold_fid_file_case(finding_fid(finding))


def baseline_fid_match_keys(fids: list[str]) -> tuple[set[str], bool]:
    """把基线存储的 fid 列表归一为匹配键集合，并检测大小写归一是否会合并不同文档。

    返回 (match_keys, ambiguous)。ambiguous=True 表示存在仅文件路径大小写不同的两个基线
    fid（Linux 大小写敏感文件系统上可能是两个独立文档）→ 调用方应回退精确匹配，不得合并。
    """
    orig = {f for f in fids if isinstance(f, str)}
    folded = {fold_fid_file_case(f) for f in orig}
    return folded, len(folded) < len(orig)


def _finding_key(finding: dict[str, Any]) -> tuple[str, str, str]:
    """兼容旧身份键（内部已改用 finding_fid，此函数仅为向后兼容保留）。"""
    loc = finding.get("location") or {}
    obj_id = _finding_object_id(finding)
    if obj_id is None:
        obj_id = f"{loc.get('file')}:{loc.get('line')}"
    return (str(finding.get("rule_id")), loc.get("designator") or "", str(obj_id))


def _in_scope(finding: dict[str, Any], scope: dict[str, Any]) -> bool:
    """scope 过滤。match_mode="any"（默认，旧兼容）：命中 rule_ids 或 designators 任一即在范围内（并集）；
    match_mode="all"：须同时满足已给出的 rule_ids 与 designators 条件（交集，空条件视为不限）。
    两者皆空=不限。注意默认并集语义：{rule_ids:[E005],designators:[R1]} 会匹配所有 E005 或 R1，
    而非「仅 R1 的 E005」；需交集请显式 match_mode="all"。
    """
    rule_ids = scope.get("rule_ids") or []
    designators = scope.get("designators") or []
    if not rule_ids and not designators:
        return True
    loc = finding.get("location") or {}
    rule_hit = finding.get("rule_id") in rule_ids
    des_hit = loc.get("designator") in designators
    if (scope.get("match_mode") or "any") == "all":
        return (not rule_ids or rule_hit) and (not designators or des_hit)
    return rule_hit or des_hit


# ---------------------------------------------------------------------------
# 目标化修复验收：scope 目标存在性 / 匹配情况 / 进展结构化分析（RC2 P0-1）
# ---------------------------------------------------------------------------


def _known_rule_ids() -> frozenset[str]:
    """规则引擎已实现的规则 id 全集（来自默认配置，含默认关闭的 W005）。"""
    from .rules_config import DEFAULT_RULES_CONFIG

    return frozenset(
        str(rc.get("id"))
        for rc in DEFAULT_RULES_CONFIG.get("rules", {}).values()
        if isinstance(rc, dict) and rc.get("id")
    )


def _designators_in_ir(ir: dict[str, Any] | None) -> set[str]:
    """IR 中真实存在的位号集合（原理图/PCB 器件 + 焊盘归属位号）。"""
    if not ir:
        return set()
    des: set[str] = set()
    for comp in ir.get("schematics", {}).get("components", []):
        d = comp.get("designator")
        if isinstance(d, str) and d.strip():
            des.add(d.strip())
    for comp in ir.get("pcb", {}).get("components", []):
        d = comp.get("designator")
        if isinstance(d, str) and d.strip():
            des.add(d.strip())
    for pad in ir.get("pcb", {}).get("pads", []):
        d = pad.get("component_designator")
        if isinstance(d, str) and d.strip():
            des.add(d.strip())
    return des


def _rule_execution_by_id(report: dict[str, Any]) -> dict[str, str]:
    """从报告 coverage.rules 提取 rule_id → 执行状态（executed/na/disabled）。缺 coverage 返回空。"""
    rules = (report.get("coverage") or {}).get("rules") or {}
    out: dict[str, str] = {}
    for r in rules.values():
        if isinstance(r, dict) and r.get("rule_id"):
            out[str(r["rule_id"])] = str(r.get("status") or "unknown")
    return out


def _rule_id_to_key() -> dict[str, str]:
    """rule_id → 配置键（用于无 coverage 时按 context.enabled_rules 推断启用状态）。"""
    from .rules_config import DEFAULT_RULES_CONFIG

    return {
        str(rc.get("id")): key
        for key, rc in DEFAULT_RULES_CONFIG.get("rules", {}).items()
        if isinstance(rc, dict) and rc.get("id")
    }


def _target_execution_status(
    rid: str,
    exec_map: dict[str, str],
    context: dict[str, Any] | None,
    id_to_key: dict[str, str],
) -> str:
    """目标规则执行状态：优先 coverage；无 coverage 时按 context.enabled_rules 推断 disabled/executed。"""
    if rid in exec_map:
        return exec_map[rid]
    if context and context.get("enabled_rules") is not None:
        key = id_to_key.get(rid)
        if key is not None:
            return "executed" if key in set(context.get("enabled_rules") or []) else "disabled"
    return "unknown"


def _analyze_scope(
    scope: dict[str, Any] | None,
    before_findings: list[dict[str, Any]],
    after_findings: list[dict[str, Any]],
    before_ir: dict[str, Any] | None,
    after_ir: dict[str, Any] | None,
) -> dict[str, Any]:
    """结构化 scope 分析：区分普通比较与目标化验收，逐目标给出存在性/修改前匹配/进展。

    核心不变量：**指定目标不存在（位号非真实对象、规则未实现）→ all_targets_found=False**，
    调用方据此判 FAIL，绝不把空命中解释为目标修复成功。
    空 scope（无 rule_ids/designators）等价普通比较（mode=comparison），保持旧兼容。
    """
    rule_ids = list((scope or {}).get("rule_ids") or [])
    designators = list((scope or {}).get("designators") or [])
    has_targets = bool(rule_ids or designators)
    mode = "targeted_acceptance" if has_targets else "comparison"

    known_rules = _known_rule_ids()
    b_des_ir = _designators_in_ir(before_ir)
    b_des_find = {(f.get("location") or {}).get("designator") for f in before_findings}
    a_des_find = {(f.get("location") or {}).get("designator") for f in after_findings}
    b_rule_find = {f.get("rule_id") for f in before_findings}
    a_rule_find = {f.get("rule_id") for f in after_findings}

    targets: list[dict[str, Any]] = []
    missing: list[dict[str, str]] = []

    def _status(b: int, a: int, exists: bool) -> str:
        if not exists:
            return "not_found"
        if b > 0 and a == 0:
            return "resolved"
        if a > 0:
            return "unresolved"
        return "no_original_violation"

    for d in designators:
        if before_ir is not None:
            exists = d in b_des_ir or d in b_des_find
        else:
            # findings_only：无 IR 时以 findings 出现为存在证据（保守，避免空命中冒充成功）。
            exists = d in b_des_find or d in a_des_find
        b = sum(1 for f in before_findings if (f.get("location") or {}).get("designator") == d)
        a = sum(1 for f in after_findings if (f.get("location") or {}).get("designator") == d)
        targets.append({
            "kind": "designator", "value": d, "exists_in_before": exists,
            "before_findings": b, "after_findings": a, "resolved": max(0, b - a),
            "status": _status(b, a, exists),
        })
        if not exists:
            missing.append({"kind": "designator", "value": d})

    for r in rule_ids:
        known = r in known_rules or r in b_rule_find or r in a_rule_find
        b = sum(1 for f in before_findings if f.get("rule_id") == r)
        a = sum(1 for f in after_findings if f.get("rule_id") == r)
        targets.append({
            "kind": "rule_id", "value": r, "exists_in_before": known, "known_rule": known,
            "before_findings": b, "after_findings": a, "resolved": max(0, b - a),
            "status": "unknown_rule" if not known else _status(b, a, True),
        })
        if not known:
            missing.append({"kind": "rule_id", "value": r})

    if has_targets:
        b_scope = Counter(finding_match_key(f) for f in before_findings if _in_scope(f, scope or {}))
        a_scope = Counter(finding_match_key(f) for f in after_findings if _in_scope(f, scope or {}))
    else:
        b_scope = Counter(finding_match_key(f) for f in before_findings)
        a_scope = Counter(finding_match_key(f) for f in after_findings)
    before_matched = sum(b_scope.values())
    after_matched = sum(a_scope.values())
    resolved_in_scope = sum(max(0, n - a_scope.get(k, 0)) for k, n in b_scope.items())
    remaining_in_scope = sum(min(n, a_scope.get(k, 0)) for k, n in b_scope.items())
    new_in_scope = sum(max(0, n - b_scope.get(k, 0)) for k, n in a_scope.items())

    return {
        "mode": mode,
        "match_mode": (scope or {}).get("match_mode") or "any",
        "requested": {"rule_ids": rule_ids, "designators": designators, "match_mode": (scope or {}).get("match_mode") or "any"},
        "targets": targets,
        "all_targets_found": not missing,
        "missing_targets": missing,
        "before_matched": before_matched,
        "after_matched": after_matched,
        "resolved_in_scope": resolved_in_scope,
        "remaining_in_scope": remaining_in_scope,
        "new_in_scope": new_in_scope,
    }


# ---------------------------------------------------------------------------
# 语义 Diff
# ---------------------------------------------------------------------------


def _norm_angle(val: Any) -> float:
    """角度归一化到 [0,360)；None 视为 0。"""
    try:
        v = float(val or 0)
    except (TypeError, ValueError):
        v = 0.0
    return v % 360.0


def _normalize_plain_text(value: Any) -> Any:
    """空值/空白统一为 None；普通文本仅去首尾空白，保留大小写与内部内容。"""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def _canonical_electrical(value: Any) -> Any:
    """把可解释的电气标称值规范成 dimension + Decimal 值，供语义等价比较。

    仅用于比较/守护指纹；changes 中仍保留原始 before/after 文本。无法解释的值
    退化为文本（未知单位不会被当作无量纲通过）。
    """
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    parsed = parse_electrical(value)
    decimal_value = parsed.get("value")
    if not parsed.get("error") and decimal_value is not None and decimal_value.is_finite():
        canonical = "0" if decimal_value == 0 else str(decimal_value.normalize())
        return ("electrical", parsed["dimension"], canonical)
    return ("text", _normalize_plain_text(value))


def _canonical_attr_mapping(mapping: Any) -> dict[str, Any]:
    """规范化属性映射：键序无关、空占位（None/""/空白/空容器）不参与语义比较。"""
    if not isinstance(mapping, dict):
        return {}
    result: dict[str, Any] = {}
    for key in sorted(mapping, key=lambda k: str(k)):
        canonical = _canonical_attr_value(str(key), mapping[key])
        if canonical is not None:
            result[str(key)] = canonical
    return result


def _canonical_generic(value: Any) -> Any:
    if isinstance(value, dict):
        normalized = _canonical_attr_mapping(value)
        return normalized or None
    if isinstance(value, (list, tuple)):
        normalized_list = [_canonical_generic(item) for item in value]
        return normalized_list or None
    if isinstance(value, str):
        return _normalize_plain_text(value)
    return value


def _canonical_attr_value(key: str, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        key_l = key.strip().lower()
        if key_l == "value":
            return _canonical_electrical(text)
        # DeviceName/FootprintName 等是内嵌 JSON 文本：仅改变 JSON 键序/空白不算语义变化。
        if key_l in ("devicename", "footprintname", "symbolname") and text[:1] in "[{":
            try:
                parsed = json.loads(text)
            except (TypeError, ValueError):
                return text
            if isinstance(parsed, (dict, list)):
                return _canonical_generic(parsed)
        return text
    if isinstance(value, dict):
        normalized = _canonical_attr_mapping(value)
        return normalized or None
    if isinstance(value, (list, tuple)):
        normalized_list = [_canonical_generic(item) for item in value]
        return normalized_list or None
    return value


def _normalize_semantic_field(field: str, value: Any) -> Any:
    if field in _ATTR_MAP_FIELDS:
        return _canonical_attr_mapping(value)
    if field in _ELECTRICAL_VALUE_FIELDS:
        return _canonical_electrical(value)
    if field in _SEMANTIC_TEXT_FIELDS:
        return _normalize_plain_text(value)
    if field in _EFFECTIVE_IDENTITY_FIELDS:
        identity = value if isinstance(value, dict) else {}
        return {
            "value": _canonical_electrical(identity.get("value")),
            "manufacturer_part": _normalize_plain_text(identity.get("manufacturer_part")),
            "supplier_part": _normalize_plain_text(identity.get("supplier_part")),
        }
    return value


def _attr_changed_keys(before: Any, after: Any) -> set[str]:
    b = _canonical_attr_mapping(before)
    a = _canonical_attr_mapping(after)
    return {key for key in set(b) | set(a) if b.get(key) != a.get(key)}


def _project_components(items: Any, devices: Any) -> list[dict[str, Any]]:
    """附加由实例/内嵌/器件库统一解析出的有效采购身份（不改动调用方 IR）。"""
    projected: list[dict[str, Any]] = []
    device_map = devices if isinstance(devices, dict) else {}
    for item in items or []:
        if not isinstance(item, dict):
            continue
        copy_item = dict(item)
        try:
            identity = resolve_component_identity(item, device_map)
            copy_item["effective_identity"] = identity.get("effective_identity") or {}
        except (AttributeError, TypeError, ValueError):
            copy_item["effective_identity"] = {}
        projected.append(copy_item)
    return projected


def _field_differ(field: str, before: Any, after: Any) -> bool:
    """按字段类型选择容差比较：线性 mm / 角度 / 其余精确比较。"""
    if field in _MM_FIELDS:
        try:
            b = float(before or 0)
            a = float(after or 0)
        except (TypeError, ValueError):
            return before != after
        return abs(a - b) > GEOM_TOL_MM
    if field in _ANGLE_FIELDS:
        diff = abs(_norm_angle(before) - _norm_angle(after))
        diff = min(diff, 360.0 - diff)
        return diff > ANGLE_TOL_DEG
    if field in _PROJECTED_COMPONENT_FIELDS:
        return _normalize_semantic_field(field, before) != _normalize_semantic_field(field, after)
    return before != after


def _outline_number(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        number = float(value)
        return 0.0 if number == 0 else number
    return value


def _outline_path_signature(path: Any) -> Any:
    """曲线/未知轮廓无离散顶点时，用规范化原始 path 保留命令与全部控制点。"""
    if not isinstance(path, (list, tuple)):
        return _canonical_generic(path)
    result = []
    for token in path:
        if isinstance(token, str):
            result.append(token.upper())
        elif isinstance(token, (int, float)) and not isinstance(token, bool):
            result.append(_outline_number(token))
        else:
            result.append(_canonical_generic(token))
    return result


def _outline_geometry_signature(outline: dict[str, Any]) -> dict[str, Any]:
    """单个板框/片段完整几何：类型、命令、闭合状态、全部顶点（含重复点/段序）。"""
    geometry = outline.get("geometry")
    if not isinstance(geometry, dict):
        path = outline.get("path")
        if path is not None:
            from .project_parser import _outline_path_geometry

            geometry = _outline_path_geometry(path)
        else:
            # 兼容只提供 bbox 的最小合成 IR；完整解析 IR 始终走上方的 geometry。
            try:
                x1 = float(outline.get("min_x_mm") or 0)
                y1 = float(outline.get("min_y_mm") or 0)
                x2 = float(outline.get("max_x_mm") or 0)
                y2 = float(outline.get("max_y_mm") or 0)
            except (TypeError, ValueError):
                geometry = {"kind": "unknown", "points_mm": [], "closed": False, "commands": []}
            else:
                geometry = {
                    "kind": "bbox_rectangle",
                    "points_mm": [[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
                    "closed": True,
                    "commands": [],
                }
    kind = str(geometry.get("kind") or "unknown")
    commands = [str(token).upper() for token in (geometry.get("commands") or []) if isinstance(token, str)]
    points: list[Any] = []
    raw_points = geometry.get("points_mm")
    if isinstance(raw_points, (list, tuple)):
        for point in raw_points:
            if isinstance(point, (list, tuple)):
                points.append([_outline_number(coord) for coord in point])
            else:
                points.append(_outline_number(point))
    signature: dict[str, Any] = {
        "kind": kind,
        "closed": bool(geometry.get("closed")),
        "commands": commands,
        "points_mm": points,
    }
    # 原始 path 一并保留（含曲线控制点及未被 geometry 暴露的编码差异）；对线性轮廓
    # 作数值容差比较，因此仅数字写法（0 vs 0.0）不同的等价路径不会误报。
    path = outline.get("path")
    if path is None and isinstance(geometry.get("path"), (list, tuple)):
        path = geometry.get("path")
    if path is not None:
        signature["path"] = _outline_path_signature(path)
    return signature


def _outline_signature(ir: dict[str, Any]) -> list[dict[str, Any]]:
    """板框集合签名：逐板框保留全部片段，不按 bbox 坍缩、不丢顶点顺序/段/闭合。"""
    result: list[dict[str, Any]] = []
    outlines = ir.get("pcb", {}).get("board_outlines", []) or []
    for outline in outlines:
        if not isinstance(outline, dict):
            continue
        raw_fragments = outline.get("fragments")
        fragments: list[dict[str, Any]] = []
        if isinstance(raw_fragments, list) and raw_fragments:
            for idx, fragment in enumerate(raw_fragments):
                if not isinstance(fragment, dict):
                    continue
                fid = str(fragment.get("id")) if fragment.get("id") is not None else f"@index:{idx}"
                fragments.append({"id": fid, "geometry": _outline_geometry_signature(fragment)})
            fragments.sort(key=lambda item: item["id"])
        else:
            fragments.append({"id": None, "geometry": _outline_geometry_signature(outline)})
        oid = str(outline.get("id")) if outline.get("id") is not None else ""
        result.append({"id": oid, "fragments": fragments})
    # 多板框顺序不是语义；按稳定身份排序，同 id/无 id 时保持原始顺序。
    result.sort(key=lambda item: item["id"])
    return result


def _outline_geometry_equal(before: dict[str, Any], after: dict[str, Any]) -> bool:
    """按 GEOM_TOL_MM 比较完整板块几何（顶点坐标、命令、闭合、片段数/身份）。"""
    if before.get("kind") != after.get("kind"):
        return False
    if bool(before.get("closed")) != bool(after.get("closed")):
        return False
    if list(before.get("commands") or []) != list(after.get("commands") or []):
        return False
    b_points, a_points = before.get("points_mm") or [], after.get("points_mm") or []
    if len(b_points) != len(a_points):
        return False
    eps = 1e-12
    for bp, ap in zip(b_points, a_points):
        if isinstance(bp, (list, tuple)) and isinstance(ap, (list, tuple)):
            if len(bp) != len(ap):
                return False
            if len(bp) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in bp + ap):
                if math.hypot(float(bp[0]) - float(ap[0]), float(bp[1]) - float(ap[1])) > GEOM_TOL_MM + eps:
                    return False
            else:
                for bv, av in zip(bp, ap):
                    if isinstance(bv, (int, float)) and not isinstance(bv, bool) and isinstance(av, (int, float)) and not isinstance(av, bool):
                        if abs(float(bv) - float(av)) > GEOM_TOL_MM + eps:
                            return False
                    elif bv != av:
                        return False
        elif isinstance(bp, (int, float)) and not isinstance(bp, bool) and isinstance(ap, (int, float)) and not isinstance(ap, bool):
            if abs(float(bp) - float(ap)) > GEOM_TOL_MM + eps:
                return False
        elif bp != ap:
            return False
    if "path" in before or "path" in after:
        b_path, a_path = before.get("path") or [], after.get("path") or []
        if len(b_path) != len(a_path):
            return False
        for bv, av in zip(b_path, a_path):
            if isinstance(bv, (int, float)) and not isinstance(bv, bool) and isinstance(av, (int, float)) and not isinstance(av, bool):
                if abs(float(bv) - float(av)) > GEOM_TOL_MM + eps:
                    return False
            elif bv != av:
                return False
    return True


def _outlines_equal(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> bool:
    if len(before) != len(after):
        return False
    for bo, ao in zip(before, after):
        if bo.get("id") != ao.get("id"):
            return False
        bf, af = bo.get("fragments") or [], ao.get("fragments") or []
        if len(bf) != len(af):
            return False
        for bfr, afr in zip(bf, af):
            if bfr.get("id") != afr.get("id"):
                return False
            if not _outline_geometry_equal(bfr.get("geometry") or {}, afr.get("geometry") or {}):
                return False
    return True


def _index_by_id(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(it.get("id")): it for it in items if it.get("id") is not None}


def _object_label(category: str, obj: dict[str, Any]) -> Any:
    """deleted/added 条目中便于人读的身份标签（位号 / 标题 / 网络）。"""
    if category == "components":
        return obj.get("designator")
    if category == "pads":
        return obj.get("component_designator") or obj.get("num")
    if category == "documents":
        return obj.get("title")
    if category in ("tracks", "silkscreens"):
        return obj.get("net_name") or obj.get("text")
    return None


def _diff_collection(
    category: str,
    before_items: list[dict[str, Any]],
    after_items: list[dict[str, Any]],
    fields: tuple[str, ...],
    changes: list[dict[str, Any]],
    deleted: list[dict[str, Any]],
    added: list[dict[str, Any]],
) -> None:
    """对一组带 id 对象做增删 + 字段级 Diff，结果追加到 changes/deleted/added。"""
    before_by_id = _index_by_id(before_items)
    after_by_id = _index_by_id(after_items)
    for oid, b in before_by_id.items():
        a = after_by_id.get(oid)
        if a is None:
            deleted.append({"category": category, "object_id": oid, "designator": _object_label(category, b)})
            continue
        for field in fields:
            bv, av = b.get(field), a.get(field)
            if _field_differ(field, bv, av):
                changes.append(
                    {"category": category, "object_id": oid, "field": field, "before": bv, "after": av}
                )
    for oid, a in after_by_id.items():
        if oid not in before_by_id:
            added.append({"category": category, "object_id": oid, "designator": _object_label(category, a)})


def _net_fingerprints(ir: dict[str, Any]) -> tuple[list[tuple[str, str]], list[tuple[str, ...]]]:
    """PCB 焊盘→网络映射指纹 + 按网络连通分区指纹（pad id 集合，兼容自动改名）。"""
    pads = ir.get("pcb", {}).get("pads", [])
    mapping = sorted((str(p.get("id")), str(p.get("net_name") or "")) for p in pads)
    groups: dict[str, list[str]] = {}
    for p in pads:
        net = p.get("net_name")
        if isinstance(net, str) and net.strip():
            groups.setdefault(net.strip(), []).append(str(p.get("id")))
    partition = sorted(tuple(sorted(ids)) for ids in groups.values())
    return mapping, partition


def _validate_allowed_changes(allowed_changes: Any) -> dict[str, set[str]]:
    """校验并归一白名单为 {object_id: set(fields)}；fields 可含字段名 / add / delete / *。"""
    if allowed_changes is None:
        return {}
    if not isinstance(allowed_changes, list):
        raise ValueError("allowed_changes 必须是对象数组")
    result: dict[str, set[str]] = {}
    for entry in allowed_changes:
        if not isinstance(entry, dict):
            raise ValueError("allowed_changes 每项必须是对象 {object_id, fields}")
        oid = entry.get("object_id")
        fields = entry.get("fields")
        if not isinstance(oid, str) or not oid:
            raise ValueError("allowed_changes.object_id 必须是非空字符串")
        if not isinstance(fields, list) or not all(isinstance(f, str) for f in fields):
            raise ValueError("allowed_changes.fields 必须是字符串数组")
        result.setdefault(oid, set()).update(fields)
    return result


def _field_change_allowed(change: dict[str, Any], allowed: set[str]) -> bool:
    """字段白名单；属性容器支持 `attrs.Value` / `embedded_attrs.X` 这类嵌套键白名单。"""
    field = str(change.get("field") or "")
    if field in allowed or "*" in allowed:
        return True
    if change.get("category") in ("components", "component") and field in ("attrs", "embedded_attrs"):
        prefix = field + "."
        nested = {item[len(prefix):] for item in allowed if isinstance(item, str) and item.startswith(prefix)}
        if nested:
            changed = _attr_changed_keys(change.get("before"), change.get("after"))
            return bool(changed) and changed <= nested
    return False


def semantic_diff(
    before_ir: dict[str, Any],
    after_ir: dict[str, Any],
    allowed_changes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """工程语义 Diff：逐类别列出对象增删与字段变化，并给出网络拓扑一致性与白名单外变化。

    类别：components / pads / net_topology / tracks / silkscreens / outlines / documents。
    容差：坐标 / 宽度 / 孔径 / 板框顶点 0.001mm，角度 0.001°（归一化），拓扑 / ID 0 容差。
    v2 语义投影：器件比较 name/value(电气单位归一)/manufacturer_part/supplier_part/
    attrs/embedded_attrs（键序、空占位、内嵌 JSON 归一）及由实例/内嵌/器件库统一解析的
    effective_identity；板框比较完整 geometry（顶点/命令/闭合/片段），不再只比 bbox。
    白名单 allowed_changes=[{object_id, fields:[...]}]：fields 内字段变化不算 unexpected；
    fields 含 "add"/"delete" 才允许该对象增删；"*" 通配字段但不含增删。
    任何对象增删、网络拓扑（连通分区）变化一律 unexpected，除非白名单显式允许。
    纯网络改名（连通分区不变）会列出 net_name 变化但不计入 unexpected（兼容自动改名）。
    """
    whitelist = _validate_allowed_changes(allowed_changes)
    changes: list[dict[str, Any]] = []
    deleted: list[dict[str, Any]] = []
    added: list[dict[str, Any]] = []

    b_pcb = before_ir.get("pcb", {})
    a_pcb = after_ir.get("pcb", {})
    b_sch = before_ir.get("schematics", {})
    a_sch = after_ir.get("schematics", {})

    b_devices = before_ir.get("devices", {})
    a_devices = after_ir.get("devices", {})
    _diff_collection("components", _project_components(b_pcb.get("components", []), b_devices),
                     _project_components(a_pcb.get("components", []), a_devices),
                     _COMPONENT_PCB_FIELDS, changes, deleted, added)
    _diff_collection("components", _project_components(b_sch.get("components", []), b_devices),
                     _project_components(a_sch.get("components", []), a_devices),
                     _COMPONENT_SCH_FIELDS, changes, deleted, added)
    _diff_collection("pads", b_pcb.get("pads", []), a_pcb.get("pads", []),
                     _PAD_FIELDS, changes, deleted, added)
    _diff_collection("tracks", b_pcb.get("tracks", []), a_pcb.get("tracks", []),
                     _TRACK_FIELDS, changes, deleted, added)
    _diff_collection("silkscreens", b_pcb.get("silkscreens", []), a_pcb.get("silkscreens", []),
                     _SILK_FIELDS, changes, deleted, added)
    _diff_collection("documents", b_pcb.get("documents", []), a_pcb.get("documents", []),
                     (), changes, deleted, added)
    _diff_collection("documents", b_sch.get("pages", []), a_sch.get("pages", []),
                     (), changes, deleted, added)

    # 板框：完整几何比较（类型/全部顶点/段序/闭合/命令/片段），沿用 GEOM_TOL_MM；
    # 不再以外接矩形相同冒充轮廓等价（bbox 不变但凹多边形/移动单个顶点必须可见）。
    b_outlines, a_outlines = _outline_signature(before_ir), _outline_signature(after_ir)
    if not _outlines_equal(b_outlines, a_outlines):
        changes.append(
            {"category": "outlines", "object_id": "board_outlines", "field": "geometry",
             "before": b_outlines, "after": a_outlines}
        )

    # 网络拓扑：映射指纹 + 连通分区指纹。
    b_map, b_part = _net_fingerprints(before_ir)
    a_map, a_part = _net_fingerprints(after_ir)
    net_topology_equal = b_part == a_part
    rename_only = (b_map != a_map) and net_topology_equal
    b_net_by_pad = dict(b_map)
    a_net_by_pad = dict(a_map)
    for pad_id in sorted(set(b_net_by_pad) & set(a_net_by_pad)):
        bn, an = b_net_by_pad[pad_id], a_net_by_pad[pad_id]
        if bn != an:
            changes.append(
                {"category": "net_topology", "object_id": pad_id, "field": "net_name",
                 "before": bn or None, "after": an or None, "rename_only": rename_only}
            )

    # unexpected：白名单外的字段变化 + 未显式允许的增删 + 非纯改名的拓扑变化。
    unexpected: list[dict[str, Any]] = []
    for ch in changes:
        oid = ch["object_id"]
        allowed = whitelist.get(oid, set())
        if _field_change_allowed(ch, allowed):
            continue
        if ch["category"] == "net_topology" and ch.get("rename_only"):
            continue  # 纯网络改名：连通分区不变，兼容自动改名
        unexpected.append(ch)
    for obj in deleted:
        allowed = whitelist.get(obj["object_id"], set())
        if "delete" not in allowed:
            unexpected.append(
                {"category": obj["category"], "object_id": obj["object_id"], "field": "delete",
                 "before": obj.get("designator"), "after": None}
            )
    for obj in added:
        allowed = whitelist.get(obj["object_id"], set())
        if "add" not in allowed:
            unexpected.append(
                {"category": obj["category"], "object_id": obj["object_id"], "field": "add",
                 "before": None, "after": obj.get("designator")}
            )

    return {
        "projection_version": SEMANTIC_PROJECTION_VERSION,
        "changes": changes,
        "deleted_objects": deleted,
        "added_objects": added,
        "net_topology_equal": net_topology_equal,
        "unexpected_changes": unexpected,
    }


# ---------------------------------------------------------------------------
# 修复意图豁免：已消除 finding 的修复目标对象的「预期内」字段变化不算 unexpected。
# ---------------------------------------------------------------------------


def _fix_intent_exemptions(
    resolved: list[dict[str, Any]],
    before_ir: dict[str, Any],
    after_ir: dict[str, Any],
) -> dict[tuple[str, str], dict[str, Any]]:
    """由已消除 finding 推导修复目标对象的豁免字段（仅几何/位号等修复动作会改的字段）。

    - W001：目标为丝印对象，豁免 x/y；bbox 仅在与锚点平移一致时豁免（防借平移改字号/角度）。
    - E004：目标为走线，豁免 width_mm。
    - E002：目标为器件，豁免 designator。
    其余规则（电气意图/增删）不自动豁免，须显式白名单。
    """
    exemptions: dict[tuple[str, str], dict[str, Any]] = {}
    before_silks = before_ir.get("pcb", {}).get("silkscreens", [])
    after_silks = _index_by_id(after_ir.get("pcb", {}).get("silkscreens", []))
    for finding in resolved:
        rule_id = finding.get("rule_id")
        extra = finding.get("extra") or {}
        if rule_id == "W001":
            silk = _silk_for_finding(finding, before_silks)
            if silk is None:
                continue
            oid = str(silk.get("id"))
            entry = exemptions.setdefault(("silkscreens", oid), {"fields": {"x_mm", "y_mm"}})
            a_silk = after_silks.get(oid)
            if a_silk is not None:
                dx = float(a_silk.get("x_mm") or 0) - float(silk.get("x_mm") or 0)
                dy = float(a_silk.get("y_mm") or 0) - float(silk.get("y_mm") or 0)
                entry["translation"] = (dx, dy)
        elif rule_id == "E004":
            tid = extra.get("track_id")
            if tid is not None:
                exemptions.setdefault(("tracks", str(tid)), {"fields": {"width_mm"}})
        elif rule_id == "E002":
            cid = extra.get("component_id")
            if cid is not None:
                exemptions.setdefault(("components", str(cid)), {"fields": {"designator"}})
    return exemptions


def _is_exempt(change: dict[str, Any], exemptions: dict[tuple[str, str], dict[str, Any]]) -> bool:
    """判断某 unexpected 变化是否属于已消除 finding 的预期修复动作。"""
    key = (change.get("category"), str(change.get("object_id")))
    entry = exemptions.get(key)
    if entry is None:
        return False
    field = change.get("field")
    if field in entry.get("fields", set()):
        return True
    # E002 的真实位号赋值会同时更新实例 ATTR Designator（attrs["Designator"]）。
    # 仅当 attrs 的语义差异确实只有 Designator 时豁免；同一次改值/改型号/改其他属性仍拦截。
    if field == "attrs" and "designator" in entry.get("fields", set()):
        return _attr_changed_keys(change.get("before"), change.get("after")) <= {"Designator"}
    if field in _SILK_BBOX_FIELDS and "translation" in entry:
        dx, dy = entry["translation"]
        expected = dx if field in ("min_x_mm", "max_x_mm") else dy
        try:
            delta = float(change.get("after") or 0) - float(change.get("before") or 0)
        except (TypeError, ValueError):
            return False
        return abs(delta - expected) <= GEOM_TOL_MM
    return False


# ---------------------------------------------------------------------------
# verify_fix：finding 多集差 + 语义 Diff + 上下文一致性 + 覆盖度回归 → verdict
# ---------------------------------------------------------------------------


def _context_equal(context_before: dict[str, Any] | None, context_after: dict[str, Any] | None) -> bool | None:
    """两侧验证上下文是否一致（config_sha256 与 enabled_rules 集）；缺上下文返回 None。"""
    if not context_before or not context_after:
        return None
    return (
        context_before.get("config_sha256") == context_after.get("config_sha256")
        and set(context_before.get("enabled_rules") or []) == set(context_after.get("enabled_rules") or [])
    )


def _coverage_regression(context_before: dict[str, Any] | None, context_after: dict[str, Any] | None) -> bool:
    """after 的 documents_parsed / rules_executed 少于 before → True；缺失容忍为 False。"""
    if not context_before or not context_after:
        return False
    for key in ("documents_parsed", "rules_executed"):
        b, a = context_before.get(key), context_after.get(key)
        if isinstance(b, (int, float)) and isinstance(a, (int, float)) and a < b:
            return True
    return False


def verify_fix(
    before_ir_report: dict[str, Any],
    after_ir_report: dict[str, Any],
    scope: dict[str, Any] | None = None,
    *,
    before_ir: dict[str, Any] | None = None,
    after_ir: dict[str, Any] | None = None,
    allowed_changes: list[dict[str, Any]] | None = None,
    context_before: dict[str, Any] | None = None,
    context_after: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """修复验收：在 finding 多集差之上叠加工程语义 Diff，输出四态 verdict。

    兼容旧字段 resolved/remaining/new/zeroed/scoped_zeroed（身份键升级为 finding_fid）。
    给定 before_ir/after_ir 才做语义 Diff（MCP 工具总是给）；缺 IR 时 completeness="findings_only"，
    verdict 仅基于 findings（若此时仍提供 allowed_changes 表明确需语义验证，则 INCONCLUSIVE）。

    RC2 目标化验收语义（新增 mode/scope_analysis/no_op/progress/verdict_reason 结构化字段）：
    - scope=None 或空 scope → mode="comparison"（普通工程比较，scoped_zeroed=zeroed，旧兼容）。
    - scope 含真实目标 → mode="targeted_acceptance"（明确目标的修复验收）。
      **指定目标不存在（位号非真实对象 / 规则未实现）→ all_targets_found=False → FAIL
      （verdict_reason=scope_target_not_found），绝不把空命中解释为目标修复成功。**
      scope_analysis 逐目标给出 exists_in_before / before_findings / resolved / status，
      并汇总 before_matched / resolved_in_scope / target_satisfied；no_op 标识前后实质未变。
    - 覆盖范围不足（coverage_status=MINIMAL 或目标位号落在板级关联不明集合）→ INCONCLUSIVE。

    verdict：
    - FAIL：unexpected_changes 非空 / new 非空 / 上下文不等 / 覆盖度回归 / 网络拓扑不等（未白名单）
      / 目标化验收中指定目标不存在 / 声称修复范围内仍有问题（scoped_zeroed=False）。
    - PASS：归零且无上述问题、无 remaining。
    - PASS_WITH_REMAINING：remaining 非空但无上述问题。
    - INCONCLUSIVE：缺 IR 且调用方声明需要语义验证 / 覆盖范围不足致目标无法验证。
    - INCONCLUSIVE（原理图保护）：未建模的原理图电气记录发生无法归因/白名单覆盖的变化。
    """
    if scope is not None:
        if not isinstance(scope, dict):
            raise ValueError("scope 必须是 JSON 对象")
        for key in ("rule_ids", "designators"):
            val = scope.get(key)
            if val is not None and (not isinstance(val, list) or not all(isinstance(v, str) for v in val)):
                raise ValueError(f"scope.{key} 必须是字符串数组")
        mm = scope.get("match_mode")
        if mm is not None and mm not in ("any", "all"):
            raise ValueError("scope.match_mode 必须是 'any'（并集，默认）或 'all'（交集）")
        # 位号/规则 id 空白归一（与 _designators_in_ir 的 strip 对齐，避免合法目标因空白误判 not_found）。
        scope = dict(scope)
        for key in ("rule_ids", "designators"):
            if isinstance(scope.get(key), list):
                scope[key] = [v.strip() for v in scope[key] if isinstance(v, str)]

    before_findings = before_ir_report.get("findings", [])
    after_findings = after_ir_report.get("findings", [])
    # TD-001：跨快照匹配用文件路径大小写归一后的匹配键（fid 本身保留原始路径，不改基线哈希）。
    before_counts = Counter(finding_match_key(f) for f in before_findings)
    after_counts = Counter(finding_match_key(f) for f in after_findings)

    resolved_quota = {k: max(0, n - after_counts.get(k, 0)) for k, n in before_counts.items()}
    remaining_quota = {k: min(n, after_counts.get(k, 0)) for k, n in before_counts.items()}
    new_quota = {k: max(0, n - before_counts.get(k, 0)) for k, n in after_counts.items()}

    resolved: list[dict[str, Any]] = []
    for finding in before_findings:
        key = finding_match_key(finding)
        if resolved_quota.get(key, 0) > 0:
            resolved.append(finding)
            resolved_quota[key] -= 1

    remaining: list[dict[str, Any]] = []
    new: list[dict[str, Any]] = []
    for finding in after_findings:
        key = finding_match_key(finding)
        if remaining_quota.get(key, 0) > 0:
            remaining.append(finding)
            remaining_quota[key] -= 1
        elif new_quota.get(key, 0) > 0:
            new.append(finding)
            new_quota[key] -= 1

    after_summary = after_ir_report.get("summary", {})
    zeroed = after_summary.get("error", 0) == 0 and after_summary.get("warning", 0) == 0
    if scope is None:
        scoped_zeroed = zeroed
    else:
        scoped_zeroed = not any(
            f.get("severity") in ("error", "warning") and _in_scope(f, scope) for f in after_findings
        )

    has_ir = before_ir is not None and after_ir is not None
    semantic_changes: list[dict[str, Any]] = []
    unexpected: list[dict[str, Any]] = []
    deleted_objects: list[dict[str, Any]] = []
    added_objects: list[dict[str, Any]] = []
    net_topology_equal: bool | None = None
    if has_ir:
        diff = semantic_diff(before_ir, after_ir, allowed_changes)
        semantic_changes = diff["changes"]
        deleted_objects = diff["deleted_objects"]
        added_objects = diff["added_objects"]
        net_topology_equal = diff["net_topology_equal"]
        exemptions = _fix_intent_exemptions(resolved, before_ir, after_ir)
        unexpected = [ch for ch in diff["unexpected_changes"] if not _is_exempt(ch, exemptions)]

    context_equal = _context_equal(context_before, context_after)
    coverage_regression = _coverage_regression(context_before, context_after)

    guard: dict[str, Any] = {
        "sch_electrical_changes": [],
        "unverified_electrical_changes": [],
        "informational_text_changes": [],
        "verification_scope": {
            "pcb_semantics": "covered" if has_ir else "not_provided",
            "sch_connectivity": "guarded_not_reconstructed" if has_ir else "not_provided",
            "component_semantics": "covered" if has_ir else "not_provided",
            "outline_geometry": "covered" if has_ir else "not_provided",
            "semantic_projection_version": SEMANTIC_PROJECTION_VERSION,
        },
    }
    if has_ir:
        guard = sch_electrical_guard(before_ir, after_ir, resolved, allowed_changes)

    topology_unexpected = any(ch.get("category") == "net_topology" for ch in unexpected)
    hard_fail = (
        bool(unexpected)
        or bool(new)
        or context_equal is False
        or coverage_regression
        or topology_unexpected
    )

    # 目标化验收结构化分析（RC2 P0-1）：区分普通比较与明确目标修复验收。
    scope_analysis = _analyze_scope(scope, before_findings, after_findings, before_ir, after_ir)
    mode = scope_analysis["mode"]
    targeted = mode == "targeted_acceptance"
    scope_invalid = targeted and not scope_analysis["all_targets_found"]
    if scope_invalid:
        # 目标不存在不得声称范围已归零（修正旧版 scoped_zeroed 空命中=True 的误导信号）。
        scoped_zeroed = False
    # 目标满足须以「可核验」为前提：配置上下文不一致（关规则/换Profile）或删器件刷零 → 目标不得声称满足。
    target_verifiable = context_equal is not False and not deleted_objects
    scope_analysis["target_satisfied"] = scope_analysis["all_targets_found"] and scoped_zeroed and target_verifiable
    scope_unmet = targeted and not scoped_zeroed
    # 区分「修复发生 / 目标满足 / 整体验收通过」：仅关规则/换Profile/删器件使告警消失不算完成修复；
    # 合法修复即使伴随无关风险仍记 fix_performed=true（保留真实变化，不粗暴将所有 FAIL 置「从未修改」）。
    fix_performed = bool(resolved) and context_equal is not False and not deleted_objects

    # 目标规则执行状态（第六轮 P0-1）：区分存在/启用/实际执行/适用/无违规。
    # 显式目标规则前后均 disabled 或均 na → 不可验证（INCONCLUSIVE），不得当正常无违规通过。
    exec_before = _rule_execution_by_id(before_ir_report)
    exec_after = _rule_execution_by_id(after_ir_report)
    id_to_key = _rule_id_to_key()
    unverifiable_rule_targets: list[dict[str, str]] = []
    if targeted:
        for t in scope_analysis["targets"]:
            if t.get("kind") != "rule_id":
                continue
            rid = t["value"]
            sb = _target_execution_status(rid, exec_before, context_before, id_to_key)
            sa = _target_execution_status(rid, exec_after, context_after, id_to_key)
            t["execution_before"] = sb
            t["execution_after"] = sa
            if sb == "disabled" and sa == "disabled":
                t["status"] = "rule_disabled"
                unverifiable_rule_targets.append({"rule_id": rid, "reason": "target_rule_disabled"})
            elif sb == "na" and sa == "na":
                t["status"] = "rule_na"
                unverifiable_rule_targets.append({"rule_id": rid, "reason": "target_rule_na"})
    scope_analysis["unverifiable_rule_targets"] = unverifiable_rule_targets

    # 无操作状态：无任何语义增删改且无 resolved/new（前后工程实质未变）。
    no_op = (
        not resolved and not new
        and not semantic_changes and not deleted_objects and not added_objects
    )
    progress = {
        "before_total": len(before_findings),
        "after_total": len(after_findings),
        "resolved": len(resolved),
        "remaining": len(remaining),
        "new": len(new),
    }

    # 覆盖范围导致目标无法验证的信号（INCONCLUSIVE，不得冒充 PASS）。
    cov_b = (context_before or {}).get("coverage_status")
    cov_a = (context_after or {}).get("coverage_status")
    coverage_minimal = (cov_b == "MINIMAL" or cov_a == "MINIMAL")
    target_association_unknown = False
    if targeted:
        unknown_assoc: set[str] = set()
        for ir_side in (before_ir, after_ir):
            if ir_side:
                unknown_assoc |= set((ir_side.get("board_association") or {}).get("unknown") or [])
        target_association_unknown = bool(set((scope or {}).get("designators") or []) & unknown_assoc)

    if not has_ir and allowed_changes is not None:
        verdict, reason = "INCONCLUSIVE", "semantic_verification_required"
        completeness = "findings_only"
    elif scope_invalid:
        # 指定目标不存在 → 验收前提无效，绝不解释为目标修复成功。
        verdict, reason = "FAIL", "scope_target_not_found"
        completeness = "full" if has_ir else "findings_only"
    elif hard_fail:
        verdict = "FAIL"
        completeness = "full" if has_ir else "findings_only"
        if unexpected:
            reason = "unexpected_changes"
        elif new:
            reason = "new_findings"
        elif context_equal is False:
            reason = "context_mismatch"
        elif coverage_regression:
            reason = "coverage_regression"
        else:
            reason = "topology_changed"
    elif coverage_minimal:
        verdict, reason = "INCONCLUSIVE", "coverage_minimal"
        completeness = "full" if has_ir else "findings_only"
    elif target_association_unknown:
        verdict, reason = "INCONCLUSIVE", "target_association_unknown"
        completeness = "full" if has_ir else "findings_only"
    elif unverifiable_rule_targets:
        # 目标规则前后均 disabled/na → 未实际执行/不适用，不得当正常无违规通过。
        verdict = "INCONCLUSIVE"
        reason = unverifiable_rule_targets[0]["reason"]
        completeness = "full" if has_ir else "findings_only"
    elif scope_unmet:
        verdict, reason = "FAIL", "scope_unmet"
        completeness = "full" if has_ir else "findings_only"
    elif guard["unverified_electrical_changes"]:
        verdict, reason = "INCONCLUSIVE", "unverified_electrical_changes"
        completeness = "partial_sch_guarded"
    elif remaining:
        verdict = "PASS_WITH_REMAINING"
        reason = "remaining_out_of_scope" if targeted else "remaining_findings"
        completeness = "full" if has_ir else "findings_only"
    else:
        verdict = "PASS"
        reason = "no_op_clean" if no_op else "resolved_clean"
        completeness = "full" if has_ir else "findings_only"

    if not has_ir:
        verification_completeness = "findings_only"
    elif verdict == "INCONCLUSIVE" and reason in ("coverage_minimal", "target_association_unknown"):
        verification_completeness = "coverage_limited"
    elif verdict == "INCONCLUSIVE":
        verification_completeness = "partial_sch_guarded"
    else:
        verification_completeness = "pcb_full_sch_guarded"

    # 覆盖不足/无法验证时不得声称目标已满足（target_satisfied 须以可验证为前提）。
    if verdict == "INCONCLUSIVE" and reason in (
        "coverage_minimal", "target_association_unknown", "unverified_electrical_changes",
        "semantic_verification_required", "target_rule_disabled", "target_rule_na"
    ):
        scope_analysis["target_satisfied"] = False

    return {
        "resolved": resolved,
        "remaining": remaining,
        "new": new,
        "before_summary": before_ir_report.get("summary", {}),
        "after_summary": after_summary,
        "zeroed": zeroed,
        "scoped_zeroed": scoped_zeroed,
        "verdict": verdict,
        "verdict_reason": reason,
        "mode": mode,
        "no_op": no_op,
        "fix_performed": fix_performed,
        "progress": progress,
        "scope_analysis": scope_analysis,
        "completeness": completeness,
        "verification_context_equal": context_equal,
        "coverage_regression": coverage_regression,
        "semantic_changes": semantic_changes,
        "unexpected_changes": unexpected,
        "deleted_objects": deleted_objects,
        "added_objects": added_objects,
        "net_topology_equal": net_topology_equal,
        "sch_electrical_changes": guard["sch_electrical_changes"],
        "unverified_electrical_changes": guard["unverified_electrical_changes"],
        "informational_text_changes": guard["informational_text_changes"],
        "verification_scope": guard["verification_scope"],
        "verification_completeness": verification_completeness,
    }


def _sch_electrical_fingerprint(ir: dict[str, Any]) -> tuple[dict[tuple, dict[str, Any]], dict[tuple, dict[str, Any]]]:
    """原理图电气相关记录指纹（IR 级）：键=(类别, page_uuid, object_id)，值=canonical 字段。

    排除一致性噪声（ticket/client/记录顺序——IR 已归并）。非电气（图形线/图框）单列。
    """
    fp: dict[tuple, dict[str, Any]] = {}
    info: dict[tuple, dict[str, Any]] = {}
    for page in ir.get("schematics", {}).get("pages", []):
        pu = page.get("uuid", "")
        for wl in page.get("wire_lines", []):
            key = ("wire", pu, wl.get("id"))
            rec = {
                "kind": wl.get("kind"),
                "line_group": wl.get("line_group"),
                "start_x_raw": wl.get("start_x_raw"),
                "start_y_raw": wl.get("start_y_raw"),
                "end_x_raw": wl.get("end_x_raw"),
                "end_y_raw": wl.get("end_y_raw"),
            }
            if wl.get("kind") == "schematic_wire_line":
                fp[key] = rec
            else:
                info[key] = rec
        for nl in page.get("net_labels", []):
            fp[("netlabel", pu, nl.get("id"))] = {
                "net_name": nl.get("net_name"),
                "x_raw": nl.get("x_raw"),
                "y_raw": nl.get("y_raw"),
            }
        for pt in page.get("ports", []):
            fp[("port", pu, pt.get("id"))] = {
                "net": pt.get("net"),
                "x_raw": pt.get("x_raw"),
                "y_raw": pt.get("y_raw"),
            }
    for comp in ir.get("schematics", {}).get("components", []):
        key = ("component", comp.get("page_uuid", ""), comp.get("id"))
        try:
            effective_identity = resolve_component_identity(comp, ir.get("devices") or {}).get("effective_identity") or {}
        except (AttributeError, TypeError, ValueError):
            effective_identity = {}
        rec = {
            "kind": comp.get("kind"),
            "designator": comp.get("designator"),
            "name": _normalize_plain_text(comp.get("name")),
            "device_uuid": comp.get("device_uuid"),
            "symbol_uuid": comp.get("symbol_uuid"),
            "footprint_uuid": comp.get("footprint_uuid"),
            "value": _canonical_electrical(comp.get("value")),
            "manufacturer_part": _normalize_plain_text(comp.get("manufacturer_part")),
            "supplier_part": _normalize_plain_text(comp.get("supplier_part")),
            "add_into_bom": _normalize_plain_text(comp.get("add_into_bom")),
            "global_net_name": _normalize_plain_text(comp.get("global_net_name")),
            "attrs": _canonical_attr_mapping(comp.get("attrs")),
            "embedded_attrs": _canonical_attr_mapping(comp.get("embedded_attrs")),
            "effective_identity": _normalize_semantic_field("effective_identity", effective_identity),
            "x_mil": comp.get("x_mil"),
            "y_mil": comp.get("y_mil"),
            "rotation": comp.get("rotation"),
            "is_mirror": comp.get("is_mirror"),
        }
        if comp.get("kind") in ("device", "net_flag"):
            fp[key] = rec
        else:
            info[key] = rec
    for page in ir.get("schematics", {}).get("pages", []):
        for pin in page.get("pins", []):
            fp[("pin", page.get("uuid", ""), f"{pin.get('component_id')}:{pin.get('pin_number')}")] = {
                "pin_name": pin.get("pin_name"),
                "x_raw": pin.get("x_raw"),
                "y_raw": pin.get("y_raw"),
            }
    return fp, info


def _guard_change_allowed(
    change: dict[str, Any],
    before_rec: dict[str, Any],
    after_rec: dict[str, Any],
    allowed_fields: set[str],
) -> bool:
    if not allowed_fields or "*" in allowed_fields:
        return True
    if change.get("change") != "modified":
        return False
    changed = set(change.get("fields") or [])
    if not changed or changed <= allowed_fields:
        return True
    # 组件 attrs/embedded_attrs 支持嵌套键白名单（attrs.Value 等）。
    for field in changed - allowed_fields:
        nested_change = {
            "category": change.get("category"), "field": field,
            "before": before_rec.get(field), "after": after_rec.get(field),
        }
        if not _field_change_allowed(nested_change, allowed_fields):
            return False
    return True


def _component_designator_assignment_only(before: dict[str, Any], after: dict[str, Any]) -> bool:
    """指纹差异是否仅为 E002 位号赋值（designator + 同一实例 attrs.Designator）。"""
    changed = {key for key in set(before) | set(after) if before.get(key) != after.get(key)}
    if not changed or changed - {"designator", "attrs"} or "designator" not in changed:
        return False
    if not _normalize_plain_text(after.get("designator")):
        return False
    if "attrs" in changed and not (_attr_changed_keys(before.get("attrs"), after.get("attrs")) <= {"Designator"}):
        return False
    return True


def sch_electrical_guard(
    before_ir: dict[str, Any],
    after_ir: dict[str, Any],
    resolved_findings: list[dict[str, Any]],
    allowed_changes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """原理图连通性保守保护：未建模电气记录变化无法归因时 → unverified（调用方判 INCONCLUSIVE）。

    归因豁免：E002 位号赋值（resolved finding 的 component_id 与 after 位号一致）；
    白名单 allowed_changes=[{object_id, fields:[...]}] 显式覆盖。
    非电气变化（图形线/图框）记 informational，不触发 INCONCLUSIVE。
    """
    before_fp, before_info = _sch_electrical_fingerprint(before_ir)
    after_fp, after_info = _sch_electrical_fingerprint(after_ir)
    whitelist = {w.get("object_id"): set(w.get("fields") or []) for w in (allowed_changes or [])}
    assigned = {
        (f.get("extra") or {}).get("component_id"): f
        for f in resolved_findings
        if f.get("rule_id") == "E002" and (f.get("extra") or {}).get("component_id")
    }

    changes: list[dict[str, Any]] = []
    unverified: list[dict[str, Any]] = []
    for key in sorted(set(before_fp) | set(after_fp), key=lambda k: tuple(str(x) for x in k)):
        b, a = before_fp.get(key), after_fp.get(key)
        if b == a:
            continue
        if b is None:
            ch = {"category": key[0], "object_id": key[2], "change": "added", "after": a}
        elif a is None:
            ch = {"category": key[0], "object_id": key[2], "change": "deleted", "before": b}
        else:
            fields = sorted(k for k in set(b) | set(a) if b.get(k) != a.get(k))
            ch = {"category": key[0], "object_id": key[2], "change": "modified", "fields": fields, "before": b, "after": a}
        changes.append(ch)
        oid = key[2]
        if oid in whitelist:
            if _guard_change_allowed(ch, b or {}, a or {}, whitelist[oid]):
                continue
        if ch["change"] == "modified" and ch["category"] == "component" and _component_designator_assignment_only(b or {}, a or {}):
            f = assigned.get(oid)
            if f is not None and (a or {}).get("designator"):
                continue  # 已覆盖的 E002 位号赋值修复意图
        unverified.append(ch)

    informational: list[dict[str, Any]] = []
    for key in sorted(set(before_info) | set(after_info), key=lambda k: tuple(str(x) for x in k)):
        if before_info.get(key) != after_info.get(key):
            informational.append({"category": key[0], "object_id": key[2], "change": "modified_or_added_deleted"})
    return {
        "sch_electrical_changes": changes,
        "unverified_electrical_changes": unverified,
        "informational_text_changes": informational,
        "verification_scope": {
            "pcb_semantics": "covered",
            "sch_connectivity": "guarded_not_reconstructed",
            "component_semantics": "covered",
            "outline_geometry": "covered",
            "semantic_projection_version": SEMANTIC_PROJECTION_VERSION,
        },
    }
