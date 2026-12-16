"""RC3 M4：修改影响分析（可靠子集，基于 PCB 焊盘网络拓扑）。

给定一个器件，计算其直接关联网络、共享这些网络的其它器件、以及网络上的走线/过孔，
用于「修改某器件会影响哪些网络与器件」的结构化影响范围。仅用已解析的 PCB pad/track
网络归属，不猜测未建模连接；无网络对象/机械焊盘显式排除。

另提供板级网络存在性 sch/PCB 对照（哪些网络仅在原理图或仅在 PCB），作为引脚级
完整映射交付前的可靠子集；完整 Component→Pin→Net→Pad→Track 映射为后续项。
"""

from __future__ import annotations

from typing import Any


def _component_by_designator(ir: dict[str, Any], designator: str, board: str | None = None) -> dict | None:
    comps = ir.get("pcb", {}).get("components", [])
    cands = [c for c in comps if c.get("designator") == designator]
    if board:
        cands = [c for c in cands if c.get("board_uuid") == board or c.get("pcb") == board] or cands
    return cands[0] if len(cands) == 1 else (cands[0] if cands else None)


def analyze_impact(ir: dict[str, Any], designator: str, board: str | None = None) -> dict[str, Any]:
    """器件修改影响范围：关联网络 + 共网器件 + 走线/过孔统计。"""
    comp = _component_by_designator(ir, designator, board)
    if comp is None:
        return {"found": False, "designator": designator, "reason": "component_not_found"}
    pads = ir.get("pcb", {}).get("pads", [])
    tracks = ir.get("pcb", {}).get("tracks", [])
    my_pads = [p for p in pads if p.get("component_id") == comp.get("id")]
    nets = sorted({p.get("net_name") for p in my_pads if p.get("net_name")})
    # 每个网络的共网器件与走线统计
    net_info = []
    affected_components: set[str] = set()
    for net in nets:
        net_pads = [p for p in pads if p.get("net_name") == net]
        comp_ids = {p.get("component_id") for p in net_pads if p.get("component_id")}
        others = []
        for c in ir.get("pcb", {}).get("components", []):
            if c.get("id") in comp_ids and c.get("id") != comp.get("id") and c.get("designator"):
                others.append(c["designator"])
                affected_components.add(c["designator"])
        net_tracks = [t for t in tracks if t.get("net_name") == net]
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