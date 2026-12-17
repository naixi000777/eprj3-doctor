"""11 项体检规则引擎实现（基于阶段 1 中间 JSON eprj3-doctor.ir/v1）。"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

from .rules_config import load_rules_config

SEVERITY_RANK = {"error": 0, "warning": 1, "info": 2}

# P1 性能：run_rules 内容哈希缓存。键由 IR 电气/几何内容 + 配置决定，
# 内容或配置任一变化 → 键变化 → 自动失效（可靠失效条件）。重复验收命中缓存。
_RULES_CACHE: dict[str, dict[str, Any]] = {}
_RULES_CACHE_MAX = 24


def _rules_cache_key(ir: dict[str, Any], cfg: dict[str, Any]) -> str:
    payload = json.dumps(
        {"pcb": ir.get("pcb", {}), "sch": ir.get("schematics", {}),
         "nets": ir.get("nets", []), "devices": ir.get("devices", {}), "cfg": cfg},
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
    if not cfg.get("enabled", True):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = str(cfg.get("id", "E001"))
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
        pads_by_net: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for pad in pads:
            net_name = pad.get("net_name")
            if isinstance(net_name, str) and net_name.strip():
                pads_by_net[net_name.strip()].append(pad)

        for net_name, net_pads in sorted(pads_by_net.items()):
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
                        extra={"pad_count": 1, "pad_id": p.get("id")},
                    )
                )

    return findings


def _check_duplicate_or_missing_designator(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """② 位号重复 / 缺失。"""
    if not cfg.get("enabled", True):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = str(cfg.get("id", "E002"))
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
    if not cfg.get("enabled", True):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = str(cfg.get("id", "E003"))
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


def _check_silkscreen_clearance(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """④ 丝印压焊盘 / 丝印出板框。"""
    if not cfg.get("enabled", True):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "warning"))
    rule_id = str(cfg.get("id", "W001"))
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

        for pad in pads:
            p_layer = pad.get("layer_id")
            if p_layer != 12:
                if s_layer == 3 and p_layer != 1:
                    continue
                if s_layer == 4 and p_layer != 2:
                    continue
            pw = max(float(pad.get("width_mm") or 0), 0.1) / 2.0 + pad_margin
            ph = max(float(pad.get("height_mm") or 0), 0.1) / 2.0 + pad_margin
            px = float(pad["center_x_mm"])
            py = float(pad["center_y_mm"])
            if _boxes_overlap(sx1, sy1, sx2, sy2, px - pw, py - ph, px + pw, py + ph):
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
    if not cfg.get("enabled", True):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = str(cfg.get("id", "E004"))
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


def _check_bom_and_lcsc_part(
    ir: dict[str, Any], cfg: dict[str, Any]
) -> tuple[list[Finding], list[dict[str, Any]]]:
    """⑥ BOM 汇总与 LCSC C 号缺失清单。"""
    devices = ir.get("devices", {})
    respect_bom = bool(cfg.get("respect_add_into_bom", True))
    lcsc_pat = re.compile(str(cfg.get("lcsc_pattern", r"^C\d+$")))
    enabled = bool(cfg.get("enabled", True))
    sev = str(cfg.get("severity", "warning"))
    rule_id = str(cfg.get("id", "W002"))
    rule_name = str(cfg.get("name", "BOM 汇总与 LCSC C 号缺失"))

    bom_groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    findings: list[Finding] = []

    for comp in ir.get("schematics", {}).get("components", []):
        if comp.get("kind") != "device":
            continue
        dev_uuid = comp.get("device_uuid") or ""
        dev_info = devices.get(dev_uuid) or {}
        dev_attrs = dev_info.get("attributes") or {}
        add_into_bom = comp.get("add_into_bom") or dev_attrs.get("Add into BOM") or "yes"
        if respect_bom and str(add_into_bom).lower() == "no":
            continue

        # 实例级 Supplier Part ATTR（parentId=元件 id）优先于器件库 META：
        # 修复真实工程（如 agent-eda-flow）把 C 号写在实例级 ATTR 而被误报缺号（W002 真实误报）。
        supplier_part = str(comp.get("supplier_part") or dev_attrs.get("Supplier Part") or "").strip()
        dev_title = str(dev_info.get("title") or comp.get("name") or "")
        # RC3 M4 修复：实例级 Value ATTR 优先于器件库 META Value（实例可覆盖库值）。
        # 来源不明时保持空，不编造数值。
        value = str(comp.get("value") or dev_attrs.get("Value") or "")
        manufacturer_part = str(comp.get("manufacturer_part") or dev_attrs.get("Manufacturer Part") or "").strip()
        footprint_ref = str(comp.get("footprint_uuid") or dev_attrs.get("Footprint") or "")
        des = str(comp.get("designator") or comp.get("id"))

        gkey = (dev_title, supplier_part, footprint_ref)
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
                    extra={"device_title": dev_title, "supplier_part": supplier_part},
                )
            )

    bom_summary = sorted(bom_groups.values(), key=lambda x: (x["lcsc_part"] or "ZZZ", x["device_title"]))
    return findings, bom_summary


def _check_sch_pcb_consistency(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑦ 原理图与 PCB 位号一致性（E005）。

    原理图中应转入 PCB 的器件必须在 PCB 中有同位号元件，反之亦然；
    缺失 / 未编号位号由 E002 负责，此处跳过。纯原理图工程（无 PCB 文档）不检查。
    """
    if not cfg.get("enabled", True):
        return []
    pcb = ir.get("pcb", {})
    if not pcb.get("documents"):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = str(cfg.get("id", "E005"))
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
        board = comp.get("board_uuid")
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
            board = comp.get("board_uuid")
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

    return findings


def _check_board_outline_missing(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑧ PCB 板框缺失（W003）。"""
    if not cfg.get("enabled", True):
        return []
    pcb = ir.get("pcb", {})
    docs = pcb.get("documents", [])
    if not docs or pcb.get("board_outlines"):
        return []
    sev = str(cfg.get("severity", "warning"))
    rule_id = str(cfg.get("id", "W003"))
    rule_name = str(cfg.get("name", "PCB 板框缺失"))
    findings: list[Finding] = []
    for doc in docs:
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
                extra={"pcb": doc.get("title")},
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
    if not cfg.get("enabled", True):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "error"))
    rule_id = str(cfg.get("id", "E006"))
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
            if dist >= thr - 1e-9:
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
    if not cfg.get("enabled", True):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "warning"))
    rule_id = str(cfg.get("id", "W004"))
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


def _check_testpoint_coverage(ir: dict[str, Any], cfg: dict[str, Any]) -> list[Finding]:
    """⑪ 测试点覆盖统计建议（W005，默认关闭 opt-in）。

    输出「未识别到显式测试点的指定网络清单」：对 net_patterns 匹配且有焊盘的网络，
    若不存在可触达点（source=standalone 的电镀焊盘，或挂该网络的 VIA），逐网络给出 info 级统计建议。
    统计建议级、不阻断 passed；措辞为「未识别到显式测试点」，非「不可测试网络」。
    无支持对象时静默返回空（NA 语义）。
    """
    if not cfg.get("enabled", False):
        return []
    findings: list[Finding] = []
    sev = str(cfg.get("severity", "info"))
    rule_id = str(cfg.get("id", "W005"))
    rule_name = str(cfg.get("name", "测试点覆盖统计建议"))
    patterns = [
        re.compile(str(p), re.IGNORECASE)
        for p in cfg.get("net_patterns", [r"^(VCC|VDD|VBUS|VIN|5V|12V|3V3|GND)$"])
    ]

    pads_by_net: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for pad in ir.get("pcb", {}).get("pads", []):
        net = pad.get("net_name")
        if isinstance(net, str) and net.strip():
            pads_by_net[net.strip()].append(pad)
    vias_by_net: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for trk in ir.get("pcb", {}).get("tracks", []):
        if trk.get("type") != "VIA":
            continue
        net = trk.get("net_name")
        if isinstance(net, str) and net.strip():
            vias_by_net[net.strip()].append(trk)

    for net in sorted(pads_by_net):
        if not any(pat.search(net) for pat in patterns):
            continue
        net_pads = pads_by_net[net]
        standalone = [
            p
            for p in net_pads
            if p.get("source") == "standalone"
            and p.get("layer_id") in (1, 2, 12)
            and p.get("plated", True)
            and p.get("pad_type") != "HOLE"
        ]
        vias = vias_by_net.get(net, [])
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
                },
            )
        )
    return findings


def run_rules(ir: dict[str, Any], rules_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """对解析后的中间 JSON 执行全部 11 项体检规则并返回完整体检报告结构。"""
    cfg = rules_config if rules_config is not None else load_rules_config()
    rc = cfg.get("rules", {})

    cache_key = _rules_cache_key(ir, cfg)
    cached = _RULES_CACHE.get(cache_key)
    if cached is not None:
        return cached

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
    by_rule = Counter(f.rule_key for f in findings)

    report = {
        "schema_version": "eprj3-doctor.report/v1",
        "project": ir.get("project", {}),
        "summary": {
            "total_findings": len(findings),
            "error": counts.get("error", 0),
            "warning": counts.get("warning", 0),
            "info": counts.get("info", 0),
            "by_rule": dict(by_rule),
            "passed": counts.get("error", 0) == 0,
        },
        "bom": bom_summary,
        "findings": [f.to_dict() for f in findings],
    }
    if len(_RULES_CACHE) >= _RULES_CACHE_MAX:
        _RULES_CACHE.clear()  # 简单有界策略；内容哈希键保证失效正确性
    _RULES_CACHE[cache_key] = report
    return report
