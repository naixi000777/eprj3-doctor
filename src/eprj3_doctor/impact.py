"""RC3 M4：修改影响分析（可靠子集，基于 PCB 焊盘网络拓扑）。

给定一个器件，计算其直接关联网络、共享这些网络的其它器件、以及网络上的走线/过孔，
用于「修改某器件会影响哪些网络与器件」的结构化影响范围。仅用已解析的 PCB pad/track
网络归属，不猜测未建模连接；无网络对象/机械焊盘显式排除。

另提供板级网络存在性 sch/PCB 对照（哪些网络仅在原理图或仅在 PCB），作为引脚级
完整映射交付前的可靠子集；完整 Component→Pin→Net→Pad→Track 映射为后续项。
"""

from __future__ import annotations

from typing import Any


def _scope_key(obj: dict[str, Any]) -> str | None:
    """板/文档作用域键：已确认板优先，否则 PCB 文档；旧 IR 无作用域返回 None。"""
    return obj.get("board_uuid") or obj.get("pcb_uuid") or None


def _component_by_designator(
    ir: dict[str, Any], designator: str, board: str | None = None
) -> tuple[dict[str, Any] | None, str]:
    """严格解析目标器件：未知板不回退全局，多候选未指定板返回 ambiguous。"""
    from .component_review import _resolve_board_uuid

    pcb = ir.get("pcb", {})
    docs = [d for d in (pcb.get("documents", []) or []) if isinstance(d, dict)]
    cands = [c for c in pcb.get("components", []) if c.get("designator") == designator]
    if board:
        if not isinstance(board, str):
            return None, "not_found"
        if docs:
            board_uuid = _resolve_board_uuid(docs, board)
            if board_uuid is None:
                return None, "not_found"
            doc_uuids = {
                d.get("uuid") for d in docs
                if (d.get("board_uuid") or d.get("uuid")) == board_uuid and d.get("uuid")
            }
            doc_titles = {
                d.get("title") for d in docs
                if (d.get("board_uuid") or d.get("uuid")) == board_uuid and d.get("title")
            }
            cands = [
                c for c in cands
                if _scope_key(c) == board_uuid
                or c.get("pcb_uuid") in doc_uuids
                or c.get("pcb") in doc_titles
            ]
        else:
            # 无文档元数据的合成 IR：仅允许精确匹配已给出的板/文档标识，绝不回退全局。
            cands = [
                c for c in cands
                if c.get("board_uuid") == board
                or c.get("pcb") == board
                or c.get("pcb_uuid") == board
            ]
        if not cands:
            return None, "not_found"
    if not cands:
        return None, "component_not_found"
    if len(cands) > 1:
        return None, "ambiguous"
    return cands[0], "ok"


def analyze_impact(ir: dict[str, Any], designator: str, board: str | None = None) -> dict[str, Any]:
    """器件修改影响范围：关联网络 + 共网器件 + 走线/过孔统计。"""
    comp, status = _component_by_designator(ir, designator, board)
    if comp is None:
        return {"found": False, "designator": designator, "reason": status}
    pcb = ir.get("pcb", {})
    pads = pcb.get("pads", [])
    tracks = pcb.get("tracks", [])
    components = pcb.get("components", [])
    target_scope = _scope_key(comp)

    def _in_target_scope(obj: dict[str, Any]) -> bool:
        scope = _scope_key(obj)
        # 旧合成 IR 的对象可能未携带作用域：无作用域对象仅在目标 IR 同样缺少作用域或
        # 兼容历史合成样例时参与；真实解析 IR 的所有焊盘/走线均带作用域，按板严格隔离。
        return scope is None or target_scope is None or scope == target_scope

    scoped_components = [c for c in components if _in_target_scope(c)]
    my_pads = [
        p for p in pads
        if p.get("component_id") == comp.get("id") and _in_target_scope(p)
    ]
    nets = sorted({p.get("net_name") for p in my_pads if p.get("net_name")})
    # 每个网络的共网器件与走线统计
    net_info = []
    affected_components: set[str] = set()
    for net in nets:
        net_pads = [p for p in pads if p.get("net_name") == net and _in_target_scope(p)]
        comp_ids = {p.get("component_id") for p in net_pads if p.get("component_id")}
        others = []
        for c in scoped_components:
            if c.get("id") in comp_ids and c.get("id") != comp.get("id") and c.get("designator"):
                others.append(c["designator"])
                affected_components.add(c["designator"])
        net_tracks = [t for t in tracks if t.get("net_name") == net and _in_target_scope(t)]
        net_info.append({
            "net": net,
            "pad_count": len(net_pads),
            "track_count": sum(1 for t in net_tracks if t.get("type") in ("LINE", "ARC")),
            "via_count": sum(1 for t in net_tracks if t.get("type") == "VIA"),
            "connected_components": sorted(set(others)),
        })
    return {
        "found": True,
        "designator": designator,
        "component_id": comp.get("id"),
        "board_uuid": comp.get("board_uuid"),
        "pcb_uuid": comp.get("pcb_uuid"),
        "location": {"x_mm": comp.get("x_mm"), "y_mm": comp.get("y_mm"), "file": comp.get("file"), "line": comp.get("line")},
        "pad_count": len(my_pads),
        "nets": net_info,
        "affected_nets": nets,
        "affected_components": sorted(affected_components),
        "semantics": "pcb_pad_net_membership（已解析焊盘网络归属；未建模连接不猜测）",
    }


def net_presence_crosscheck(ir: dict[str, Any]) -> dict[str, Any]:
    """板级网络存在性 sch/PCB 对照（引脚级完整映射前的可靠子集）。"""
    nets = ir.get("nets", [])
    sch_only = sorted(n["name"] for n in nets if "schematic" in n.get("sources", []) and "pcb" not in n.get("sources", []))
    pcb_only = sorted(n["name"] for n in nets if "pcb" in n.get("sources", []) and "schematic" not in n.get("sources", []))
    both = sorted(n["name"] for n in nets if "pcb" in n.get("sources", []) and "schematic" in n.get("sources", []))
    return {
        "schematic_only_nets": sch_only,
        "pcb_only_nets": pcb_only,
        "both_nets": both,
        "counts": {"schematic_only": len(sch_only), "pcb_only": len(pcb_only), "both": len(both)},
        "semantics": "board_level_net_presence（非引脚级；完整 pin-net 映射为后续项）",
    }
