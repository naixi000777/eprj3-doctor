"""12 项体检规则引擎实现（基于阶段 1 中间 JSON eprj3-doctor.ir/v1）。"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

from .electrical_value import parse_electrical
from .material_identity import resolve_component_identity
from .pad_geometry import polygon_intersects_rect
from .physical_connectivity import (
    CONTACT_TOLERANCE_MM,
    evaluate_physical_connectivity,
)
from .rules_config import load_rules_config, rule_enabled

SEVERITY_RANK = {"error": 0, "warning": 1, "info": 2}

# 内置规则的 ID 是报告、coverage、验收依赖映射的稳定公开契约。
# 配置文件中的 `id` 字段不再具有重命名内置规则的权力；阈值/等级/开关/名称等仍可覆盖。
CANONICAL_RULE_IDS: dict[str, str] = {
    "unconnected_net_or_pin": "E001",
    "duplicate_or_missing_designator": "E002",
    "missing_footprint": "E003",
    "silkscreen_clearance": "W001",
    "track_width_current": "E004",
    "bom_and_lcsc_part": "W002",
    "sch_pcb_consistency": "E005",
    "board_outline_missing": "W003",
    "clearance": "E006",
    "annular_ring": "W004",
    "testpoint_coverage": "W005",
    "net_connectivity": "E007",
    "physical_connectivity": "E008",
}


def canonical_rule_id(rule_key: str) -> str:
    """返回稳定且互不冲突的规则 ID。

    内置键由固定注册表给出 canonical ID，完全不读取用户配置的 `id`。
    未实现的自定义键使用保留命名空间，既如实进入 coverage，也不能冒用内置 ID。
    """
    builtin = CANONICAL_RULE_IDS.get(rule_key)
    if builtin is not None:
        return builtin
    return f"UNIMPLEMENTED:{rule_key}"


def _scope_of(obj: dict[str, Any]) -> str:
    """对象作用域的兼容文本表示：物理 PCB 文档优先，再退回已确认板。

    无任何作用域的旧合成 IR 使用共用默认域；输出到 Finding.extra 时保留原 UUID 文本。
    """
    return str(obj.get("pcb_uuid") or obj.get("board_uuid") or "__unscoped__")


def _scope_key_of(obj: dict[str, Any]) -> tuple[str, str]:
    """几何/网表聚合用的带类型作用域键。

    PCB 文档 UUID 与 board UUID 属于不同命名空间，即使字符串偶然相同也不得互串。
    只有完全没有 pcb_uuid 的旧 IR 对象才回退到 board UUID；两者皆无时共用旧默认域。
    """
    pcb_uuid = obj.get("pcb_uuid")
    if pcb_uuid:
        return ("pcb", str(pcb_uuid))
    board_uuid = obj.get("board_uuid")
    if board_uuid:
        return ("board", str(board_uuid))
    return ("__unscoped__", "")


# P1 性能：run_rules 内容哈希缓存。键由 IR 电气/几何内容 + 配置决定，
# 内容或配置任一变化 → 键变化 → 自动失效（可靠失效条件）。重复验收命中缓存。
_RULES_CACHE: dict[str, dict[str, Any]] = {}
_RULES_CACHE_MAX = 24


def _rules_cache_key(ir: dict[str, Any], cfg: dict[str, Any]) -> str:
    # 规范哈希覆盖完整 IR（含 footprints / parse_stats / project 等所有规则输入）
    # 与生效配置，任一项变化都会自动失效，避免旧键漏字段导致错误命中。
    payload = json.dumps(
        {"ir": ir, "cfg": cfg},
        sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(slots=True)
class Finding:
    """单条可定位体检结果。"""

    rule_id: str
    rule_key: str
    rule_name: str
    severity: str
    message: str
    designator: str | None = None
    net_name: str | None = None
    x_mm: float | None = None
    y_mm: float | None = None
    x_mil: float | None = None
    y_mil: float | None = None
    file: str | None = None
    line: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "rule_key": self.rule_key,
            "rule_name": self.rule_name,
            "severity": self.severity,
            "message": self.message,
            "location": {
                "designator": self.designator,
                "net_name": self.net_name,
                "x_mm": self.x_mm,
                "y_mm": self.y_mm,
                "x_mil": self.x_mil,
                "y_mil": self.y_mil,
                "file": self.file,
                "line": self.line,
            },
            "extra": self.extra,
        }


def _point_on_segment(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float, tol: float
) -> bool:
    """判断点 (px, py) 是否落在二维线段 (x1, y1)-(x2, y2) 上（含容差）。"""
    dx = x2 - x1
    dy = y2 - y1
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq == 0:
        return math.hypot(px - x1, py - y1) <= tol
    t = ((px - x1) * dx + (py - y1) * dy) / seg_len_sq
    t_clamped = max(0.0, min(1.0, t))
    proj_x = x1 + t_clamped * dx
    proj_y = y1 + t_clamped * dy
    return math.hypot(px - proj_x, py - proj_y) <= tol


def _ipc2221_min_width_mm(current_a: float, copper_oz: float = 1.0, temp_rise_c: float = 10.0) -> float:
    """按 IPC-2221 外层公式估算载流所需最小走线宽度（mm）。"""
    if current_a <= 0:
        return 0.0
    k = 0.048
    b = 0.44
    c = 0.725
    area_sq_mils = (current_a / (k * (temp_rise_c**b))) ** (1.0 / c)
    thickness_mils = copper_oz * 1.378
    width_mils = area_sq_mils / thickness_mils
    return round(width_mils * 0.0254, 4)


def _check_unconnected_net_or_pin(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """① 未连接网络 / 悬空引脚。"""
    if not rule_enabled(cfg):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("unconnected_net_or_pin")
    rule_name = str(cfg.get("name", "未连接网络 / 悬空引脚"))
    tol = float(cfg.get("pin_snap_tolerance_10mil", 0.5))

    # 1) 原理图悬空引脚检查
    if cfg.get("check_sch_dangling_pins", True):
        pages = ir.get("schematics", {}).get("pages", [])
        net_flags_by_page: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for comp in ir.get("schematics", {}).get("components", []):
            if comp.get("kind") == "net_flag":
                net_flags_by_page[comp.get("page_uuid", "")].append(comp)

        for page in pages:
            pins = page.get("pins", [])
            wire_lines = [
                wl for wl in page.get("wire_lines", []) if wl.get("kind") == "schematic_wire_line"
            ]
            # 若整页既无导线也无器件引脚，跳过
            if not pins:
                continue
            flags = net_flags_by_page.get(page.get("uuid", ""), [])

            for idx, pin in enumerate(pins):
                if pin.get("nc"):
                    continue  # 显式 No Connect 标记豁免（非 NC 空网络仍报）
                px = float(pin.get("x_raw") or 0)
                py = float(pin.get("y_raw") or 0)
                connected = False

                for wl in wire_lines:
                    if _point_on_segment(
                        px,
                        py,
                        float(wl["start_x_raw"]),
                        float(wl["start_y_raw"]),
                        float(wl["end_x_raw"]),
                        float(wl["end_y_raw"]),
                        tol,
                    ):
                        connected = True
                        break

                if not connected:
                    for jdx, other in enumerate(pins):
                        if idx == jdx:
                            continue
                        if math.hypot(px - float(other["x_raw"]), py - float(other["y_raw"])) <= tol:
                            connected = True
                            break

                if not connected:
                    for nf in flags:
                        nx = float(nf.get("x_mil") or 0) / 10.0
                        ny = float(nf.get("y_mil") or 0) / 10.0
                        if math.hypot(px - nx, py - ny) <= tol:
                            connected = True
                            break

                if not connected:
                    findings.append(
                        Finding(
                            rule_id=rule_id,
                            rule_key="unconnected_net_or_pin",
                            rule_name=rule_name,
                            severity=sev,
                            message=(
                                f"原理图页 {page.get('title')} 器件 {pin.get('designator')} "
                                f"引脚 {pin.get('pin_number') or pin.get('pin_name') or '?'} 悬空未连接"
                            ),
                            designator=pin.get("designator"),
                            net_name=None,
                            x_mm=pin.get("x_mm"),
                            y_mm=pin.get("y_mm"),
                            x_mil=pin.get("x_mil"),
                            y_mil=pin.get("y_mil"),
                            file=pin.get("file"),
                            line=pin.get("line"),
                            extra={"pin_number": pin.get("pin_number"), "page": page.get("title")},
                        )
                    )

    # 2) PCB 未分配网络焊盘（排除非电镀安装孔）与单端网络检查
    pads = ir.get("pcb", {}).get("pads", [])
    if cfg.get("check_pcb_unassigned_pads", True):
        for pad in pads:
            if not pad.get("plated", True) or pad.get("pad_type") == "HOLE":
                continue
            net_name = pad.get("net_name")
            if not isinstance(net_name, str) or not net_name.strip():
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="unconnected_net_or_pin",
                        rule_name=rule_name,
                        severity=sev,
                        message=(
                            f"PCB 焊盘 {pad.get('component_designator') or '独立焊盘'}:"
                            f"{pad.get('num') or pad.get('id')} 未分配网络"
                        ),
                        designator=pad.get("component_designator"),
                        net_name=None,
                        x_mm=pad.get("center_x_mm"),
                        y_mm=pad.get("center_y_mm"),
                        x_mil=pad.get("center_x_mil"),
                        y_mil=pad.get("center_y_mil"),
                        file=pad.get("file"),
                        line=pad.get("line"),
                        extra={"pad_id": pad.get("id"), "pad_num": pad.get("num")},
                    )
                )

    if cfg.get("check_single_pin_nets", True) and pads:
        # 单端网络是板级统计：不同板上的同名网络不得合并后互相“凑成”多端网络。
        pads_by_net: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
        for pad in pads:
            net_name = pad.get("net_name")
            if isinstance(net_name, str) and net_name.strip():
                pads_by_net[(_scope_key_of(pad), net_name.strip())].append(pad)

        for (scope_key, net_name), net_pads in sorted(pads_by_net.items()):
            if len(net_pads) == 1:
                p = net_pads[0]
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="unconnected_net_or_pin",
                        rule_name=rule_name,
                        severity=sev,
                        message=f"单端网络 '{net_name}' 在 PCB 中仅连接 1 个焊盘",
                        designator=p.get("component_designator"),
                        net_name=net_name,
                        x_mm=p.get("center_x_mm"),
                        y_mm=p.get("center_y_mm"),
                        x_mil=p.get("center_x_mil"),
                        y_mil=p.get("center_y_mil"),
                        file=p.get("file"),
                        line=p.get("line"),
                        extra={
                            "pad_count": 1,
                            "pad_id": p.get("id"),
                            # 注意：history/fixture 分类器优先读 extra.scope 作 issue kind；
                            # E001 的板作用域使用独立键，避免覆盖其 object-level kind 契约。
                            "board_scope": _scope_of(p),
                            "board_uuid": p.get("board_uuid"),
                            "pcb_uuid": p.get("pcb_uuid"),
                        },
                    )
                )

    return findings


def _net_connectivity_groups(ir: dict[str, Any]) -> tuple[list[tuple[tuple[tuple[str, str], str], list[dict[str, Any]]]], set[tuple[tuple[str, str], str]]]:
    """Group copper pads by physical PCB + known net and collect nets with routed objects.

    This is deliberately a small, conservative subset for E007: a multi-pad net
    with zero recognized LINE/ARC/VIA objects is definitively unrouted.  Once a
    net has any routed object we do not claim end-to-end connectivity; pours and
    partial copper graphs are outside this first rule version.
    """
    pads_by_net: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
    for pad in ir.get("pcb", {}).get("pads", []):
        if not pad.get("plated", True) or pad.get("pad_type") == "HOLE":
            continue
        raw_net = pad.get("net_name")
        if isinstance(raw_net, str) and raw_net.strip():
            pads_by_net[(_scope_key_of(pad), raw_net.strip())].append(pad)
    routed: set[tuple[tuple[str, str], str]] = set()
    for trk in ir.get("pcb", {}).get("tracks", []):
        if trk.get("type") not in ("LINE", "ARC", "VIA"):
            continue
        raw_net = trk.get("net_name")
        if isinstance(raw_net, str) and raw_net.strip():
            routed.add((_scope_key_of(trk), raw_net.strip()))
    for pour in ir.get("pcb", {}).get("pours", []) or []:
        if not isinstance(pour, dict):
            continue
        raw_net = pour.get("net_name")
        if isinstance(raw_net, str) and raw_net.strip():
            routed.add((_scope_key_of(pour), raw_net.strip()))
    return sorted(pads_by_net.items(), key=lambda item: item[0]), routed


def _check_net_connectivity(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """E007：多焊盘网络缺少任何已识别铜布线对象（保守的未布线子集）。

    Opt-in: does not alter existing zero-track synthetic fixtures unless enabled.
    """
    if not rule_enabled(cfg, default=False):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("net_connectivity")
    rule_name = str(cfg.get("name", "未连接网络（未布线多焊盘网络）"))
    groups, routed = _net_connectivity_groups(ir)
    for (scope_key, net_name), net_pads in groups:
        if len(net_pads) < 2 or (scope_key, net_name) in routed:
            continue
        first = net_pads[0]
        findings.append(
            Finding(
                rule_id=rule_id,
                rule_key="net_connectivity",
                rule_name=rule_name,
                severity=sev,
                message=(
                    f"网络 '{net_name}' 有 {len(net_pads)} 个铜焊盘，但没有任何已识别的"
                    f"铜布线对象（LINE/ARC/VIA）；该网络尚未开始布线，焊盘之间没有铜连接路径"
                ),
                designator=first.get("component_designator"),
                net_name=net_name,
                x_mm=first.get("center_x_mm"),
                y_mm=first.get("center_y_mm"),
                x_mil=first.get("center_x_mil"),
                y_mil=first.get("center_y_mil"),
                file=first.get("file"),
                line=first.get("line"),
                extra={
                    "pad_count": len(net_pads),
                    "routed_object_count": 0,
                    "pad_ids": [str(p.get("id")) for p in net_pads],
                    "coverage_subset": "multi_pad_nets_without_recognized_copper_routing",
                    "board_scope": _scope_of(first),
                    "board_uuid": first.get("board_uuid"),
                    "pcb_uuid": first.get("pcb_uuid"),
                },
            )
        )
    return findings


def _physical_connectivity_tolerance(cfg: dict[str, Any]) -> float:
    raw = cfg.get("contact_tolerance_mm", CONTACT_TOLERANCE_MM)
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return CONTACT_TOLERANCE_MM
    value = float(raw)
    if not math.isfinite(value) or value < 0:
        return CONTACT_TOLERANCE_MM
    return value


def _physical_connectivity_analysis(ir: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    return evaluate_physical_connectivity(ir, _physical_connectivity_tolerance(cfg))


def _check_physical_connectivity(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """E008：已布线且完整建模的同网铜导体物理接触图（保守 opt-in 子集）。

    仅对同一物理 PCB 内“≥2 铜焊盘且已有 LINE/ARC/VIA”的网络建图；零布线网络
    留给 E007。任何同网络对象落在未建模/歧义形态（ARC、铜皮、多边形/旋转、
    槽孔或层范围不明焊盘、非 NORMAL 或范围不明过孔、缺层等）时，该网络整体不判定：既不输出
    假阳性断路，也不计入已检查/通过。详细边界见 physical_connectivity.py 与
    coverage 的 scope_note/indeterminate_objects。
    """
    if not rule_enabled(cfg, default=False):
        return []
    analysis = _physical_connectivity_analysis(ir, cfg)
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("physical_connectivity")
    rule_name = str(cfg.get("name", "物理铜连通性（有限几何子图）"))
    for item in analysis["findings"]:
        first = item["first_pad"]
        count = item["component_count"]
        findings.append(
            Finding(
                rule_id=rule_id,
                rule_key="physical_connectivity",
                rule_name=rule_name,
                severity=sev,
                message=(
                    f"网络 '{item['net_name']}' 已有布线铜对象，但物理铜连通图分为 "
                    f"{count} 个连通分量（存在孤立铜岛/未接触的焊盘）；"
                    f"按同网 LINE/ARC/VIA/POUR(已覆铜)/支持焊盘的实际铜形接触，全部焊盘未连成一体"
                ),
                designator=first.get("component_designator"),
                net_name=item["net_name"],
                x_mm=first.get("center_x_mm"),
                y_mm=first.get("center_y_mm"),
                x_mil=first.get("center_x_mil"),
                y_mil=first.get("center_y_mil"),
                file=first.get("file"),
                line=first.get("line"),
                extra=item["extra"],
            )
        )
    return findings


def _check_duplicate_or_missing_designator(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """② 位号重复 / 缺失。"""
    if not rule_enabled(cfg):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("duplicate_or_missing_designator")
    rule_name = str(cfg.get("name", "位号重复 / 缺失"))
    patterns = [re.compile(p) for p in cfg.get("placeholder_patterns", [r"\?$", r"^$"])]

    def is_missing(des: str | None) -> bool:
        if des is None:
            return True
        s = des.strip()
        return any(pat.search(s) for pat in patterns)

    # 原理图真实器件检查（按原理图整体检查重复）
    sch_seen: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for comp in ir.get("schematics", {}).get("components", []):
        if comp.get("kind") != "device":
            continue
        des = comp.get("designator")
        if is_missing(des):
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="duplicate_or_missing_designator",
                    rule_name=rule_name,
                    severity=sev,
                    message=f"原理图器件位号缺失或未编号: '{des or ''}'（页 {comp.get('page')}）",
                    designator=des,
                    x_mm=comp.get("x_mm"),
                    y_mm=comp.get("y_mm"),
                    x_mil=comp.get("x_mil"),
                    y_mil=comp.get("y_mil"),
                    file=comp.get("file"),
                    line=comp.get("line"),
                    extra={"scope": "schematic", "component_id": comp.get("id")},
                )
            )
        else:
            scope = comp.get("board_uuid") or f"unk:{comp.get('page_uuid')}"
            sch_seen[f"{scope}|{des.strip()}"].append(comp)

    for des, items in sorted(sch_seen.items()):
        if len(items) > 1:
            for item in items:
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="duplicate_or_missing_designator",
                        rule_name=rule_name,
                        severity=sev,
                        message=f"原理图位号 '{des.split('|', 1)[-1]}' 重复出现 {len(items)} 次（页 {item.get('page')}）",
                        designator=des.split("|", 1)[-1],
                        x_mm=item.get("x_mm"),
                        y_mm=item.get("y_mm"),
                        x_mil=item.get("x_mil"),
                        y_mil=item.get("y_mil"),
                        file=item.get("file"),
                        line=item.get("line"),
                        extra={"scope": "schematic", "count": len(items), "component_id": item.get("id")},
                    )
                )

    # PCB 元件检查
    pcb_seen: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for comp in ir.get("pcb", {}).get("components", []):
        des = comp.get("designator")
        if is_missing(des):
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="duplicate_or_missing_designator",
                    rule_name=rule_name,
                    severity=sev,
                    message=f"PCB 元件位号缺失或未编号: '{des or ''}'",
                    designator=des,
                    x_mm=comp.get("x_mm"),
                    y_mm=comp.get("y_mm"),
                    x_mil=comp.get("x_mil"),
                    y_mil=comp.get("y_mil"),
                    file=comp.get("file"),
                    line=comp.get("line"),
                    extra={"scope": "pcb", "component_id": comp.get("id")},
                )
            )
        else:
            scope = comp.get("board_uuid") or f"unk:{comp.get('pcb_uuid')}"
            pcb_seen[f"{scope}|{des.strip()}"].append(comp)

    for des, items in sorted(pcb_seen.items()):
        if len(items) > 1:
            for item in items:
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="duplicate_or_missing_designator",
                        rule_name=rule_name,
                        severity=sev,
                        message=f"PCB 位号 '{des.split('|', 1)[-1]}' 重复出现 {len(items)} 次",
                        designator=des.split("|", 1)[-1],
                        x_mm=item.get("x_mm"),
                        y_mm=item.get("y_mm"),
                        x_mil=item.get("x_mil"),
                        y_mil=item.get("y_mil"),
                        file=item.get("file"),
                        line=item.get("line"),
                        extra={"scope": "pcb", "count": len(items), "component_id": item.get("id")},
                    )
                )

    return findings


def _check_missing_footprint(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """③ 封装缺失。"""
    if not rule_enabled(cfg):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("missing_footprint")
    rule_name = str(cfg.get("name", "封装缺失"))
    respect_convert = bool(cfg.get("respect_convert_to_pcb", True))

    devices = ir.get("devices", {})
    footprints = ir.get("footprints", {})

    for comp in ir.get("schematics", {}).get("components", []):
        if comp.get("kind") != "device":
            continue
        dev_uuid = comp.get("device_uuid") or ""
        dev_attrs = (devices.get(dev_uuid) or {}).get("attributes") or {}
        if respect_convert and str(dev_attrs.get("Convert to PCB") or "yes").lower() == "no":
            continue

        fp_uuid = comp.get("footprint_uuid") or dev_attrs.get("Footprint") or ""
        if not fp_uuid or fp_uuid not in footprints:
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="missing_footprint",
                    rule_name=rule_name,
                    severity=sev,
                    message=(
                        f"原理图器件 {comp.get('designator') or comp.get('id')} 封装缺失"
                        f"（Footprint='{fp_uuid}'）"
                    ),
                    designator=comp.get("designator"),
                    x_mm=comp.get("x_mm"),
                    y_mm=comp.get("y_mm"),
                    x_mil=comp.get("x_mil"),
                    y_mil=comp.get("y_mil"),
                    file=comp.get("file"),
                    line=comp.get("line"),
                    extra={"scope": "schematic", "footprint_uuid": fp_uuid},
                )
            )

    for comp in ir.get("pcb", {}).get("components", []):
        fp_uuid = comp.get("footprint_uuid") or ""
        if not fp_uuid or fp_uuid not in footprints:
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="missing_footprint",
                    rule_name=rule_name,
                    severity=sev,
                    message=f"PCB 元件 {comp.get('designator') or comp.get('id')} 封装缺失（Footprint='{fp_uuid}'）",
                    designator=comp.get("designator"),
                    x_mm=comp.get("x_mm"),
                    y_mm=comp.get("y_mm"),
                    x_mil=comp.get("x_mil"),
                    y_mil=comp.get("y_mil"),
                    file=comp.get("file"),
                    line=comp.get("line"),
                    extra={"scope": "pcb", "footprint_uuid": fp_uuid},
                )
            )

    return findings


def _boxes_overlap(
    ax1: float, ay1: float, ax2: float, ay2: float, bx1: float, by1: float, bx2: float, by2: float
) -> bool:
    return not (ax2 <= bx1 or ax1 >= bx2 or ay2 <= by1 or ay1 >= by2)


def _finite_float(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        converted = float(value)
    except (OverflowError, ValueError):
        return None
    return converted if math.isfinite(converted) else None


def _pad_silk_overlap(
    pad: dict[str, Any],
    sx1: float,
    sy1: float,
    sx2: float,
    sy2: float,
    pad_margin: float,
) -> bool | None:
    """判断焊盘与丝印 bbox 是否严格相交；None 表示该焊盘几何当前不可判定。

    - 旧尺寸型焊盘：完全沿用 center±width/height/2 + margin 的轴对齐判定；
    - POLYGON 线性路径：用全局顶点做精确的“多边形 vs 丝印矩形”，凹口不误报；
    - POLYGON CIRCLE：用已计算的外接框（与既有圆焊盘 bbox 语义一致）；
    - 其它/缺几何：返回 None，由规则覆盖披露不可判定，绝不以 0 尺寸放行。
    """
    geometry_type = pad.get("geometry_type")
    if geometry_type == "polygon":
        points = pad.get("polygon_points_mm")
        if not isinstance(points, list) or len(points) < 3:
            return None
        try:
            polygon = [[float(point[0]), float(point[1])] for point in points]
        except (TypeError, ValueError, IndexError):
            return None
        if not all(math.isfinite(v) for point in polygon for v in point):
            return None
        rect = (sx1 - pad_margin, sy1 - pad_margin, sx2 + pad_margin, sy2 + pad_margin)
        return polygon_intersects_rect(polygon, rect)
    if geometry_type == "circle":
        bbox = pad.get("bbox_mm")
        if not isinstance(bbox, list) or len(bbox) != 4:
            return None
        try:
            bx1, by1, bx2, by2 = (float(v) for v in bbox)
        except (TypeError, ValueError):
            return None
        if not all(math.isfinite(v) for v in (bx1, by1, bx2, by2)):
            return None
        return _boxes_overlap(
            sx1 - pad_margin,
            sy1 - pad_margin,
            sx2 + pad_margin,
            sy2 + pad_margin,
            bx1,
            by1,
            bx2,
            by2,
        )
    if geometry_type not in (None, "rect", "ellipse", "oval"):
        return None
    width_mm = _finite_float(pad.get("width_mm"))
    height_mm = _finite_float(pad.get("height_mm"))
    center_x = _finite_float(pad.get("center_x_mm"))
    center_y = _finite_float(pad.get("center_y_mm"))
    if width_mm is None or height_mm is None or center_x is None or center_y is None:
        return None
    pw = max(width_mm, 0.1) / 2.0 + pad_margin
    ph = max(height_mm, 0.1) / 2.0 + pad_margin
    return _boxes_overlap(sx1, sy1, sx2, sy2, center_x - pw, center_y - ph, center_x + pw, center_y + ph)


def _check_silkscreen_clearance(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """④ 丝印压焊盘 / 丝印出板框。"""
    if not rule_enabled(cfg):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "warning"))
    rule_id = canonical_rule_id("silkscreen_clearance")
    rule_name = str(cfg.get("name", "丝印压焊盘 / 丝印出板框"))
    pad_margin = float(cfg.get("pad_margin_mm", 0.05))
    outline_margin = float(cfg.get("outline_margin_mm", 0.0))

    pcb = ir.get("pcb", {})
    silks = pcb.get("silkscreens", [])
    pads = pcb.get("pads", [])
    outlines = pcb.get("board_outlines", [])

    # 同层（TopSilk 3 -> Top 1 / Multi 12；BottomSilk 4 -> Bottom 2 / Multi 12）
    for silk in silks:
        sx1 = float(silk["min_x_mm"])
        sy1 = float(silk["min_y_mm"])
        sx2 = float(silk["max_x_mm"])
        sy2 = float(silk["max_y_mm"])
        s_layer = silk.get("layer_id")
        silk_scope = _scope_key_of(silk)

        for pad in pads:
            if _scope_key_of(pad) != silk_scope:
                continue  # 不同板/文档的几何不互相比较
            p_layer = pad.get("layer_id")
            if p_layer != 12:
                if s_layer == 3 and p_layer != 1:
                    continue
                if s_layer == 4 and p_layer != 2:
                    continue
            overlaps = _pad_silk_overlap(pad, sx1, sy1, sx2, sy2, pad_margin)
            if overlaps is None:
                continue  # 不支持的几何不产生猜测性 finding；coverage 显式披露不可判定对象
            if overlaps:
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="silkscreen_clearance",
                        rule_name=rule_name,
                        severity=sev,
                        message=(
                            f"丝印 '{silk.get('text')}' 压到焊盘 "
                            f"{pad.get('component_designator') or '独立焊盘'}:{pad.get('num') or pad.get('id')}"
                        ),
                        designator=silk.get("component_designator") or pad.get("component_designator"),
                        net_name=pad.get("net_name"),
                        x_mm=silk.get("x_mm"),
                        y_mm=silk.get("y_mm"),
                        x_mil=silk.get("x_mil"),
                        y_mil=silk.get("y_mil"),
                        file=silk.get("file"),
                        line=silk.get("line"),
                        extra={"issue": "silk_on_pad", "silk_text": silk.get("text"), "pad_id": pad.get("id")},
                    )
                )
                break

        for ob in outlines:
            if _scope_key_of(ob) != silk_scope:
                continue  # 板 A 的板框不参与板 B 的丝印出框判断
            ox1 = float(ob["min_x_mm"]) + outline_margin
            oy1 = float(ob["min_y_mm"]) + outline_margin
            ox2 = float(ob["max_x_mm"]) - outline_margin
            oy2 = float(ob["max_y_mm"]) - outline_margin
            if sx1 < ox1 or sy1 < oy1 or sx2 > ox2 or sy2 > oy2:
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="silkscreen_clearance",
                        rule_name=rule_name,
                        severity=sev,
                        message=f"丝印 '{silk.get('text')}' 超出 PCB 板框边界",
                        designator=silk.get("component_designator"),
                        net_name=None,
                        x_mm=silk.get("x_mm"),
                        y_mm=silk.get("y_mm"),
                        x_mil=silk.get("x_mil"),
                        y_mil=silk.get("y_mil"),
                        file=silk.get("file"),
                        line=silk.get("line"),
                        extra={"issue": "silk_out_of_board", "silk_text": silk.get("text")},
                    )
                )
                break

    return findings


def _check_track_width_current(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑤ 走线宽度与电流不匹配（规则可配置）。"""
    if not rule_enabled(cfg):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("track_width_current")
    rule_name = str(cfg.get("name", "走线宽度与电流不匹配"))
    default_min = float(cfg.get("default_min_width_mm", 0.15))
    copper_oz = float(cfg.get("copper_oz", 1.0))
    temp_rise_c = float(cfg.get("temp_rise_c", 10.0))

    compiled_rules: list[tuple[re.Pattern[str], float, float, bool]] = []
    for nr in cfg.get("net_rules", []):
        pat = re.compile(str(nr.get("pattern", "")), re.IGNORECASE)
        cur = float(nr.get("current_a", 0.0))
        req_w = nr.get("min_width_mm")
        min_w = float(req_w) if req_w is not None else _ipc2221_min_width_mm(cur, copper_oz, temp_rise_c)
        compiled_rules.append((pat, cur, min_w, req_w is not None))

    for trk in ir.get("pcb", {}).get("tracks", []):
        if trk.get("type") not in ("LINE", "ARC"):
            continue
        width_mm = float(trk.get("width_mm") or 0.0)
        net_name = str(trk.get("net_name") or "")

        required_mm = default_min
        matched_current = 0.0
        matched_policy = True
        for pat, cur, min_w, from_policy in compiled_rules:
            if net_name and pat.search(net_name):
                if min_w > required_mm:
                    required_mm = min_w
                    matched_current = cur
                    matched_policy = from_policy

        if width_mm + 1e-6 < required_mm:
            sx = trk.get("start_x_mm")
            sy = trk.get("start_y_mm")
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="track_width_current",
                    rule_name=rule_name,
                    severity=sev,
                    message=(
                        f"网络 '{net_name or '(无网络)'}' 走线线宽 {width_mm:.3f}mm "
                        f"小于要求最小线宽 {required_mm:.3f}mm"
                        + (f"（对应载流 {matched_current}A）" if matched_current > 0 else "")
                    ),
                    designator=None,
                    net_name=net_name or None,
                    x_mm=sx,
                    y_mm=sy,
                    x_mil=trk.get("start_x_mil"),
                    y_mil=trk.get("start_y_mil"),
                    file=trk.get("file"),
                    line=trk.get("line"),
                    extra={
                        "track_id": trk.get("id"),
                        "actual_width_mm": width_mm,
                        "required_min_width_mm": required_mm,
                        "current_a": matched_current,
                        # 语义细分：配置策略违规 / IPC-2221 载流估算 / 名称匹配仅为策略提醒
                        "violation_kind": (
                            "width_policy_violation" if matched_policy else "estimated_ampacity_warning"
                        ),
                    },
                )
            )

    return findings


def _canonical_bom_value(
    raw: Any, *, cleared: bool = False, source: str | None = None
) -> tuple[str, ...]:
    """把有效 Value 变成 BOM 分组键：电气值按量纲/精确数值归一，其余按文本。

    缺失、显式清空与所有真实值使用不同的带标签键；无法解释的文本绝不参与电气合并。
    """
    if raw is None:
        if cleared or (isinstance(source, str) and source.endswith("_explicit_empty")):
            return ("value", "explicit_empty")
        return ("value", "missing")
    text = str(raw).strip()
    if not text:
        if cleared or (isinstance(source, str) and source.endswith("_explicit_empty")):
            return ("value", "explicit_empty")
        return ("value", "missing")
    parsed = parse_electrical(text)
    value = parsed.get("value")
    if parsed.get("error") is None and value is not None:
        try:
            if value.is_finite():
                dimension = str(
                    parsed.get("resolved_dimension") or parsed.get("dimension") or "unknown"
                )
                canonical = "0" if value == 0 else str(value.normalize())
                return ("value", "electrical", dimension, canonical)
        except (ArithmeticError, ValueError):
            pass
    return ("value", "text", text)


def _canonical_bom_mpn(
    raw: Any, *, cleared: bool = False, source: str | None = None
) -> tuple[str, ...]:
    """把有效 MPN 变成带标签的分组键；缺失/显式清空不冒充任何真实型号且彼此可区分。"""
    if raw is None:
        if cleared or (isinstance(source, str) and source.endswith("_explicit_empty")):
            return ("mpn", "explicit_empty")
        return ("mpn", "missing")
    text = str(raw).strip()
    if not text:
        if cleared or (isinstance(source, str) and source.endswith("_explicit_empty")):
            return ("mpn", "explicit_empty")
        return ("mpn", "missing")
    return ("mpn", "text", text)


def _check_bom_and_lcsc_part(
    ir: dict[str, Any], cfg: dict[str, Any]
) -> tuple[list[Finding], list[dict[str, Any]]]:
    """⑥ BOM 汇总与 LCSC C 号缺失清单。

    W002 与 BOM 共用 resolve_component_identity：独立实例 ATTR > 内嵌 attrs >
    器件库，显式空串（清空）保持为空，不用 `or` 回退库值。冲突/清空证据随
    finding 与 BOM 分组显式披露。
    """
    devices = ir.get("devices", {})
    respect_bom = bool(cfg.get("respect_add_into_bom", True))
    lcsc_pat = re.compile(str(cfg.get("lcsc_pattern", r"^C\d+$")))
    enabled = rule_enabled(cfg)
    sev = str(cfg.get("severity", "warning"))
    rule_id = canonical_rule_id("bom_and_lcsc_part")
    rule_name = str(cfg.get("name", "BOM 汇总与 LCSC C 号缺失"))

    bom_groups: dict[tuple[Any, ...], dict[str, Any]] = {}
    findings: list[Finding] = []
    if not isinstance(devices, dict):
        devices = {}

    for comp in ir.get("schematics", {}).get("components", []):
        if comp.get("kind") != "device":
            continue
        dev_uuid = comp.get("device_uuid") or ""
        dev_info = devices.get(dev_uuid) or {}
        dev_attrs = dev_info.get("attributes") or {}
        add_into_bom = comp.get("add_into_bom") or dev_attrs.get("Add into BOM") or "yes"
        if respect_bom and str(add_into_bom).lower() == "no":
            continue

        # 统一采购身份解析：保留显式空串清空语义，绝不回退旧库值/内嵌值。
        identity_input = comp
        dev_uuid = comp.get("device_uuid")
        if not isinstance(dev_uuid, str) or not dev_uuid:
            # material_identity 的库查找对缺失/空 device_uuid 使用了不可哈希哨兵；
            # 在规则侧以无匹配哨兵隔离，语义等价于无器件库身份可继承。
            identity_input = dict(comp)
            identity_input["device_uuid"] = "__eprj3_no_device__"
        identity = resolve_component_identity(identity_input, devices, side="schematic")
        effective = identity["effective_identity"]
        supplier_raw = effective.get("supplier_part")
        supplier_part = "" if supplier_raw is None else str(supplier_raw).strip()
        dev_title = str(dev_info.get("title") or comp.get("name") or "")
        # Value/Manufacturer Part 与 Supplier Part 采用同一有效身份来源链；
        # 来源不明时保持空，不编造数值。
        value_raw = effective.get("value")
        value = "" if value_raw is None else str(value_raw)
        manufacturer_raw = effective.get("manufacturer_part")
        manufacturer_part = "" if manufacturer_raw is None else str(manufacturer_raw).strip()
        footprint_ref = str(comp.get("footprint_uuid") or dev_attrs.get("Footprint") or "")
        des = str(comp.get("designator") or comp.get("id"))
        supplier_source = identity["effective_sources"].get("supplier_part_source")
        identity_cleared = {
            field: bool(cleared) for field, cleared in identity.get("effective_cleared", {}).items()
        }
        identity_conflicts = copy.deepcopy(identity.get("conflicts", []))

        # 同标题/供应商/封装但不同有效 Value 或有效 MPN 是不同 BOM 规格，必须
        # 各自成行并保留各自数量/位号。Value 做电气归一（4.7kΩ=4K7=4700Ω），
        # MPN 用有效身份去首尾空白；缺失/显式清空用不同带标签稳定键，不与真实值或文本混。
        gkey = (
            dev_title,
            supplier_part,
            footprint_ref,
            _canonical_bom_value(
                value_raw,
                cleared=bool(identity_cleared.get("value")),
                source=identity["effective_sources"].get("value_source"),
            ),
            _canonical_bom_mpn(
                manufacturer_raw,
                cleared=bool(identity_cleared.get("manufacturer_part")),
                source=identity["effective_sources"].get("manufacturer_part_source"),
            ),
        )
        grp = bom_groups.setdefault(
            gkey,
            {
                "device_title": dev_title,
                "value": value,
                "manufacturer_part": manufacturer_part or None,
                "lcsc_part": supplier_part or None,
                "footprint_uuid": footprint_ref or None,
                "quantity": 0,
                "designators": [],
                "supplier_part_source": supplier_source,
                "identity_cleared": identity_cleared,
                "identity_conflicts": identity_conflicts,
            },
        )
        grp["quantity"] += 1
        grp["designators"].append(des)

        if enabled and not lcsc_pat.match(supplier_part):
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="bom_and_lcsc_part",
                    rule_name=rule_name,
                    severity=sev,
                    message=f"器件 {des}（{dev_title or '未知型号'}）缺少有效的立创商城 LCSC C 号（当前: '{supplier_part}'）",
                    designator=comp.get("designator"),
                    net_name=None,
                    x_mm=comp.get("x_mm"),
                    y_mm=comp.get("y_mm"),
                    x_mil=comp.get("x_mil"),
                    y_mil=comp.get("y_mil"),
                    file=comp.get("file"),
                    line=comp.get("line"),
                    extra={
                        "device_title": dev_title,
                        "supplier_part": supplier_part,
                        "supplier_part_source": supplier_source,
                        "identity_cleared": identity_cleared,
                        "identity_conflicts": copy.deepcopy(identity_conflicts),
                    },
                )
            )

    bom_summary = sorted(bom_groups.values(), key=lambda x: (x["lcsc_part"] or "ZZZ", x["device_title"]))
    return findings, bom_summary


def _confirmed_board_for(comp: dict[str, Any], ir: dict[str, Any]) -> str | None:
    """返回已确认的板归属；board_association.known_boards 存在时过滤幽灵/未知映射。"""
    board = comp.get("board_uuid")
    if not isinstance(board, str) or not board:
        return None
    assoc = ir.get("board_association")
    if isinstance(assoc, dict) and "known_boards" in assoc:
        known = assoc.get("known_boards")
        if not isinstance(known, (list, tuple, set, frozenset, dict)) or board not in known:
            return None
    return board


def _evaluate_sch_pcb_consistency(ir: dict[str, Any], cfg: dict[str, Any]) -> tuple[list[Finding], int]:
    """⑦ 原理图与 PCB 位号一致性（E005）。

    原理图中应转入 PCB 的器件必须在 PCB 中有同位号元件，反之亦然；
    缺失 / 未编号位号由 E002 负责，此处跳过。纯原理图工程（无 PCB 文档）不检查。
    返回 (findings, 实际参与逐板比较的器件对象数)。后者供 coverage 真实统计。
    """
    if not rule_enabled(cfg):
        return [], 0
    pcb = ir.get("pcb", {})
    if not pcb.get("documents"):
        return [], 0
    findings: list[Finding] = []
    compared_objects = 0
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("sch_pcb_consistency")
    rule_name = str(cfg.get("name", "原理图与 PCB 位号不一致"))
    respect_convert = bool(cfg.get("respect_convert_to_pcb", True))
    devices = ir.get("devices", {})

    def valid_des(des: Any) -> str | None:
        if not isinstance(des, str):
            return None
        s = des.strip()
        if not s or s.endswith("?"):
            return None
        return s

    # Board 级作用域（评审 P1.4 / Project REAL TD-006）：按板关联比较；关联不明/丢失单列诊断，
    # 绝不把「原理图板关联丢失」伪装成「整板 PCB 元件确定缺件」。
    sch_by_board: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    sch_unassoc: dict[str, dict[str, Any]] = {}      # 关联未知/丢失的原理图器件（按位号，保留代表对象）
    sch_unassoc_count = 0
    for comp in ir.get("schematics", {}).get("components", []):
        if comp.get("kind") != "device":
            continue
        des = valid_des(comp.get("designator"))
        if des is None:
            continue
        if respect_convert:
            dev_attrs = (devices.get(comp.get("device_uuid") or "") or {}).get("attributes") or {}
            if str(dev_attrs.get("Convert to PCB") or "yes").lower() == "no":
                continue
        board = _confirmed_board_for(comp, ir)
        if board:
            sch_by_board[board].setdefault(des, comp)
        else:
            sch_unassoc.setdefault(des, comp)
            sch_unassoc_count += 1

    pcb_by_board: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    pcb_unassoc_count = 0
    for comp in pcb.get("components", []):
        des = valid_des(comp.get("designator"))
        if des is not None:
            board = _confirmed_board_for(comp, ir)
            if board:
                pcb_by_board[board].setdefault(des, comp)
            else:
                pcb_unassoc_count += 1

    def _emit(scope: str, comp: dict[str, Any], des: str, board: str | None, *,
              message: str, inferred: bool = False, object_id: Any = None) -> None:
        extra: dict[str, Any] = {"scope": scope, "board": board}
        if object_id is not None:
            extra["object_id"] = object_id
        else:
            extra["component_id"] = comp.get("id")
        if inferred:
            extra["association_inferred"] = True
        findings.append(
            Finding(
                rule_id=rule_id, rule_key="sch_pcb_consistency", rule_name=rule_name,
                severity=sev, message=message, designator=des,
                x_mm=comp.get("x_mm"), y_mm=comp.get("y_mm"),
                x_mil=comp.get("x_mil"), y_mil=comp.get("y_mil"),
                file=comp.get("file"), line=comp.get("line"), extra=extra,
            )
        )

    def _compare(sch_by_des: dict, pcb_by_des: dict, board: str | None, *, inferred: bool = False) -> None:
        nonlocal compared_objects
        compared_objects += len(sch_by_des) + len(pcb_by_des)
        if cfg.get("check_missing_in_pcb", True):
            for des in sorted(set(sch_by_des) - set(pcb_by_des)):
                _emit("missing_in_pcb", sch_by_des[des], des, board, inferred=inferred,
                      message=f"原理图器件 {des} 未出现在 PCB 中（漏同步或位号不一致）")
        if cfg.get("check_extra_in_pcb", True):
            for des in sorted(set(pcb_by_des) - set(sch_by_des)):
                _emit("extra_in_pcb", pcb_by_des[des], des, board, inferred=inferred,
                      message=f"PCB 元件 {des} 在原理图中没有对应器件（多余元件或位号不一致）")

    def _assoc_diagnostic(board: str | None, reason: str, message: str) -> None:
        # 独立可追溯的板关联风险诊断（ fid 以板 uuid 为对象身份，跨快照稳定）。
        _emit(reason, {}, "-", board, message=message, object_id=board or "unknown")

    known_sch_boards = set(sch_by_board)
    pcb_boards = set(pcb_by_board)

    # 1) 原理图板关联确定：正常逐板核验（保留历史真实缺件/多余）。
    for board in sorted(known_sch_boards):
        _compare(sch_by_board[board], pcb_by_board.get(board, {}), board)

    # 2) PCB 板关联确定但无对应原理图板关联：区分「关联丢失/未知」与「真实无原理图」。
    for board in sorted(pcb_boards - known_sch_boards):
        pcb_by_des = pcb_by_board[board]
        if sch_unassoc:
            # 原理图器件存在但板关联丢失/未知 → 不得把整板 PCB 元件判为确定缺件。
            _assoc_diagnostic(board, "board_association_unknown",
                              f"原理图板关联丢失/未知（{sch_unassoc_count} 个原理图器件无板归属），"
                              f"无法确定 PCB 板 {board} 的原理图对应关系，跨文档位号核验降级")
            # 真实单板安全推断：全工程仅一块 PCB 板且 PCB 侧关联确定时，可按工程级位号集合核验
            # （等价于把唯一 PCB 板作为原理图归属），保留真实缺件/多余，并显式标注推断来源。
            if len(pcb_boards) == 1 and pcb_unassoc_count == 0:
                _compare(sch_unassoc, pcb_by_des, board, inferred=True)
            # 多板或 PCB 侧亦不明：不得按同名位号盲配，保留关联诊断，不产生无依据确定缺件。
        elif not known_sch_boards and not sch_unassoc:
            # 整个工程无原理图器件：完整原理图缺失（区别于单个对象缺失），单列诊断而非整板缺件。
            _assoc_diagnostic(board, "schematic_missing",
                              f"PCB 板 {board} 有 {len(pcb_by_des)} 个元件但工程无原理图器件（完整原理图缺失）")
        else:
            # 原理图存在于其它板，但该 PCB 板确无对应原理图器件 → 真实多余元件。
            _compare({}, pcb_by_des, board)

    # 3) PCB 侧板关联丢失/未知：单列诊断（不静默丢弃）。
    if pcb_unassoc_count:
        _assoc_diagnostic(None, "pcb_board_association_unknown",
                          f"{pcb_unassoc_count} 个 PCB 元件无板归属，板级跨文档核验无法可靠执行")

    return findings, compared_objects


def _check_sch_pcb_consistency(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    findings, _ = _evaluate_sch_pcb_consistency(ir, cfg)
    return findings


def _check_board_outline_missing(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑧ PCB 板框缺失（W003），逐 PCB 文档判断，不允许一块板的 outline 掩盖另一块板。"""
    if not rule_enabled(cfg):
        return []
    pcb = ir.get("pcb", {})
    docs = pcb.get("documents", [])
    outlines = pcb.get("board_outlines", [])
    if not docs:
        return []
    sev = str(cfg.get("severity", "warning"))
    rule_id = canonical_rule_id("board_outline_missing")
    rule_name = str(cfg.get("name", "PCB 板框缺失"))
    findings: list[Finding] = []

    def _doc_pcb_uuid(doc: dict[str, Any]) -> str | None:
        value = doc.get("uuid") or doc.get("pcb_uuid")
        return str(value) if value else None

    def _outline_belongs_to_doc(outline: dict[str, Any], doc: dict[str, Any]) -> bool:
        outline_pcb_uuid = outline.get("pcb_uuid")
        if outline_pcb_uuid:
            doc_pcb_uuid = _doc_pcb_uuid(doc)
            return doc_pcb_uuid is not None and str(outline_pcb_uuid) == doc_pcb_uuid
        outline_board = outline.get("board_uuid")
        doc_board = doc.get("board_uuid")
        if outline_board or doc_board:
            if not (outline_board and doc_board and str(outline_board) == str(doc_board)):
                return False
            # 老对象没有 pcb_uuid 时才可按 board 回退；同一 board 下有多份结构化
            # PCB 文档时，板级归属不足以指明 outline 属于哪一份，绝不一份框掩盖多份。
            same_board_docs = [
                d for d in docs
                if d.get("board_uuid") and str(d.get("board_uuid")) == str(outline_board)
            ]
            if len(same_board_docs) == 1:
                return True
            if same_board_docs and all(_doc_pcb_uuid(d) is None for d in same_board_docs):
                return True  # 纯旧合成 IR：保留 board 级回退
            outline_title = outline.get("pcb")
            if outline_title:
                return (
                    outline_title == doc.get("title")
                    and sum(1 for d in same_board_docs if d.get("title") == outline_title) == 1
                )
            return False
        outline_title = outline.get("pcb")
        if outline_title:
            return outline_title == doc.get("title")
        if _doc_pcb_uuid(doc) or doc.get("title"):
            # 结构化 IR 的 doc 有身份但 outline 无任何作用域：仅单文档工程可安全视为其轮廓。
            return len(docs) == 1
        return True

    for doc in docs:
        if any(_outline_belongs_to_doc(ob, doc) for ob in outlines):
            continue
        findings.append(
            Finding(
                rule_id=rule_id,
                rule_key="board_outline_missing",
                rule_name=rule_name,
                severity=sev,
                message=f"PCB '{doc.get('title')}' 缺少板框（BOARD_OUTLINE），丝印出板框等检查无法执行",
                designator=None,
                net_name=None,
                file=doc.get("file"),
                line=None,
                extra={
                    "pcb": doc.get("title"),
                    "pcb_uuid": doc.get("uuid"),
                    "board_uuid": doc.get("board_uuid"),
                },
            )
        )
    return findings


def _point_seg_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    """点到线段的最短距离（线段退化为点时即两点距离）。"""
    dx = x2 - x1
    dy = y2 - y1
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq == 0:
        return math.hypot(px - x1, py - y1)
    t = ((px - x1) * dx + (py - y1) * dy) / seg_len_sq
    t_clamped = max(0.0, min(1.0, t))
    return math.hypot(px - (x1 + t_clamped * dx), py - (y1 + t_clamped * dy))


def _orient(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    """叉积方向（用于线段相交判定）。"""
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _seg_seg_dist(
    x1: float, y1: float, x2: float, y2: float, x3: float, y3: float, x4: float, y4: float
) -> float:
    """线段-线段最短距离；规范相交返回 0，端点接触/共线重叠由点-线段距离兜底为 0。"""
    d1 = _orient(x1, y1, x2, y2, x3, y3)
    d2 = _orient(x1, y1, x2, y2, x4, y4)
    d3 = _orient(x3, y3, x4, y4, x1, y1)
    d4 = _orient(x3, y3, x4, y4, x2, y2)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(
        _point_seg_dist(x1, y1, x3, y3, x4, y4),
        _point_seg_dist(x2, y2, x3, y3, x4, y4),
        _point_seg_dist(x3, y3, x1, y1, x2, y2),
        _point_seg_dist(x4, y4, x1, y1, x2, y2),
    )


def _rect_rect_dist(
    ax1: float, ay1: float, ax2: float, ay2: float, bx1: float, by1: float, bx2: float, by2: float
) -> float:
    """轴对齐矩形边到边距离（重叠/接触为 0）：hypot(max(0,dx_gap), max(0,dy_gap))。"""
    dx = max(0.0, max(ax1 - bx2, bx1 - ax2))
    dy = max(0.0, max(ay1 - by2, by1 - ay2))
    return math.hypot(dx, dy)


# E006 finite geometry is a conservative pre-check.  Two source/runtime boundary
# facts measured against JLCEDA Pro 4.1.123 must not become false alarms:
#   * findings are reported at 0.001 mm resolution; a gap within half a display
#     step below the threshold is unresolved rounding, not a proved violation;
#   * near-zero source LINE fragments (the measured runtime omitted four positive
#     slivers of 0.001016..0.001626 mm) are not loaded by the official engine.
# Keep these as named constants and cover both sides with tests.
E006_COMPARISON_TOLERANCE_MM = 0.0005
E006_MIN_LOADABLE_LINE_LENGTH_MM = 0.002


def _line_copper_segments(ir: dict[str, Any]) -> list[dict[str, Any]]:
    """收集参与 E006 预检查的 LINE 走线铜边（有限几何范围）。

    仅 LINE↔LINE：ARC / 矩形焊盘 / 铺铜 / 槽孔 / 拼板实例一律不覆盖（见 docs/DFM_RULES.md）。
    层集合：layer 12=Multi 视为同时存在于 1 与 2；layer 1/2 取自身；其余层忽略。
    网络未知/空名单列 unknown（net=None），不判异网（未分配网络由 E001 负责）。
    """
    out: list[dict[str, Any]] = []
    for trk in ir.get("pcb", {}).get("tracks", []):
        if trk.get("type") != "LINE":
            continue
        lid = trk.get("layer_id")
        if lid == 12:
            layers = (1, 2)
        elif lid in (1, 2):
            layers = (lid,)
        else:
            continue
        raw_net = trk.get("net_name")
        net = raw_net.strip() if isinstance(raw_net, str) and raw_net.strip() else None
        x1 = float(trk.get("start_x_mm") or 0)
        y1 = float(trk.get("start_y_mm") or 0)
        x2 = float(trk.get("end_x_mm") or 0)
        y2 = float(trk.get("end_y_mm") or 0)
        # E006 only: skip sliver/zero-length records that the official runtime does
        # not expose as loadable track primitives.  Other rules keep their own
        # existing semantics (for example track-width checks are independent).
        if math.hypot(x2 - x1, y2 - y1) < E006_MIN_LOADABLE_LINE_LENGTH_MM:
            continue
        radius = float(trk.get("width_mm") or 0) / 2.0
        seg = (x1, y1, x2, y2)
        bbox = (
            min(x1, x2) - radius,
            min(y1, y2) - radius,
            max(x1, x2) + radius,
            max(y1, y2) + radius,
        )
        out.append(
            {
                "obj": trk,
                "scope": _scope_of(trk),
                "scope_key": _scope_key_of(trk),
                "net": net,
                "layers": layers,
                "bbox": bbox,
                "center": ((x1 + x2) / 2.0, (y1 + y2) / 2.0),
                "radius": radius,
                "seg": seg,
            }
        )
    return out


def _check_clearance(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑨ 走线铜边间距预检查（E006，LINE↔LINE 有限几何范围）。

    有限几何范围的离线 DFM 预检查，不替代投板前完整 DRC。
    同导电层（层集合求交，含 12=Multi 跨层）、不同已知网络的 LINE 铜边距离
    （线段距离减两半线宽 width/2）< min_clearance_mm 报 error。
    放行：同网络；网络未知/空（unknown 类，不判异网）。交叉/平行/共线/退化线段均正确处理。
    性能：bbox 预剪枝（bbox 间距为真实距离下界，超过阈值直接跳过）。
    无支持对象（无 LINE）时静默返回空（NA 语义，见 docs/DFM_RULES.md）。
    """
    if not rule_enabled(cfg):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = canonical_rule_id("clearance")
    rule_name = str(cfg.get("name", "走线铜边间距预检查"))
    thr = float(cfg.get("min_clearance_mm", 0.15))

    segs = _line_copper_segments(ir)
    n = len(segs)
    # 性能优化（P1）：x 轴扫描剪枝。bbox 间距 ≥ x 方向间距，故 min_x_j > max_x_i + thr
    # 的对必然 bbox_gap > thr（与原内层剪枝等价），可安全跳过；保留全部候选对，结果集合不变。
    order = sorted(range(n), key=lambda i: segs[i]["bbox"][0])
    for ii in range(n):
        i = order[ii]
        a = segs[i]
        if a["net"] is None:
            continue  # unknown 不判异网
        max_x_thr = a["bbox"][2] + thr
        for jj in range(ii + 1, n):
            j = order[jj]
            b = segs[j]
            if b["bbox"][0] > max_x_thr:
                break  # 后续 min_x 更大，x 间距必超阈值
            if b["net"] is None:
                continue
            if a["scope_key"] != b["scope_key"]:
                continue  # 不同板/文档的走线即使坐标重合也不互相比较间距
            if a["net"] == b["net"]:
                continue
            shared = [layer for layer in a["layers"] if layer in b["layers"]]
            if not shared:
                continue
            # bbox 预剪枝：bbox 间距是真实距离的下界，超过阈值即可跳过
            bbox_gap = _rect_rect_dist(*a["bbox"], *b["bbox"])
            if bbox_gap > thr:
                continue
            dist = max(0.0, _seg_seg_dist(*a["seg"], *b["seg"]) - a["radius"] - b["radius"])
            # Report only when the copper-edge shortfall exceeds the half-step
            # rounding tolerance; equality at a displayed threshold passes.
            if dist + 1e-12 >= thr - E006_COMPARISON_TOLERANCE_MM:
                continue

            obj_a, obj_b = a["obj"], b["obj"]
            mx = (a["center"][0] + b["center"][0]) / 2.0
            my = (a["center"][1] + b["center"][1]) / 2.0
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="clearance",
                    rule_name=rule_name,
                    severity=sev,
                    message=(
                        f"网络 '{a['net']}' 与 '{b['net']}' 走线铜边间距 {dist:.3f}mm 小于阈值 {thr:.3f}mm"
                        f"（LINE:{obj_a.get('id')} ↔ LINE:{obj_b.get('id')}，层 {shared[0]}）"
                        "〔有限几何范围的离线 DFM 预检查，不替代投板前完整 DRC〕"
                    ),
                    designator=None,
                    net_name=a["net"],
                    x_mm=round(mx, 6),
                    y_mm=round(my, 6),
                    x_mil=round(mx / 0.0254, 6),
                    y_mil=round(my / 0.0254, 6),
                    file=obj_a.get("file"),
                    line=obj_a.get("line"),
                    extra={
                        "pair_ids": [obj_a.get("id"), obj_b.get("id")],
                        "net_a": a["net"],
                        "net_b": b["net"],
                        "layer_id": shared[0],
                        "distance_mm": round(dist, 6),
                        "threshold_mm": thr,
                        "file_a": obj_a.get("file"),
                        "line_a": obj_a.get("line"),
                        "file_b": obj_b.get("file"),
                        "line_b": obj_b.get("line"),
                        "scope": "LINE↔LINE 有限几何预检查",
                    },
                )
            )
    return findings


def _check_annular_ring(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑩ 孔环不足（W004，同心圆形孔子集）。

    仅覆盖同心圆形孔子集：plated、圆形焊盘（shape 圆形或 width==height）、圆形孔（hole 同心）。
    环宽 ring = (pad_dia - hole_dia)/2；VIA 环宽 = (via_diameter-hole_diameter)/2。
    小于 min_annular_ring_mm 报 warning。
    跳过（不偷偷套公式，coverage skipped 原因见 docs/DFM_RULES.md）：
    非电镀/HOLE（无铜孔）、无孔表贴（hole=0）、槽孔（hole 两轴不等）、非圆焊盘（width!=height）、
    偏心（IR 无孔偏移字段，同心为默认假设；未来提供偏移时偏心跳过）、VIA 直径数据缺失（0）。
    无支持对象时静默返回空（NA 语义）。
    """
    if not rule_enabled(cfg):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "warning"))
    rule_id = canonical_rule_id("annular_ring")
    rule_name = str(cfg.get("name", "孔环不足"))
    thr = float(cfg.get("min_annular_ring_mm", 0.15))

    for pad in ir.get("pcb", {}).get("pads", []):
        if not pad.get("plated", True) or pad.get("pad_type") == "HOLE":
            continue  # 无铜孔 / NPTH skip
        hw = float(pad.get("hole_width_mm") or 0)
        hh = float(pad.get("hole_height_mm") or 0)
        if hw <= 0 or hh <= 0:
            continue  # 无孔表贴 skip
        if abs(hw - hh) > 1e-9:
            continue  # 槽孔（非圆孔）skip
        w = float(pad.get("width_mm") or 0)
        h = float(pad.get("height_mm") or 0)
        if w <= 0 or abs(w - h) > 1e-9:
            continue  # 非圆焊盘 skip
        # 同心圆形孔子集：IR 无孔偏移，同心为默认假设
        ring = (w - hw) / 2.0
        if ring >= thr - 1e-9:
            continue
        findings.append(
            Finding(
                rule_id=rule_id,
                rule_key="annular_ring",
                rule_name=rule_name,
                severity=sev,
                message=(
                    f"焊盘 {pad.get('component_designator') or '独立焊盘'}:"
                    f"{pad.get('num') or pad.get('id')} 孔环 {ring:.3f}mm 小于最小孔环 {thr:.3f}mm"
                    f"（外径 {w:.3f}mm，孔 {hw:.3f}mm）"
                ),
                designator=pad.get("component_designator"),
                net_name=pad.get("net_name"),
                x_mm=pad.get("center_x_mm"),
                y_mm=pad.get("center_y_mm"),
                x_mil=pad.get("center_x_mil"),
                y_mil=pad.get("center_y_mil"),
                file=pad.get("file"),
                line=pad.get("line"),
                extra={
                    "kind": "pad",
                    "pad_id": pad.get("id"),
                    "ring_mm": round(ring, 6),
                    "threshold_mm": thr,
                    "pad_diameter_mm": w,
                    "hole_diameter_mm": hw,
                },
            )
        )

    for trk in ir.get("pcb", {}).get("tracks", []):
        if trk.get("type") != "VIA":
            continue
        vd = float(trk.get("via_diameter_mm") or 0)
        hd = float(trk.get("hole_diameter_mm") or 0)
        if vd <= 0 or hd <= 0:
            continue
        ring = (vd - hd) / 2.0
        if ring >= thr - 1e-9:
            continue
        findings.append(
            Finding(
                rule_id=rule_id,
                rule_key="annular_ring",
                rule_name=rule_name,
                severity=sev,
                message=(
                    f"过孔 {trk.get('id')} 孔环 {ring:.3f}mm 小于最小孔环 {thr:.3f}mm"
                    f"（外径 {vd:.3f}mm，孔 {hd:.3f}mm）"
                ),
                designator=None,
                net_name=trk.get("net_name"),
                x_mm=trk.get("center_x_mm"),
                y_mm=trk.get("center_y_mm"),
                x_mil=trk.get("center_x_mil"),
                y_mil=trk.get("center_y_mil"),
                file=trk.get("file"),
                line=trk.get("line"),
                extra={
                    "kind": "via",
                    "track_id": trk.get("id"),
                    "ring_mm": round(ring, 6),
                    "threshold_mm": thr,
                    "via_diameter_mm": vd,
                    "hole_diameter_mm": hd,
                },
            )
        )
    return findings


def _testpoint_target_groups(
    ir: dict[str, Any], cfg: dict[str, Any]
) -> dict[
    tuple[tuple[str, str], str],
    tuple[list[dict[str, Any]], list[dict[str, Any]]],
]:
    """W005 实际检查的 (板/文档作用域, 匹配 net_patterns 的网络) 分组。"""
    patterns = [
        re.compile(str(p), re.IGNORECASE)
        for p in cfg.get("net_patterns", [r"^(VCC|VDD|VBUS|VIN|5V|12V|3V3|GND)$"])
    ]
    pads_by_group: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
    for pad in ir.get("pcb", {}).get("pads", []):
        net = pad.get("net_name")
        if isinstance(net, str) and net.strip():
            pads_by_group[(_scope_key_of(pad), net.strip())].append(pad)
    vias_by_group: dict[tuple[tuple[str, str], str], list[dict[str, Any]]] = defaultdict(list)
    for trk in ir.get("pcb", {}).get("tracks", []):
        if trk.get("type") != "VIA":
            continue
        net = trk.get("net_name")
        if isinstance(net, str) and net.strip():
            vias_by_group[(_scope_key_of(trk), net.strip())].append(trk)
    targets: dict[
        tuple[tuple[str, str], str],
        tuple[list[dict[str, Any]], list[dict[str, Any]]],
    ] = {}
    for (scope_key, net), net_pads in sorted(pads_by_group.items()):
        if any(pat.search(net) for pat in patterns):
            targets[(scope_key, net)] = (net_pads, vias_by_group.get((scope_key, net), []))
    return targets


def _check_testpoint_coverage(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑪ 测试点覆盖统计建议（W005，默认关闭 opt-in）。

    输出「未识别到显式测试点的指定网络清单」：对 net_patterns 匹配且有焊盘的网络，
    若不存在可触达点（source=standalone 的电镀焊盘，或挂该网络的 VIA），逐网络给出 info 级统计建议。
    统计建议级、不阻断 passed；措辞为「未识别到显式测试点」，非「不可测试网络」。
    无支持对象时静默返回空（NA 语义）。
    """
    if not rule_enabled(cfg, default=False):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "info"))
    rule_id = canonical_rule_id("testpoint_coverage")
    rule_name = str(cfg.get("name", "测试点覆盖统计建议"))
    # 按板/文档作用域聚合：板 A 的独立测试点或过孔不能替板 B 的同名网络“作证”。
    for (scope_key, net), (net_pads, vias) in _testpoint_target_groups(ir, cfg).items():
        standalone = [
            p
            for p in net_pads
            if p.get("source") == "standalone"
            and p.get("layer_id") in (1, 2, 12)
            and p.get("plated", True)
            and p.get("pad_type") != "HOLE"
        ]
        if standalone or vias:
            continue
        first = net_pads[0]
        findings.append(
            Finding(
                rule_id=rule_id,
                rule_key="testpoint_coverage",
                rule_name=rule_name,
                severity=sev,
                message=(
                    f"网络 '{net}' 未识别到显式测试点（独立焊盘或过孔），建议评估添加测试点"
                    "〔统计建议，不阻断〕"
                ),
                designator=first.get("component_designator"),
                net_name=net,
                x_mm=first.get("center_x_mm"),
                y_mm=first.get("center_y_mm"),
                x_mil=first.get("center_x_mil"),
                y_mil=first.get("center_y_mil"),
                file=first.get("file"),
                line=first.get("line"),
                extra={
                    "net_name": net,
                    "pad_count": len(net_pads),
                    "standalone_pad_count": len(standalone),
                    "via_count": len(vias),
                    "suggestion_type": "statistical",
                    "scope": _scope_of(first),
                    "board_uuid": first.get("board_uuid"),
                    "pcb_uuid": first.get("pcb_uuid"),
                },
            )
        )
    return findings


_PARSE_ERROR_REASONS = {
    "head_parse_error",
    "payload_parse_error",
    "malformed_record",
    "unsupported_native_variant",
}


def _check_parse_integrity(ir: dict[str, Any]) -> list[Finding]:
    """隔离的记录错误/未支持原生变体作为阻断性 finding：普通 check 不得假 PASS。"""
    stats = ir.get("parse_stats") or {}
    skipped = stats.get("skipped_objects") or []
    entries = [
        entry for entry in skipped
        if isinstance(entry, dict)
        and (
            entry.get("category") in ("record_parse_error", "unsupported_native_variant")
            or entry.get("reason") in _PARSE_ERROR_REASONS
        )
    ]
    declared = stats.get("parse_error_records")
    if declared is None:
        declared = (
            int(stats.get("head_parse_error_records", 0) or 0)
            + int(stats.get("payload_parse_error_records", 0) or 0)
            + int(stats.get("malformed_record_lines", 0) or 0)
        )
    total = max(len(entries), int(declared or 0))
    findings: list[Finding] = []
    for idx in range(total):
        entry = entries[idx] if idx < len(entries) else {}
        reason = str(entry.get("reason") or "record_parse_error")
        detail = entry.get("parse_error") or entry.get("detail") or "记录解析失败"
        object_id = entry.get("object_id")
        issue_kind = str(entry.get("issue_kind") or (
            "UNSUPPORTED_NATIVE_VARIANT" if reason == "unsupported_native_variant" else "MALFORMED"
        ))
        if issue_kind == "UNSUPPORTED_NATIVE_VARIANT":
            message = (
                f"原生合法变体当前未支持（UNSUPPORTED_NATIVE_VARIANT / {reason}）：{detail}。"
                "该记录已隔离，工程未能完整判定，不构成通过；建议升级解析器或提交兼容性样本。"
            )
        else:
            message = (
                f"记录解析失败（{reason}）：{detail}。"
                "该记录已隔离，工程未能完整判定，不构成通过。"
            )
        findings.append(
            Finding(
                rule_id="PARSE",
                rule_key="parse_integrity",
                rule_name="解析完整性（隔离记录与未支持变体）",
                severity="error",
                message=message,
                file=entry.get("file"),
                line=entry.get("line"),
                extra={
                    "reason": reason,
                    "category": entry.get("category") or "record_parse_error",
                    "issue_kind": issue_kind,
                    "record_type": entry.get("record_type"),
                    "object_id": object_id,
                    "parse_error": entry.get("parse_error"),
                },
            )
        )
    return findings


def _indeterminate_entry(pad: dict[str, Any], reason: str, detail: str) -> dict[str, Any]:
    return {
        "object_type": "pad",
        "object_id": pad.get("id"),
        "component_id": pad.get("component_id"),
        "component_designator": pad.get("component_designator"),
        "pad_num": pad.get("num"),
        "shape": pad.get("shape"),
        "geometry_type": pad.get("geometry_type"),
        "net_name": pad.get("net_name"),
        "layer_id": pad.get("layer_id"),
        "file": pad.get("file"),
        "line": pad.get("line"),
        "reason": reason,
        "detail": detail,
    }


def rule_indeterminate_objects(
    ir: dict[str, Any], rule_key: str, rcfg: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """返回规则范围内因原生几何不支持而无法判定的对象。

    与 ``rule_objects_checked`` 分离：这些对象既不能算已检查，也不能被当成 0 尺寸
    静默跳过。coverage 会逐规则披露，且只在确有候选对象受影响时出现。
    """
    rcfg = rcfg if isinstance(rcfg, dict) else {}
    if rule_key == "testpoint_coverage":
        if not rule_enabled(rcfg, default=False):
            return []
    elif rule_key == "physical_connectivity":
        if not rule_enabled(rcfg, default=False):
            return []
    elif not rule_enabled(rcfg):
        return []
    pcb = ir.get("pcb", {})
    pads = pcb.get("pads", [])
    findings: list[dict[str, Any]] = []
    if rule_key == "silkscreen_clearance":
        silks = pcb.get("silkscreens", [])
        margin = float(rcfg.get("pad_margin_mm", 0.05))
        seen: set[str] = set()
        for silk in silks:
            s_layer = silk.get("layer_id")
            silk_scope = _scope_key_of(silk)
            try:
                sx1 = float(silk["min_x_mm"])
                sy1 = float(silk["min_y_mm"])
                sx2 = float(silk["max_x_mm"])
                sy2 = float(silk["max_y_mm"])
            except (KeyError, TypeError, ValueError):
                continue
            for pad in pads:
                if _scope_key_of(pad) != silk_scope:
                    continue
                p_layer = pad.get("layer_id")
                if p_layer != 12:
                    if s_layer == 3 and p_layer != 1:
                        continue
                    if s_layer == 4 and p_layer != 2:
                        continue
                if _pad_silk_overlap(pad, sx1, sy1, sx2, sy2, margin) is None:
                    key = str(pad.get("id"))
                    if key not in seen:
                        seen.add(key)
                        findings.append(
                            _indeterminate_entry(
                                pad,
                                "unsupported_pad_geometry",
                                "缺少可判定的线性多边形顶点/CIRCLE bbox 或尺寸型字段，"
                                "W001 未对该焊盘作猜测性判断。",
                            )
                        )
        return findings
    if rule_key == "annular_ring":
        for pad in pads:
            if not pad.get("plated", True) or pad.get("pad_type") == "HOLE":
                continue
            hw = _finite_float(pad.get("hole_width_mm")) or 0.0
            hh = _finite_float(pad.get("hole_height_mm")) or 0.0
            if hw <= 0 or hh <= 0:
                continue  # 无孔表贴 Pad 不是孔环候选
            if pad.get("shape") == "POLYGON" or pad.get("geometry_type") in ("polygon", "circle"):
                findings.append(
                    _indeterminate_entry(
                        pad,
                        "unsupported_pad_geometry_for_annular_ring",
                        "POLYGON 外形带孔；W004 当前仅计算电镀圆形焊盘/圆形过孔的同心孔环，"
                        "不从 bbox 推断多边形孔环。",
                    )
                )
        return findings
    if rule_key == "physical_connectivity":
        return list(_physical_connectivity_analysis(ir, rcfg)["indeterminate"])
    return findings


def rule_objects_checked(ir: dict[str, Any], rule_key: str, rcfg: dict[str, Any] | None = None) -> int:
    """返回规则实际过滤后参与检查的对象数（供 coverage 与引擎共用，禁止用输入总数凑数）。"""
    rcfg = rcfg if isinstance(rcfg, dict) else {}
    if rule_key == "testpoint_coverage":
        if not rule_enabled(rcfg, default=False):
            return 0
    elif rule_key == "net_connectivity":
        if not rule_enabled(rcfg, default=False):
            return 0
    elif rule_key == "physical_connectivity":
        if not rule_enabled(rcfg, default=False):
            return 0
    elif not rule_enabled(rcfg):
        return 0

    sch = ir.get("schematics", {})
    pages = sch.get("pages", [])
    sch_comps = sch.get("components", [])
    pcb = ir.get("pcb", {})
    pcb_comps = pcb.get("components", [])
    pads = pcb.get("pads", [])
    tracks = pcb.get("tracks", [])
    devices = ir.get("devices", {})

    if rule_key == "unconnected_net_or_pin":
        checked = 0
        if rcfg.get("check_sch_dangling_pins", True):
            for page in pages:
                checked += sum(1 for pin in page.get("pins", []) if not pin.get("nc"))
        pad_indices: set[int] = set()
        if rcfg.get("check_pcb_unassigned_pads", True):
            for idx, pad in enumerate(pads):
                if not pad.get("plated", True) or pad.get("pad_type") == "HOLE":
                    continue
                pad_indices.add(idx)
        if rcfg.get("check_single_pin_nets", True) and pads:
            for idx, pad in enumerate(pads):
                net = pad.get("net_name")
                if isinstance(net, str) and net.strip():
                    pad_indices.add(idx)
        return checked + len(pad_indices)

    if rule_key == "duplicate_or_missing_designator":
        return sum(1 for c in sch_comps if c.get("kind") == "device") + len(pcb_comps)

    if rule_key == "missing_footprint":
        respect_convert = bool(rcfg.get("respect_convert_to_pcb", True))
        checked = 0
        for comp in sch_comps:
            if comp.get("kind") != "device":
                continue
            if respect_convert:
                attrs = (devices.get(comp.get("device_uuid") or "") or {}).get("attributes") or {}
                if str(attrs.get("Convert to PCB") or "yes").lower() == "no":
                    continue
            checked += 1
        return checked + len(pcb_comps)

    if rule_key == "silkscreen_clearance":
        return len(pcb.get("silkscreens", []))

    if rule_key == "track_width_current":
        return sum(1 for t in tracks if t.get("type") in ("LINE", "ARC"))

    if rule_key == "bom_and_lcsc_part":
        respect_bom = bool(rcfg.get("respect_add_into_bom", True))
        checked = 0
        for comp in sch_comps:
            if comp.get("kind") != "device":
                continue
            attrs = (devices.get(comp.get("device_uuid") or "") or {}).get("attributes") or {}
            add_into_bom = comp.get("add_into_bom") or attrs.get("Add into BOM") or "yes"
            if respect_bom and str(add_into_bom).lower() == "no":
                continue
            checked += 1
        return checked

    if rule_key == "sch_pcb_consistency":
        _, compared = _evaluate_sch_pcb_consistency(ir, rcfg)
        return compared

    if rule_key == "board_outline_missing":
        return len(pcb.get("documents", []))

    if rule_key == "clearance":
        # 只有同导电层（1/2/12）且已知网络的 LINE 候选真正进入比较；无网络走线被跳过。
        return sum(1 for seg in _line_copper_segments(ir) if seg["net"] is not None)

    if rule_key == "annular_ring":
        checked = 0
        for pad in pads:
            if not pad.get("plated", True) or pad.get("pad_type") == "HOLE":
                continue
            hw = float(pad.get("hole_width_mm") or 0)
            hh = float(pad.get("hole_height_mm") or 0)
            if hw <= 0 or hh <= 0 or abs(hw - hh) > 1e-9:
                continue
            w = float(pad.get("width_mm") or 0)
            h = float(pad.get("height_mm") or 0)
            if w <= 0 or abs(w - h) > 1e-9:
                continue
            checked += 1
        for trk in tracks:
            if trk.get("type") != "VIA":
                continue
            if float(trk.get("via_diameter_mm") or 0) <= 0 or float(trk.get("hole_diameter_mm") or 0) <= 0:
                continue
            checked += 1
        return checked

    if rule_key == "testpoint_coverage":
        return len(_testpoint_target_groups(ir, rcfg))

    if rule_key == "net_connectivity":
        groups, _ = _net_connectivity_groups(ir)
        return sum(1 for _, net_pads in groups if len(net_pads) >= 2)

    if rule_key == "physical_connectivity":
        # 只计完整建模且真正建图的 (PCB, 网络) 候选；不完整网络另由
        # rule_indeterminate_objects 披露，既不算已检查也不冒充通过。
        return len(_physical_connectivity_analysis(ir, rcfg)["evaluated"])

    return 0


def run_rules(ir: dict[str, Any], rules_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """对解析后的中间 JSON 执行全部内置体检规则并返回完整体检报告结构。"""
    cfg = rules_config if rules_config is not None else load_rules_config()
    rc = cfg.get("rules", {})

    cache_key = _rules_cache_key(ir, cfg)
    cached = _RULES_CACHE.get(cache_key)
    if cached is not None:
        return copy.deepcopy(cached)

    findings: list[Finding] = []
    findings.extend(_check_unconnected_net_or_pin(ir, rc.get("unconnected_net_or_pin", {})))
    findings.extend(_check_duplicate_or_missing_designator(ir, rc.get("duplicate_or_missing_designator", {})))
    findings.extend(_check_missing_footprint(ir, rc.get("missing_footprint", {})))
    findings.extend(_check_silkscreen_clearance(ir, rc.get("silkscreen_clearance", {})))
    findings.extend(_check_track_width_current(ir, rc.get("track_width_current", {})))
    bom_findings, bom_summary = _check_bom_and_lcsc_part(ir, rc.get("bom_and_lcsc_part", {}))
    findings.extend(bom_findings)
    findings.extend(_check_sch_pcb_consistency(ir, rc.get("sch_pcb_consistency", {})))
    findings.extend(_check_board_outline_missing(ir, rc.get("board_outline_missing", {})))
    findings.extend(_check_clearance(ir, rc.get("clearance", {})))
    findings.extend(_check_annular_ring(ir, rc.get("annular_ring", {})))
    findings.extend(_check_testpoint_coverage(ir, rc.get("testpoint_coverage", {})))
    findings.extend(_check_net_connectivity(ir, rc.get("net_connectivity", {})))
    findings.extend(_check_physical_connectivity(ir, rc.get("physical_connectivity", {})))
    findings.extend(_check_parse_integrity(ir))

    findings.sort(
        key=lambda f: (
            SEVERITY_RANK.get(f.severity, 9),
            f.rule_id,
            f.file or "",
            f.line or 0,
            f.designator or "",
        )
    )

    counts = Counter(f.severity for f in findings)
    unclassified = sum(count for sev, count in counts.items() if sev not in SEVERITY_RANK)
    error_count = counts.get("error", 0) + unclassified
    by_rule = Counter(f.rule_key for f in findings)

    report = {
        "schema_version": "eprj3-doctor.report/v1",
        "project": ir.get("project", {}),
        "summary": {
            "total_findings": len(findings),
            # 未知 severity 是异常元数据，按 error 计入汇总（fail-closed），绝不静默消失。
            "error": error_count,
            "warning": counts.get("warning", 0),
            "info": counts.get("info", 0),
            "unknown_severity": unclassified,
            "by_severity": dict(counts),
            "by_rule": dict(by_rule),
            "passed": error_count == 0,
        },
        "bom": bom_summary,
        "findings": [f.to_dict() for f in findings],
    }
    if len(_RULES_CACHE) >= _RULES_CACHE_MAX:
        _RULES_CACHE.clear()  # 简单有界策略；内容哈希键保证失效正确性
    # 缓存保存独立快照；命中返回深拷贝，调用方（包括 coverage 回写）无法污染缓存。
    _RULES_CACHE[cache_key] = copy.deepcopy(report)
    return report
