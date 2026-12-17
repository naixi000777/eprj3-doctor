"""RC3 M4-3：引脚级电气拓扑可靠子集（原理图引脚→网络 + 原理图/PCB 连接一致性）。

基于页级 IR 的 pins/wire_lines/net_labels/ports/net_flag，用坐标并查集构建连通图，
把网络名从 net_flag/网络标签/端口传播到引脚。仅覆盖显式导线连接的单页可靠子集；
多页/层次/隐藏引脚/复杂连通保留 INCONCLUSIVE。

**禁止把网络名称相同简单视为完整电气拓扑等价**：本模块给出引脚级连接归属，
网络重命名（连通分区不变）与真实连接变化由连通分区指纹区分（见 fix_contract._net_fingerprints）。
"""

from __future__ import annotations

from collections import Counter
from typing import Any


def _round_pt(x: Any, y: Any) -> tuple:
    return (round(float(x or 0), 3), round(float(y or 0), 3))


class _UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def extract_pin_nets(ir: dict[str, Any]) -> dict[str, Any]:
    """提取每个器件引脚的网络归属（可靠子集）。返回 {designator: {pin_number: {net, status}}}。"""
    pages = ir.get("schematics", {}).get("pages", [])
    components = ir.get("schematics", {}).get("components", [])
    comp_by_id = {c.get("id"): c for c in components}
    by_comp: dict[str, dict] = {}      # component_id → {pin_number: entry}（板级隔离，不跨板合并）
    comp_meta: dict[str, dict] = {}    # component_id → {designator, board_uuid, page_uuid}
    diagnostics = {"pages": len(pages), "multi_page": len(pages) > 1}

    for page in pages:
        uf = _UF()
        # 导线连通
        for wl in page.get("wire_lines", []):
            if wl.get("kind") != "schematic_wire_line":
                continue
            uf.union(_round_pt(wl.get("start_x_raw"), wl.get("start_y_raw")),
                     _round_pt(wl.get("end_x_raw"), wl.get("end_y_raw")))
        # 网络源：net_label / port / net_flag
        net_sources: dict[tuple, set] = {}
        for nl in page.get("net_labels", []):
            if nl.get("net_name"):
                net_sources.setdefault(_round_pt(nl.get("x_raw"), nl.get("y_raw")), set()).add(nl["net_name"])
        for pt in page.get("ports", []):
            if pt.get("net"):
                net_sources.setdefault(_round_pt(pt.get("x_raw"), pt.get("y_raw")), set()).add(pt["net"])
        for c in components:
            if c.get("kind") == "net_flag" and c.get("global_net_name") and c.get("page_uuid") == page.get("uuid"):
                pt = _round_pt((c.get("x_mil") or 0) / 10.0, (c.get("y_mil") or 0) / 10.0)
                net_sources.setdefault(pt, set()).add(c["global_net_name"])
                uf.find(pt)
        # 引脚节点
        pin_nodes = []
        for pin in page.get("pins", []):
            pt = _round_pt(pin.get("x_raw"), pin.get("y_raw"))
            uf.find(pt)
            pin_nodes.append((pin, pt))
        # 汇总每个连通根的网络名
        root_nets: dict[Any, set] = {}
        for pt, names in net_sources.items():
            root_nets.setdefault(uf.find(pt), set()).update(names)
        # 分配引脚网络
        for pin, pt in pin_nodes:
            comp = comp_by_id.get(pin.get("component_id")) or {}
            desig = comp.get("designator") or pin.get("designator")
            if not desig:
                continue
            cid = pin.get("component_id")
            root = uf.find(pt)
            names = root_nets.get(root, set())
            if pin.get("nc"):
                entry = {"net": None, "status": "nc"}
            elif len(names) == 1:
                entry = {"net": next(iter(names)), "status": "resolved"}
            elif len(names) > 1:
                entry = {"net": None, "status": "ambiguous_net", "candidates": sorted(names)}
            else:
                entry = {"net": None, "status": "no_net_source"}
            # 同一逻辑引脚对应多个物理引脚记录时取网络集合，禁止静默覆盖（顺序无关）
            slot = by_comp.setdefault(cid, {}).setdefault(str(pin.get("pin_number")), {"nets": set(), "status": set()})
            if entry["net"] is not None:
                slot["nets"].add(entry["net"])
            slot["status"].add(entry["status"])
            comp_meta[cid] = {"designator": desig, "board_uuid": comp.get("board_uuid"), "page_uuid": comp.get("page_uuid")}
    # 归一每个 component_id 的引脚条目（多物理引脚 → 多网络则 ambiguous）
    for cid, pins in by_comp.items():
        for num, slot in pins.items():
            nets, statuses = slot["nets"], slot["status"]
            if "nc" in statuses and not nets:
                pins[num] = {"net": None, "status": "nc"}
            elif len(nets) == 1:
                pins[num] = {"net": next(iter(nets)), "status": "resolved"}
            elif len(nets) > 1:
                pins[num] = {"net": None, "status": "ambiguous_net", "candidates": sorted(nets)}
            else:
                pins[num] = {"net": None, "status": "no_net_source"}
    # legacy：按 designator 汇总（单板正确；多板同位号合并仅供旧接口，一致性判定走板级隔离）
    result: dict[str, dict] = {}
    for cid, pins in by_comp.items():
        desig = comp_meta[cid]["designator"]
        result.setdefault(desig, {}).update(pins)
    return {"pin_nets": result, "pin_nets_by_component": by_comp, "component_meta": comp_meta,
            "diagnostics": diagnostics}


def sch_pcb_pin_net_consistency(ir: dict[str, Any], designator: str, board: str | None = None) -> dict[str, Any]:
    """原理图引脚网络 vs PCB 焊盘网络逐引脚对照（板级隔离 + component_id 身份 + 顺序无关）。

    修复跨板/顺序依赖：按 board_uuid 隔离、以 component_id 确定器件身份、焊盘按 num 聚合为网络集合
    （禁止同位号同引脚静默覆盖）；同一组对象任意重排结果不变。多板同位号/重复器件/身份不明 → 保守 INCONCLUSIVE。
    区分三种事实：网络名相同 / 连通分区相同 / 完整引脚拓扑等价（后者需器件 pin-pad 映射）。
    """
    pn = extract_pin_nets(ir)
    by_comp = pn["pin_nets_by_component"]
    sch_comps = [c for c in ir.get("schematics", {}).get("components", [])
                 if c.get("designator") == designator and c.get("kind") == "device"]
    pcb_comps = ir.get("pcb", {}).get("components", [])
    all_pads = ir.get("pcb", {}).get("pads", [])

    def _inconclusive(reason, **extra):
        return {"designator": designator, "overall": "inconclusive", "reason": reason,
                "connectivity_consistent": None, "pins": [], "mismatch_count": 0, "inconclusive_count": 0,
                "diagnostics": pn["diagnostics"], **extra,
                "semantics": "pin_level_connectivity（板级隔离+component_id 身份；网络名相同≠完整拓扑等价）"}

    if board:
        sch_cands = [c for c in sch_comps if c.get("board_uuid") == board]
    else:
        sch_cands = sch_comps
    if not sch_cands:
        return _inconclusive("sch_component_not_found")
    sch_boards = {c.get("board_uuid") for c in sch_cands}
    if len(sch_boards) > 1 and not board:
        return _inconclusive("ambiguous_identity_multi_board", boards=sorted(b for b in sch_boards if b))
    sch_comp = sch_cands[0]
    sch_board = sch_comp.get("board_uuid")
    sch_pins = by_comp.get(sch_comp.get("id"), {})
    # PCB 器件身份：同位号 + 同板，component_id 唯一
    pcb_cands = [c for c in pcb_comps if c.get("designator") == designator and c.get("board_uuid") == sch_board]
    if len(pcb_cands) != 1:
        return _inconclusive("ambiguous_or_missing_pcb_identity", pcb_candidate_count=len(pcb_cands))
    pcb_comp = pcb_cands[0]
    # 焊盘按 component_id 过滤，按 num 聚合网络集合（顺序无关，禁止静默覆盖）
    pad_nets: dict[str, set] = {}
    for p in all_pads:
        if p.get("component_id") == pcb_comp.get("id"):
            pad_nets.setdefault(str(p.get("num")), set()).add(p.get("net_name"))
    ambiguous_pads = {num for num, nets in pad_nets.items() if len({n for n in nets if n}) > 1}

    pins, mismatches, inconclusive = [], [], []
    for num, entry in sorted(sch_pins.items()):
        sch_net = entry.get("net")
        nets = pad_nets.get(num, set())
        real_nets = {n for n in nets if n}
        pcb_net = next(iter(real_nets)) if len(real_nets) == 1 else None
        st = entry.get("status")
        if num in ambiguous_pads:
            item = {"pin": num, "sch_net": sch_net, "pcb_nets": sorted(real_nets), "status": "inconclusive", "sch_status": "ambiguous_pad"}
            inconclusive.append(item)
        elif st in ("ambiguous_net", "no_net_source"):
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "inconclusive", "sch_status": st}
            inconclusive.append(item)
        elif st == "nc":
            item = {"pin": num, "sch_net": None, "pcb_net": pcb_net, "status": "nc"}
        elif sch_net is not None and pcb_net is not None and sch_net != pcb_net:
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "mismatch"}
            mismatches.append(item)
        elif sch_net is None or pcb_net is None:
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "inconclusive", "sch_status": "missing_side"}
            inconclusive.append(item)
        else:
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "consistent"}
        pins.append(item)
    # 连通多重集（顺序无关）：sch 解析网络 vs PCB 焊盘网络
    sch_nets = sorted(e["net"] for e in sch_pins.values() if e.get("net"))
    pcb_nets = sorted(n for nets in pad_nets.values() for n in nets if n)
    connectivity_consistent = sch_nets == pcb_nets
    # TD-004：数学确定的集合矛盾——已知 sch 网络在 PCB 焊盘中缺失/数量不足，
    # 即使存在未知引脚也构成确证冲突（未知项不能掩盖已确证的局部错误）。
    sch_known_counter = Counter(sch_nets)
    pcb_counter = Counter(pcb_nets)
    set_contradiction = any(n > pcb_counter.get(net, 0) for net, n in sch_known_counter.items())

    if not sch_pins:
        overall, reason = "inconclusive", "no_sch_pins"
    elif ambiguous_pads:
        overall, reason = "inconclusive", "ambiguous_pad_net"
    elif mismatches and not connectivity_consistent:
        # 逐引脚已知网络确证不同，且连通多重集不一致 → 真实接错（FAIL）。
        overall, reason = "mismatch", "confirmed_pin_net_mismatch"
    elif set_contradiction:
        # 部分引脚未知，但已知 sch 网络在 PCB 侧数学确定缺失 → 仍判确证冲突。
        overall, reason = "mismatch", "known_sch_net_absent_in_pcb"
    elif inconclusive:
        # 存在未知引脚且无确证冲突 → 证据不足，不得判确认接错（INCONCLUSIVE）。
        overall, reason = "inconclusive", "insufficient_pin_net_evidence"
    elif mismatches:
        # 连通多重集相同但号映射不符：pin-pad 映射未证实，不武断判 FAIL。
        overall, reason = "inconclusive", "equal_multiset_mapping_unverified"
    elif connectivity_consistent:
        overall, reason = "consistent", "pin_net_consistent"
    else:
        overall, reason = "inconclusive", "pin_net_unverified"

    coverage_status = "full" if sch_pins and not inconclusive and not ambiguous_pads else (
        "partial" if sch_pins else "unknown")
    return {
        "designator": designator,
        "board_uuid": sch_board,
        "sch_component_id": sch_comp.get("id"),
        "pcb_component_id": pcb_comp.get("id"),
        "overall": overall,
        "reason": reason,
        "connectivity_consistent": connectivity_consistent,
        "pins": pins,
        "mismatch_count": len(mismatches),
        "inconclusive_count": len(inconclusive),
        # TD-004 结构化证据：确证冲突 / 未决引脚 / 覆盖状态 / 集合矛盾标记。
        "confirmed_mismatches": mismatches,
        "inconclusive_pins": inconclusive,
        "set_contradiction": set_contradiction,
        "coverage_status": coverage_status,
        "evidence_sources": {"sch_resolved_pins": len(sch_nets), "sch_unknown_pins": len(inconclusive),
                             "pcb_pads_with_net": len(pcb_nets)},
        "diagnostics": pn["diagnostics"],
        "semantics": "pin_level_connectivity（板级隔离+component_id 身份+集合聚合，顺序无关；网络名相同≠完整拓扑等价）；"
                     "证据不足→INCONCLUSIVE，确证冲突/数学集合矛盾→mismatch，未知项不掩盖已确证错误",
    }
