"""RC3 M4-3：引脚级电气拓扑可靠子集（原理图引脚→网络 + 原理图/PCB 连接一致性）。

基于页级 IR 的 pins/wire_lines/net_labels/ports/net_flag，用坐标并查集构建连通图，
把网络名从 net_flag/网络标签/端口传播到引脚。仅覆盖显式导线连接的单页可靠子集；
多页/层次/隐藏引脚/复杂连通保留 INCONCLUSIVE。

**禁止把网络名称相同简单视为完整电气拓扑等价**：本模块给出引脚级连接归属，
网络重命名（连通分区不变）与真实连接变化由连通分区指纹区分（见 fix_contract._net_fingerprints）。
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any


def _round_pt(x: Any, y: Any) -> tuple:
    return (round(float(x or 0), 3), round(float(y or 0), 3))


def _point_on_segment(point: tuple, a: tuple, b: tuple, *, eps: float = 0.001) -> bool:
    """点是否落在闭合线段 a-b 上（含端点）；坐标已 round(3)。"""
    px, py = point
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    if length == 0:
        return point == a
    # 到直线距离（叉积/长度）与投影参数双重检查，支持水平/垂直/斜线与 T 接。
    if abs(dx * (py - ay) - dy * (px - ax)) / length > eps:
        return False
    dot = (px - ax) * dx + (py - ay) * dy
    return -eps * length <= dot <= length * length + eps * length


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
    """提取每个器件引脚的网络归属（单页显式导线可靠子集）。

    几何模型：导线线段端点 union，并将落在任一线段上（含中部）的引脚/网络源/其它导线端点
    与线段端点 union。因此 T 接（端点落在另一线段中部）与中段挂接引脚均纳入连通图；
    纯交叉（两线均在内部相交且无端点/结点）不凭视觉交叉猜测连接。
    返回 {designator: {pin_number: {net, status}}}（legacy；板级判定用 by_component）。

    同一逻辑引脚（component_id + pin_number）可对应多条物理引脚记录（堆叠/重复编号）。
    聚合必须基于完整状态集合，而不是仅凭非空 nets 覆盖：
    - 纯 resolved（同一网络）→ resolved；纯 nc → nc；纯无网络源 → no_net_source；
    - 多网络/歧义候选 → ambiguous_net，保留排序后的全部 candidates；
    - resolved + ambiguous → ambiguous_net（歧义优先，候选并集）；
    - nc 与其它物理记录的非空网络/候选并存 → ambiguous_net
      且带 state_conflict/conflict 标记，供一致性判定确证冲突；
    - resolved + no_net_source → ambiguous_net（不洗成 resolved/consistent/full）。
    所有集合输出均排序，结果与物理记录输入顺序无关。
    """
    pages = ir.get("schematics", {}).get("pages", [])
    components = ir.get("schematics", {}).get("components", [])
    comp_by_id = {c.get("id"): c for c in components}
    by_comp: dict[str, dict] = {}      # component_id → {pin_number: entry}（板级隔离，不跨板合并）
    comp_meta: dict[str, dict] = {}    # component_id → {designator, board_uuid, page_uuid}
    diagnostics = {
        "pages": len(pages), "multi_page": len(pages) > 1,
        "geometry_model": "wire_segment_endpoint_and_interior_incidence_union",
        "t_junctions_supported": True, "mid_segment_pins_supported": True,
        "t_junction_count": 0, "mid_segment_pin_count": 0, "mid_segment_net_source_count": 0,
    }

    for page in pages:
        uf = _UF()
        # 导线端点连通，并保留线段用于 T 接/中段挂接几何判定。
        wire_segments: list[tuple[tuple, tuple]] = []
        for wl in page.get("wire_lines", []):
            if wl.get("kind") != "schematic_wire_line":
                continue
            a = _round_pt(wl.get("start_x_raw"), wl.get("start_y_raw"))
            b = _round_pt(wl.get("end_x_raw"), wl.get("end_y_raw"))
            uf.union(a, b)
            wire_segments.append((a, b))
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
        # 引脚节点
        pin_nodes = []
        for pin in page.get("pins", []):
            pt = _round_pt(pin.get("x_raw"), pin.get("y_raw"))
            pin_nodes.append((pin, pt))
        # T 接/中段挂接：把落入线段内部（非端点）的导线端点、引脚、网络源连到该线段。
        endpoints = {pt for seg in wire_segments for pt in seg}
        pin_points = {pt for _, pt in pin_nodes}
        source_points = set(net_sources)
        all_points = endpoints | pin_points | source_points
        t_junctions: set[tuple] = set()
        mid_segment_pins: set[tuple] = set()
        mid_segment_sources: set[tuple] = set()
        for pt in all_points:
            for a, b in wire_segments:
                if pt == a or pt == b:
                    continue
                if not _point_on_segment(pt, a, b):
                    continue
                uf.union(pt, a)
                if pt in endpoints:
                    t_junctions.add(pt)
                if pt in pin_points:
                    mid_segment_pins.add(pt)
                if pt in source_points:
                    mid_segment_sources.add(pt)
        diagnostics["t_junction_count"] += len(t_junctions)
        diagnostics["mid_segment_pin_count"] += len(mid_segment_pins)
        diagnostics["mid_segment_net_source_count"] += len(mid_segment_sources)
        for pt in all_points:
            uf.find(pt)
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
            # 同一逻辑引脚对应多个物理引脚记录时保留完整状态/网络/候选集合，禁止静默覆盖（顺序无关）。
            slot = by_comp.setdefault(cid, {}).setdefault(
                str(pin.get("pin_number")), {"nets": set(), "statuses": set(), "candidates": set()}
            )
            if entry["net"] is not None:
                slot["nets"].add(entry["net"])
            if entry["status"] == "ambiguous_net":
                slot["candidates"].update(entry.get("candidates") or ())
            slot["statuses"].add(entry["status"])
            comp_meta[cid] = {"designator": desig, "board_uuid": comp.get("board_uuid"), "page_uuid": comp.get("page_uuid")}
    # 归一每个 component_id 的引脚条目：完整状态集合决定结果，输出保持确定性顺序。
    for cid, pins in by_comp.items():
        for num, slot in pins.items():
            pins[num] = _normalize_pin_slot(slot["statuses"], slot["nets"], slot["candidates"])
    # legacy：按 designator 汇总（单板正确；多板同位号合并仅供旧接口，一致性判定走板级隔离）
    result: dict[str, dict] = {}
    for cid, pins in by_comp.items():
        desig = comp_meta[cid]["designator"]
        result.setdefault(desig, {}).update(pins)
    return {"pin_nets": result, "pin_nets_by_component": by_comp, "component_meta": comp_meta,
            "diagnostics": diagnostics}


def _normalize_pin_slot(statuses: set[str], nets: set[str], candidates: set[str]) -> dict[str, Any]:
    """把同一逻辑引脚的全部物理观察归一为顺序无关的确定性条目。

    nets 只保存 resolved 观察到的网络；candidates 保存 ambiguous_net 的候选。
    混合状态保守输出 ambiguous_net，只有纯 resolved
    （且仅一个网络）才可保持 resolved；NC 与非空网络并存另标确证内部冲突。
    """
    statuses = set(statuses)
    all_names = set(nets) | set(candidates)
    if statuses == {"resolved"}:
        if len(nets) == 1:
            return {"net": next(iter(nets)), "status": "resolved"}
        if len(nets) > 1:
            return {"net": None, "status": "ambiguous_net", "candidates": sorted(all_names)}
        return {"net": None, "status": "no_net_source"}
    if statuses == {"nc"}:
        if not all_names:
            return {"net": None, "status": "nc"}
        # 防御未来调用方传入带候选的纯 NC 状态：内部声明矛盾，不能当普通 NC 放行。
        return {"net": None, "status": "ambiguous_net", "candidates": sorted(all_names),
                "state_conflict": True, "conflict": "nc_with_net", "statuses": sorted(statuses)}
    if statuses == {"no_net_source"}:
        return {"net": None, "status": "no_net_source"}
    if statuses == {"ambiguous_net"}:
        return {"net": None, "status": "ambiguous_net", "candidates": sorted(all_names)}
    # 混合状态：至少两类物理观察。保留完整状态集合与候选并集。
    result: dict[str, Any] = {
        "net": None, "status": "ambiguous_net", "candidates": sorted(all_names),
        "statuses": sorted(statuses),
    }
    if "nc" in statuses and all_names:
        result["state_conflict"] = True
        result["conflict"] = "nc_with_net"
    return result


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
    board_docs = ir.get("pcb", {}).get("documents", []) or []

    def _inconclusive(reason, **extra):
        return {"designator": designator, "overall": "inconclusive", "reason": reason,
                "connectivity_consistent": None, "pins": [], "mismatch_count": 0, "inconclusive_count": 0,
                "confirmed_mismatches": [], "inconclusive_pins": [], "set_contradiction": False,
                "coverage_status": "unknown", "diagnostics": pn["diagnostics"], **extra,
                "semantics": "pin_level_connectivity（板级隔离+component_id 身份；网络名相同≠完整拓扑等价）"}

    # 板指定符可为板名/板 UUID/PCB 文档名/文档 UUID；统一解析为 board_uuid。
    selected_buuid = None
    if board:
        if board_docs:
            for doc in board_docs:
                if board in (doc.get("uuid"), doc.get("title"), doc.get("board_uuid")):
                    selected_buuid = doc.get("board_uuid") or doc.get("uuid")
                    break
            if selected_buuid is None:
                return _inconclusive("board_not_found", board=board)
        else:
            selected_buuid = board
        sch_cands = [c for c in sch_comps if c.get("board_uuid") == selected_buuid]
        if not sch_cands and len(board_docs) <= 1:
            # 单板原理图板关联丢失的唯一板安全推断（多板禁止）。
            sch_cands = [c for c in sch_comps if not c.get("board_uuid")]
    else:
        sch_cands = list(sch_comps)

    # 关键边界：过滤后必须恰一个原理图器件，重复/跨板同名绝不取第一个。
    if len(sch_cands) != 1:
        if not sch_cands:
            return _inconclusive("sch_component_not_found", board=board)
        return _inconclusive("ambiguous_identity", ambiguity_kind="duplicate_schematic_component",
                             board=board, sch_candidate_count=len(sch_cands),
                             sch_candidate_ids=sorted(str(c.get("id")) for c in sch_cands),
                             boards=sorted({b for b in (c.get("board_uuid") for c in sch_cands) if b}))
    sch_comp = sch_cands[0]
    sch_board = sch_comp.get("board_uuid") or (selected_buuid if board else None)
    sch_pins = by_comp.get(sch_comp.get("id"), {})
    # PCB 器件身份：同位号 + 同板，component_id 唯一
    pcb_cands = [c for c in pcb_comps if c.get("designator") == designator and c.get("board_uuid") == sch_board]
    if len(pcb_cands) != 1:
        return _inconclusive("ambiguous_or_missing_pcb_identity", pcb_candidate_count=len(pcb_cands),
                             board=board, board_uuid=sch_board)
    pcb_comp = pcb_cands[0]
    # 焊盘按 component_id 过滤，按 num 聚合网络集合（顺序无关，禁止静默覆盖）
    pad_nets: dict[str, set] = {}
    for p in all_pads:
        if p.get("component_id") == pcb_comp.get("id"):
            pad_nets.setdefault(str(p.get("num")), set()).add(p.get("net_name"))
    ambiguous_pads = {num for num, nets in pad_nets.items() if len({n for n in nets if n}) > 1}

    pins, mismatches, inconclusive, internal_conflicts = [], [], [], []
    for num, entry in sorted(sch_pins.items()):
        sch_net = entry.get("net")
        nets = pad_nets.get(num, set())
        real_nets = {n for n in nets if n}
        pcb_net = next(iter(real_nets)) if len(real_nets) == 1 else None
        st = entry.get("status")
        sch_candidates = sorted(set(entry.get("candidates") or ()))
        if entry.get("state_conflict") or st in ("mismatch", "state_conflict"):
            # 原理图侧同一逻辑引脚内部已确认矛盾（如 NC 与命名网络并存）：
            # 这是已确认冲突，不能被 PCB 侧歧义焊盘/其他未决引脚降级。
            detail = entry.get("conflict") or st
            conflict = {
                "pin": num, "sch_net": sch_net, "pcb_net": pcb_net,
                "pcb_nets": sorted(real_nets), "status": "mismatch",
                "sch_status": st, "sch_candidates": sch_candidates,
                "conflict": "internal_pin_state_conflict", "sch_conflict": detail,
            }
            internal_conflicts.append(conflict)
            mismatches.append(conflict)
            item = {
                "pin": num, "sch_net": sch_net, "pcb_net": pcb_net,
                "pcb_nets": sorted(real_nets), "status": "mismatch",
                "effective_status": "mismatch", "mismatch": True,
                "sch_status": st, "sch_candidates": sch_candidates,
                "conflict": "internal_pin_state_conflict", "sch_conflict": detail,
            }
        elif st == "nc":
            if real_nets:
                # 原理图显式 NC 但 PCB 焊盘实际有网络（即使同号焊盘有多个真实网络）：
                # 确证冲突（不是 unknown/跳过）。
                conflict = {"pin": num, "sch_net": None, "pcb_net": pcb_net, "status": "mismatch",
                            "sch_status": "nc", "conflict": "nc_with_pcb_net"}
                if len(real_nets) > 1:
                    conflict["pcb_nets"] = sorted(real_nets)
                mismatches.append(conflict)
                # 保留 pins[].status="nc" 作为原理图声明事实；冲突由 mismatch/effective_status 显式登记。
                item = {"pin": num, "sch_net": None, "pcb_net": pcb_net, "status": "nc",
                        "effective_status": "mismatch", "mismatch": True,
                        "sch_status": "nc", "conflict": "nc_with_pcb_net"}
                if len(real_nets) > 1:
                    item["pcb_nets"] = sorted(real_nets)
            else:
                item = {"pin": num, "sch_net": None, "pcb_net": None, "status": "nc"}
        elif num in ambiguous_pads:
            item = {"pin": num, "sch_net": sch_net, "pcb_nets": sorted(real_nets), "status": "inconclusive", "sch_status": "ambiguous_pad"}
            inconclusive.append(item)
        elif st in ("ambiguous_net", "no_net_source"):
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "inconclusive", "sch_status": st}
            if sch_candidates:
                item["sch_candidates"] = sch_candidates
            inconclusive.append(item)
        elif sch_net is not None and pcb_net is not None and sch_net != pcb_net:
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "mismatch"}
            mismatches.append(item)
        elif st == "resolved" and (sch_net is None or pcb_net is None):
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "inconclusive", "sch_status": "missing_side"}
            inconclusive.append(item)
        elif st != "resolved":
            item = {"pin": num, "sch_net": sch_net, "pcb_net": pcb_net, "status": "inconclusive", "sch_status": st or "unknown"}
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
    nc_conflicts = [m for m in mismatches if m.get("conflict") == "nc_with_pcb_net"]

    # 已确认冲突仅来自内部状态矛盾/显式 NC↔实网/数学集合矛盾，或逐引脚不符且
    # 连通多重集确实不同。普通逐引脚不符不能仅因另有歧义/未决项就被升级为 FAIL：
    # 完整等势互换时，第三引脚悬空或未知并不构成已确认错接。
    definite_conflict = bool(internal_conflicts or nc_conflicts or set_contradiction)
    multiset_conflict = bool(mismatches and not connectivity_consistent)
    confirmed_pin_conflict = definite_conflict or multiset_conflict
    if not sch_pins:
        overall, reason = "inconclusive", "no_sch_pins"
    elif confirmed_pin_conflict:
        # 仅由集合矛盾确证时保留既有细分原因；其余确证冲突仍使用通用原因。
        overall = "mismatch"
        if set_contradiction and not (internal_conflicts or nc_conflicts or multiset_conflict):
            reason = "known_sch_net_absent_in_pcb"
        else:
            reason = "confirmed_pin_net_mismatch"
    elif ambiguous_pads:
        overall, reason = "inconclusive", "ambiguous_pad_net"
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

    # 覆盖状态从真实未决/冲突集合推导：仅全部引脚有确证且一致才是 full。
    unresolved_pin_nums = sorted({str(p.get("pin")) for p in inconclusive})
    mismatch_pin_nums = sorted({str(p.get("pin")) for p in mismatches})
    coverage_status = (
        "unknown" if not sch_pins else
        "full" if overall == "consistent" and not inconclusive and not mismatches and not ambiguous_pads else
        "partial"
    )
    return {
        "designator": designator,
        "board": board,
        "board_uuid": sch_board,
        "sch_component_id": sch_comp.get("id"),
        "pcb_component_id": pcb_comp.get("id"),
        "overall": overall,
        "reason": reason,
        "connectivity_consistent": connectivity_consistent,
        "pins": pins,
        "mismatch_count": len(mismatches),
        "inconclusive_count": len(inconclusive),
        # TD-004/FIX-14 结构化证据：确证冲突 / NC 冲突 / 未决引脚 / 覆盖状态 / 集合矛盾标记。
        "confirmed_mismatches": mismatches,
        "nc_conflicts": nc_conflicts,
        "internal_conflicts": internal_conflicts,
        "inconclusive_pins": inconclusive,
        "unresolved_pins": unresolved_pin_nums,
        "mismatch_pins": mismatch_pin_nums,
        "set_contradiction": set_contradiction,
        "coverage_status": coverage_status,
        "evidence_sources": {"sch_resolved_pins": len(sch_nets), "sch_unknown_pins": len(inconclusive),
                             "pcb_pads_with_net": len(pcb_nets)},
        "diagnostics": pn["diagnostics"],
        "semantics": "pin_level_connectivity（板级隔离+component_id 身份+集合聚合，顺序无关；网络名相同≠完整拓扑等价）；"
                     "显式导线支持端点/T 接/中段挂接；证据不足→INCONCLUSIVE，确证冲突/NC-PCB 实网/数学集合矛盾→mismatch，"
                     "未知项不掩盖已确证错误；coverage full 仅在全部引脚确证一致时为真",
    }
