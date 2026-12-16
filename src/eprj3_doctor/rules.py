"""8 项体检规则引擎实现（基于阶段 1 中间 JSON eprj3-doctor.ir/v1）。"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

from .rules_config import load_rules_config

SEVERITY_RANK = {"error": 0, "warning": 1, "info": 2}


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
            sch_seen[des.strip()].append(comp)

    for des, items in sorted(sch_seen.items()):
        if len(items) > 1:
            for item in items:
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="duplicate_or_missing_designator",
                        rule_name=rule_name,
                        severity=sev,
                        message=f"原理图位号 '{des}' 重复出现 {len(items)} 次（页 {item.get('page')}）",
                        designator=des,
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
            pcb_seen[des.strip()].append(comp)

    for des, items in sorted(pcb_seen.items()):
        if len(items) > 1:
            for item in items:
                findings.append(
                    Finding(
                        rule_id=rule_id,
                        rule_key="duplicate_or_missing_designator",
                        rule_name=rule_name,
                        severity=sev,
                        message=f"PCB 位号 '{des}' 重复出现 {len(items)} 次",
                        designator=des,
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

    compiled_rules: list[tuple[re.Pattern[str], float, float]] = []
    for nr in cfg.get("net_rules", []):
        pat = re.compile(str(nr.get("pattern", "")), re.IGNORECASE)
        cur = float(nr.get("current_a", 0.0))
        req_w = nr.get("min_width_mm")
        min_w = float(req_w) if req_w is not None else _ipc2221_min_width_mm(cur, copper_oz, temp_rise_c)
        compiled_rules.append((pat, cur, min_w))

    for trk in ir.get("pcb", {}).get("tracks", []):
        if trk.get("type") not in ("LINE", "ARC"):
            continue
        width_mm = float(trk.get("width_mm") or 0.0)
        net_name = str(trk.get("net_name") or "")

        required_mm = default_min
        matched_current = 0.0
        for pat, cur, min_w in compiled_rules:
            if net_name and pat.search(net_name):
                if min_w > required_mm:
                    required_mm = min_w
                    matched_current = cur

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
        if respect_bom and str(dev_attrs.get("Add into BOM") or "yes").lower() == "no":
            continue

        supplier_part = str(dev_attrs.get("Supplier Part") or "").strip()
        dev_title = str(dev_info.get("title") or comp.get("name") or "")
        value = str(dev_attrs.get("Value") or "")
        footprint_ref = str(comp.get("footprint_uuid") or dev_attrs.get("Footprint") or "")
        des = str(comp.get("designator") or comp.get("id"))

        gkey = (dev_title, supplier_part, footprint_ref)
        grp = bom_groups.setdefault(
            gkey,
            {
                "device_title": dev_title,
                "value": value,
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

    sch_by_des: dict[str, dict[str, Any]] = {}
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
        sch_by_des.setdefault(des, comp)

    pcb_by_des: dict[str, dict[str, Any]] = {}
    for comp in pcb.get("components", []):
        des = valid_des(comp.get("designator"))
        if des is not None:
            pcb_by_des.setdefault(des, comp)

    if cfg.get("check_missing_in_pcb", True):
        for des in sorted(set(sch_by_des) - set(pcb_by_des)):
            comp = sch_by_des[des]
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="sch_pcb_consistency",
                    rule_name=rule_name,
                    severity=sev,
                    message=f"原理图器件 {des} 未出现在 PCB 中（漏同步或位号不一致）",
                    designator=des,
                    x_mm=comp.get("x_mm"),
                    y_mm=comp.get("y_mm"),
                    x_mil=comp.get("x_mil"),
                    y_mil=comp.get("y_mil"),
                    file=comp.get("file"),
                    line=comp.get("line"),
                    extra={"scope": "missing_in_pcb", "component_id": comp.get("id")},
                )
            )

    if cfg.get("check_extra_in_pcb", True):
        for des in sorted(set(pcb_by_des) - set(sch_by_des)):
            comp = pcb_by_des[des]
            findings.append(
                Finding(
                    rule_id=rule_id,
                    rule_key="sch_pcb_consistency",
                    rule_name=rule_name,
                    severity=sev,
                    message=f"PCB 元件 {des} 在原理图中没有对应器件（多余元件或位号不一致）",
                    designator=des,
                    x_mm=comp.get("x_mm"),
                    y_mm=comp.get("y_mm"),
                    x_mil=comp.get("x_mil"),
                    y_mil=comp.get("y_mil"),
                    file=comp.get("file"),
                    line=comp.get("line"),
                    extra={"scope": "extra_in_pcb", "component_id": comp.get("id")},
                )
            )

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


def run_rules(ir: dict[str, Any], rules_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """对解析后的中间 JSON 执行全部 8 项体检规则并返回完整体检报告结构。"""
    cfg = rules_config if rules_config is not None else load_rules_config()
    rc = cfg.get("rules", {})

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

    return {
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
