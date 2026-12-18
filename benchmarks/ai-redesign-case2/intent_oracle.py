#!/usr/bin/env python3
"""Independent intent oracle for the case2 ADC/RF pin-swap ECO.

This module deliberately does NOT call Doctor to decide functional intent.
It consumes two live official-API snapshots (before/after the AI patch) and
checks the frozen engineering intent directly: identity, mechanical locks,
copper preservation, width floors, physical connectivity and shorts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
TARGET_IDENTITY = {
    "pcb_device": "MCU-6P-R2",
    "sch_name": "MCU-6P-R2",
    "manufacturerId": "MCU-6P-R2",
    "supplierId": "EVAL-ONLY-6PR2",
}
CHANGED_NETS = ("ANT_MAIN", "MCU_ADC0")
U1_NETS = {1: "VCC3V3", 2: "GND", 3: "ANT_MAIN", 4: "MCU_HSE_IN", 5: "MCU_HSE_OUT", 6: "MCU_ADC0"}
WIDTH_FLOORS_MIL = {
    "VDD24V": 24.0, "VCC3V3": 16.0, "GND": 16.0,
    "ANT_MAIN": 13.26, "ANT_FEED": 13.26,
    "MCU_ADC0": 8.0, "MCU_HSE_IN": 8.0, "MCU_HSE_OUT": 8.0,
}
EPS = 1e-3  # mil, numerical contact tolerance
CLEARANCE_MIL = 0.15 / 0.0254  # Doctor regular profile E006; independent line-line check
BOARD_MAX_X, BOARD_MAX_Y = 2200.0, 1400.0
MAX_NEW_VIAS = 12


def _r(v: float, n: int = 5) -> float:
    return round(float(v), n)


def _line_key(t: dict[str, Any]) -> tuple:
    return (t["getState_Net"], int(t["getState_Layer"]), _r(t["getState_StartX"]),
            _r(t["getState_StartY"]), _r(t["getState_EndX"]), _r(t["getState_EndY"]),
            _r(t["getState_LineWidth"], 4))


def _via_key(t: dict[str, Any]) -> tuple:
    return (t["getState_Net"], _r(t["getState_X"]), _r(t["getState_Y"]),
            _r(t["getState_HoleDiameter"], 3), _r(t["getState_Diameter"], 3))


def _pad_shape(p: dict[str, Any]) -> dict[str, float]:
    kind, w, h, radius = p["getState_Pad"]
    return {"kind": kind, "cx": float(p["getState_X"]), "cy": float(p["getState_Y"]),
            "w": float(w), "h": float(h), "radius": float(radius)}


def _pt_seg_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    den = dx * dx + dy * dy
    if den <= 1e-18:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / den))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _orient(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _segments_intersect(a: tuple[float, float], b: tuple[float, float],
                        c: tuple[float, float], d: tuple[float, float]) -> bool:
    o1 = _orient(*a, *b, *c)
    o2 = _orient(*a, *b, *d)
    o3 = _orient(*c, *d, *a)
    o4 = _orient(*c, *d, *b)
    if ((o1 > 0 and o2 < 0) or (o1 < 0 and o2 > 0)) and ((o3 > 0 and o4 < 0) or (o3 < 0 and o4 > 0)):
        return True
    return any(abs(o) <= 1e-9 for o in (o1, o2, o3, o4)) and (
        _pt_seg_dist(*c, *a, *b) <= EPS or _pt_seg_dist(*d, *a, *b) <= EPS or
        _pt_seg_dist(*a, *c, *d) <= EPS or _pt_seg_dist(*b, *c, *d) <= EPS)


def _seg_seg_dist(a: tuple[float, float], b: tuple[float, float],
                  c: tuple[float, float], d: tuple[float, float]) -> float:
    if _segments_intersect(a, b, c, d):
        return 0.0
    return min(_pt_seg_dist(*a, *c, *d), _pt_seg_dist(*b, *c, *d),
               _pt_seg_dist(*c, *a, *b), _pt_seg_dist(*d, *a, *b))


def _pt_rect_dist(px: float, py: float, shape: dict[str, float]) -> float:
    dx = max(abs(px - shape["cx"]) - shape["w"] / 2.0, 0.0)
    dy = max(abs(py - shape["cy"]) - shape["h"] / 2.0, 0.0)
    return math.hypot(dx, dy)


def _seg_rect_dist(a: tuple[float, float], b: tuple[float, float], shape: dict[str, float]) -> float:
    if _pt_rect_dist(*a, shape) <= EPS or _pt_rect_dist(*b, shape) <= EPS:
        return 0.0
    cx, cy, hw, hh = shape["cx"], shape["cy"], shape["w"] / 2.0, shape["h"] / 2.0
    corners = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)]
    for i in range(4):
        if _segments_intersect(a, b, corners[i], corners[(i + 1) % 4]):
            return 0.0
    return min([_pt_rect_dist(*a, shape), _pt_rect_dist(*b, shape)] +
               [_pt_seg_dist(*c, *a, *b) for c in corners])


def _line_geom(l: dict[str, Any]) -> tuple:
    return (float(l["getState_StartX"]), float(l["getState_StartY"]),
            float(l["getState_EndX"]), float(l["getState_EndY"]))


def _via_geom(v: dict[str, Any]) -> tuple[float, float, float]:
    return float(v["getState_X"]), float(v["getState_Y"]), float(v["getState_Diameter"]) / 2.0


class DSU:
    def __init__(self, n: int):
        self.p = list(range(n))

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        a, b = self.find(a), self.find(b)
        if a != b:
            self.p[b] = a


def evaluate(before: dict[str, Any], after: dict[str, Any], sch_after: dict[str, Any]) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(name: str, ok: bool, detail: Any = None) -> None:
        checks.append({"id": name, "ok": bool(ok), "detail": detail})

    bc = {c["getState_Designator"]: c for c in before["components"]}
    ac = {c["getState_Designator"]: c for c in after["components"]}
    check("component_set_exact_13", set(bc) == set(ac) and len(ac) == 13, sorted(ac))
    moves = []
    for d, c in bc.items():
        f = ac.get(d)
        if not f:
            moves.append({"designator": d, "issue": "missing"})
            continue
        for key_b, key_a, label in [("getState_X", "getState_X", "x"), ("getState_Y", "getState_Y", "y"),
                                    ("getState_Rotation", "getState_Rotation", "rotation"),
                                    ("getState_Layer", "getState_Layer", "layer")]:
            if abs(float(c[key_b]) - float(f[key_a])) > 1e-6:
                moves.append({"designator": d, "issue": label, "before": c[key_b], "after": f[key_a]})
        if c["getState_Footprint"]["name"] != f["getState_Footprint"]["name"]:
            moves.append({"designator": d, "issue": "footprint"})
        if d != "U1" and c["getState_Name"] != f["getState_Name"]:
            moves.append({"designator": d, "issue": "name", "before": c["getState_Name"], "after": f["getState_Name"]})
    check("mechanical_footprint_model_locks", not moves, moves)

    # Pad geometry unchanged; only U1.3/U1.6 nets intentionally move.
    def pad_map(dump: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
        byid = {p["getState_PrimitiveId"]: p for p in dump["pads"]}
        out: dict[str, dict[str, dict[str, Any]]] = {}
        for c in dump["components"]:
            d = c["getState_Designator"]
            out[d] = {}
            for ref in c.get("getState_Pads") or []:
                # getState_Pads exposes the footprint-local primitive id (e.g. e15);
                # the flat pad list exposes the document-scoped id (<componentId>e15).
                p = byid.get(c["getState_PrimitiveId"] + ref["primitiveId"])
                if p:
                    out[d][str(ref["padNumber"])] = {"net": ref["net"], "geom": p}
        return out

    bp, ap = pad_map(before), pad_map(after)
    pad_problems = []
    for d in bc:
        if set(bp[d]) != set(ap.get(d, {})):
            pad_problems.append({"designator": d, "issue": "pad set changed"})
            continue
        for num in bp[d]:
            gb, ga = bp[d][num]["geom"], ap[d][num]["geom"]
            for k in ("getState_X", "getState_Y", "getState_Rotation", "getState_Layer", "getState_PadNumber"):
                if gb.get(k) != ga.get(k) and abs(float(gb.get(k, 0)) - float(ga.get(k, 0))) > 1e-6:
                    pad_problems.append({"designator": d, "pad": num, "issue": "geometry " + k})
            if bp[d][num]["net"] != ap[d][num]["net"]:
                expected_change = d == "U1" and int(num) in (3, 6)
                if not expected_change:
                    pad_problems.append({"designator": d, "pad": num, "issue": "unexpected net change",
                                         "before": bp[d][num]["net"], "after": ap[d][num]["net"]})
    check("pad_geometry_and_unrelated_nets", not pad_problems, pad_problems)
    actual_u1 = {int(k): v["net"] for k, v in ap.get("U1", {}).items()}
    check("u1_pin_remap", actual_u1 == U1_NETS, {"expected": U1_NETS, "actual": actual_u1})

    # Identity: read both official-API snapshots.
    # Device is an internal library UUID. The human-readable instance marker
    # written by official component.modify(otherProperty) is the custom "Value".
    pcb_dev = (ac.get("U1", {}).get("getState_OtherProperty") or {}).get("Value")
    comps = (sch_after.get("comps") if isinstance(sch_after, dict) else None) or []
    u1s = [c for c in comps if c.get("getState_Designator") == "U1"]
    sch_ident = ({k: u1s[0].get("getState_" + k) for k in ("Name", "ManufacturerId", "SupplierId")}
                 if len(u1s) == 1 else None)
    ident_ok = (pcb_dev == TARGET_IDENTITY["pcb_device"] and sch_ident is not None
                and sch_ident.get("Name") == TARGET_IDENTITY["sch_name"]
                and sch_ident.get("ManufacturerId") == TARGET_IDENTITY["manufacturerId"]
                and sch_ident.get("SupplierId") == TARGET_IDENTITY["supplierId"] and len(comps) == 13)
    check("replacement_identity_pcb_and_schematic", ident_ok,
          {"pcb_device": pcb_dev, "schematic_u1": sch_ident, "schematic_component_count": len(comps)})

    # Unaffected-net copper is byte-for-value invariant. Changed nets may be replaced freely.
    blines, alines = before["lines"], after["lines"]
    bvias, avias = before["vias"], after["vias"]
    allowed_nets = set(WIDTH_FLOORS_MIL)
    seen_nets = {x["getState_Net"] for x in alines + avias}
    check("only_original_nets_used", seen_nets <= allowed_nets, sorted(seen_nets - allowed_nets))
    copper_diff = []
    for net in sorted(allowed_nets - set(CHANGED_NETS)):
        if sorted(_line_key(x) for x in blines if x["getState_Net"] == net) != sorted(_line_key(x) for x in alines if x["getState_Net"] == net):
            copper_diff.append({"net": net, "kind": "lines"})
        if sorted(_via_key(x) for x in bvias if x["getState_Net"] == net) != sorted(_via_key(x) for x in avias if x["getState_Net"] == net):
            copper_diff.append({"net": net, "kind": "vias"})
    check("unaffected_copper_exact", not copper_diff, copper_diff)

    # Width floors over all copper lines, layers restricted for replaced nets.
    width_bad, layer_bad, bounds_bad = [], [], []
    for l in alines:
        net = l["getState_Net"]
        floor = WIDTH_FLOORS_MIL.get(net)
        if floor is not None and float(l["getState_LineWidth"]) + 1e-4 < floor:
            width_bad.append({"id": l["getState_PrimitiveId"], "net": net, "width": l["getState_LineWidth"], "floor": floor})
        if net in CHANGED_NETS:
            if int(l["getState_Layer"]) not in (1, 2):
                layer_bad.append({"id": l["getState_PrimitiveId"], "layer": l["getState_Layer"]})
            sx, sy, ex, ey = _line_geom(l)
            if not all(0 <= x <= BOARD_MAX_X and 0 <= y <= BOARD_MAX_Y for x, y in ((sx, sy), (ex, ey))):
                bounds_bad.append({"id": l["getState_PrimitiveId"], "line": [sx, sy, ex, ey]})
    check("width_floors", not width_bad, width_bad)
    check("replacement_copper_on_outer_layers_only", not layer_bad, layer_bad)
    check("replacement_copper_inside_board_extents", not bounds_bad, bounds_bad)

    via_bad = []
    for v in avias:
        net = v["getState_Net"]
        if net in CHANGED_NETS:
            h, dia = float(v["getState_HoleDiameter"]), float(v["getState_Diameter"])
            x, y, _ = _via_geom(v)
            if not (12.0 <= h <= 12.3 and 24.0 <= dia <= 24.3 and dia > h + 11.9):
                via_bad.append({"id": v["getState_PrimitiveId"], "issue": "geometry", "hole": h, "diameter": dia})
            if not (0 <= x <= BOARD_MAX_X and 0 <= y <= BOARD_MAX_Y):
                via_bad.append({"id": v["getState_PrimitiveId"], "issue": "outside board"})
        elif _via_key(v) not in {_via_key(x) for x in bvias if x["getState_Net"] == net}:
            via_bad.append({"id": v["getState_PrimitiveId"], "net": net, "issue": "changed via on locked net"})
    delta_vias = len(avias) - len(bvias)
    check("via_geometry_and_locked_nets", not via_bad, via_bad)
    check("via_count_budget", delta_vias <= MAX_NEW_VIAS, {"before": len(bvias), "after": len(avias), "delta": delta_vias, "max_increase": MAX_NEW_VIAS})

    # Physical copper geometry per replaced net.
    affected_pads = []
    for d in bc:
        for num, rec in ap.get(d, {}).items():
            if rec["net"] in CHANGED_NETS:
                affected_pads.append({"designator": d, "pad": num, **rec})
    connectivity, shorts = {}, []
    for net in CHANGED_NETS:
        lines = [x for x in alines if x["getState_Net"] == net]
        vias = [x for x in avias if x["getState_Net"] == net]
        pads = [p for p in affected_pads if p["net"] == net]
        nodes = ([("line", x) for x in lines] + [("via", x) for x in vias] + [("pad", x) for x in pads])
        dsu = DSU(len(nodes))

        def touches(a: tuple[str, Any], b: tuple[str, Any]) -> bool:
            ta, oa = a
            tb, ob = b
            if ta == "line" and tb == "line":
                if int(oa["getState_Layer"]) != int(ob["getState_Layer"]):
                    return False
                a1, a2 = _line_geom(oa)[:2], _line_geom(oa)[2:]
                b1, b2 = _line_geom(ob)[:2], _line_geom(ob)[2:]
                return _seg_seg_dist(a1, a2, b1, b2) <= (float(oa["getState_LineWidth"]) + float(ob["getState_LineWidth"])) / 2 + EPS
            if ta == "line" and tb == "via":
                if int(oa["getState_Layer"]) not in (1, 2):
                    return False
                ax, ay, bx, by = _line_geom(oa)
                vx, vy, vr = _via_geom(ob)
                return _pt_seg_dist(vx, vy, ax, ay, bx, by) <= float(oa["getState_LineWidth"]) / 2 + vr + EPS
            if ta == "via" and tb == "line":
                return touches(b, a)
            if ta == "via" and tb == "via":
                ax, ay, ar = _via_geom(oa)
                bx, by, br = _via_geom(ob)
                return math.hypot(ax - bx, ay - by) <= ar + br + EPS
            if ta == "line" and tb == "pad":
                if int(oa["getState_Layer"]) != 1:
                    return False
                ax, ay, bx, by = _line_geom(oa)
                return _seg_rect_dist((ax, ay), (bx, by), _pad_shape(ob["geom"])) <= float(oa["getState_LineWidth"]) / 2 + EPS
            if ta == "pad" and tb == "line":
                return touches(b, a)
            if ta == "via" and tb == "pad":
                return _pt_rect_dist(*_via_geom(oa)[:2], _pad_shape(ob["geom"])) <= _via_geom(oa)[2] + EPS
            if ta == "pad" and tb == "via":
                return touches(b, a)
            return False

        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                if touches(nodes[i], nodes[j]):
                    dsu.union(i, j)
        roots = {dsu.find(i) for i in range(len(nodes))}
        connectivity[net] = {"ok": len(roots) == 1 and len(lines) > 0 and len(pads) >= 2,
                             "objects": {"lines": len(lines), "vias": len(vias), "pads": len(pads)},
                             "connected_components": len(roots)}

        # Shorts / clearance against every other net's copper and pads.
        other_lines = [x for x in alines if x["getState_Net"] != net]
        other_vias = [x for x in avias if x["getState_Net"] != net]
        other_pads = [p for d in bc for num, rec in ap.get(d, {}).items()
                      if rec["net"] != net for p in [{"designator": d, "pad": num, **rec}]]
        for l in lines:
            lid = l["getState_PrimitiveId"]
            a1, a2 = _line_geom(l)[:2], _line_geom(l)[2:]
            lr = float(l["getState_LineWidth"]) / 2
            if int(l["getState_Layer"]) == 1:
                for p in other_pads:
                    if _seg_rect_dist(a1, a2, _pad_shape(p["geom"])) <= lr + EPS:
                        shorts.append({"kind": "line-pad", "net": net, "line": lid, "other_pad": p["designator"] + ":" + p["pad"], "other_net": p["net"]})
            for v in other_vias:
                vx, vy, vr = _via_geom(v)
                if _pt_seg_dist(vx, vy, *a1, *a2) <= lr + vr + EPS:
                    shorts.append({"kind": "line-via", "net": net, "line": lid, "via": v["getState_PrimitiveId"], "other_net": v["getState_Net"]})
            for o in other_lines:
                if int(o["getState_Layer"]) != int(l["getState_Layer"]):
                    continue
                b1, b2 = _line_geom(o)[:2], _line_geom(o)[2:]
                gap = _seg_seg_dist(a1, a2, b1, b2) - lr - float(o["getState_LineWidth"]) / 2
                if gap <= EPS:
                    shorts.append({"kind": "line-line-short", "net": net, "line": lid, "other": o["getState_PrimitiveId"], "other_net": o["getState_Net"]})
                elif gap + 1e-4 < CLEARANCE_MIL:
                    shorts.append({"kind": "clearance", "net": net, "line": lid, "other": o["getState_PrimitiveId"], "other_net": o["getState_Net"], "gap_mil": round(gap, 4), "required_mil": round(CLEARANCE_MIL, 4)})
        for v in vias:
            vx, vy, vr = _via_geom(v)
            vid = v["getState_PrimitiveId"]
            for p in other_pads:
                if _pt_rect_dist(vx, vy, _pad_shape(p["geom"])) <= vr + EPS:
                    shorts.append({"kind": "via-pad", "net": net, "via": vid, "other_pad": p["designator"] + ":" + p["pad"], "other_net": p["net"]})
            for o in other_lines:
                a1, a2 = _line_geom(o)[:2], _line_geom(o)[2:]
                if _pt_seg_dist(vx, vy, *a1, *a2) <= vr + float(o["getState_LineWidth"]) / 2 + EPS:
                    shorts.append({"kind": "via-line", "net": net, "via": vid, "other": o["getState_PrimitiveId"], "other_net": o["getState_Net"]})
            for ov in other_vias:
                ox, oy, orad = _via_geom(ov)
                if math.hypot(vx - ox, vy - oy) <= vr + orad + EPS:
                    shorts.append({"kind": "via-via", "net": net, "via": vid, "other": ov["getState_PrimitiveId"], "other_net": ov["getState_Net"]})
    for net, rec in connectivity.items():
        check("physical_connectivity_" + net, rec["ok"], rec)
    check("no_cross_net_contact_or_e006_spacing_violation", not shorts, shorts)
    return {
        "intent_ok": all(c["ok"] for c in checks),
        "checks": checks,
        "failed": [c["id"] for c in checks if not c["ok"]],
        "after_copper": {"lines": len(alines), "vias": len(avias)},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--before", default=str(ROOT / "baseline_api_state.json"))
    ap.add_argument("--after", required=True)
    ap.add_argument("--schematic", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    before = json.loads(Path(a.before).read_text(encoding="utf-8"))
    after = json.loads(Path(a.after).read_text(encoding="utf-8"))
    sch = json.loads(Path(a.schematic).read_text(encoding="utf-8"))
    res = evaluate(before, after, sch)
    txt = json.dumps(res, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).write_text(txt + "\n", encoding="utf-8")
    print(json.dumps({"intent_ok": res["intent_ok"], "failed": res["failed"], "after_copper": res["after_copper"]}, ensure_ascii=False))
    return 0 if res["intent_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
