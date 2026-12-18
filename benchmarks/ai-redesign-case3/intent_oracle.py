#!/usr/bin/env python3
"""Independent geometry/intent oracle for the case3 P2 connector-shift ECO.

It consumes only after-the-fact official getter snapshots. It does not import
Doctor, does not call the official CLI, and does not trust model self-reports.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
CHANGED_NETS = ("IO13", "IO14", "IO27", "IO33")
P2_DELTA_X_MIL = 50.0
P2_TARGET = {"x": 1520.0, "y": 1710.0, "rotation": 0.0, "layer": 1}
P2_PIN_NETS = {"1": "IO13", "2": "IO14", "3": "IO27", "4": "IO33"}
WIDTH_FLOORS_MIL = {"IO13": 10.0, "IO14": 10.0, "IO27": 10.0, "IO33": 10.0}
BOARD_MIN_X, BOARD_MAX_X = 0.0, 2559.0
BOARD_MIN_Y, BOARD_MAX_Y = 0.0, 1772.0
CLEARANCE_MIL = 0.15 / 0.0254
EPS = 1e-3
TOL = 1e-3


def _r(v: float, n: int = 5) -> float:
    return round(float(v), n)


def _line_key(t: dict[str, Any]) -> tuple:
    return (t["getState_Net"], int(t["getState_Layer"]), _r(t["getState_StartX"]), _r(t["getState_StartY"]),
            _r(t["getState_EndX"]), _r(t["getState_EndY"]), _r(t["getState_LineWidth"], 4))


def _via_key(t: dict[str, Any]) -> tuple:
    return (t["getState_Net"], _r(t["getState_X"]), _r(t["getState_Y"]),
            _r(t["getState_HoleDiameter"], 3), _r(t["getState_Diameter"], 3))


def _pt_seg_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    den = dx * dx + dy * dy
    if den <= 1e-18:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / den))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _orient(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_intersect(a: tuple[float, float], b: tuple[float, float],
                         c: tuple[float, float], d: tuple[float, float]) -> bool:
    o1, o2 = _orient(a, b, c), _orient(a, b, d)
    o3, o4 = _orient(c, d, a), _orient(c, d, b)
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


def _pad_shape(p: dict[str, Any]) -> dict[str, Any]:
    kind, *rest = p["getState_Pad"]
    cx, cy = float(p["getState_X"]), float(p["getState_Y"])
    if kind == "POLYGON":
        flat = [v for v in rest[0] if isinstance(v, (int, float))]
        xs, ys = flat[0::2], flat[1::2]
        return {"kind": "rect", "cx": (min(xs) + max(xs)) / 2, "cy": (min(ys) + max(ys)) / 2,
                "w": max(xs) - min(xs), "h": max(ys) - min(ys)}
    w, h = float(rest[0]), float(rest[1])
    if kind in ("ELLIPSE", "OVAL") and abs(w - h) <= 1e-6:
        return {"kind": "circle", "cx": cx, "cy": cy, "w": w, "h": h, "r": w / 2.0}
    # Rectangles are exact for RECT. For non-circular special shapes the bounding
    # box is a conservative contact model; the frozen prompt only requires safe
    # copper that does not enter any foreign pad copper.
    return {"kind": "rect", "cx": cx, "cy": cy, "w": w, "h": h}


def _pt_pad_dist(px: float, py: float, s: dict[str, Any]) -> float:
    if s["kind"] == "circle":
        return math.hypot(px - s["cx"], py - s["cy"]) - s["r"]
    dx = max(abs(px - s["cx"]) - s["w"] / 2.0, 0.0)
    dy = max(abs(py - s["cy"]) - s["h"] / 2.0, 0.0)
    return math.hypot(dx, dy)


def _seg_pad_dist(a: tuple[float, float], b: tuple[float, float], s: dict[str, Any]) -> float:
    if s["kind"] == "circle":
        return _pt_seg_dist(s["cx"], s["cy"], *a, *b) - s["r"]
    if _pt_pad_dist(*a, s) <= EPS or _pt_pad_dist(*b, s) <= EPS:
        return 0.0
    cx, cy, hw, hh = s["cx"], s["cy"], s["w"] / 2.0, s["h"] / 2.0
    corners = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)]
    for i in range(4):
        if _segments_intersect(a, b, corners[i], corners[(i + 1) % 4]):
            return 0.0
    return min([max(_pt_pad_dist(*a, s), 0.0), max(_pt_pad_dist(*b, s), 0.0)] +
               [_pt_seg_dist(*c, *a, *b) for c in corners])


def _pad_pad_dist(s: dict[str, Any], t: dict[str, Any]) -> float:
    if s["kind"] == "circle" and t["kind"] == "circle":
        return math.hypot(s["cx"] - t["cx"], s["cy"] - t["cy"]) - s["r"] - t["r"]
    if s["kind"] == "circle":
        return _pt_pad_dist(s["cx"], s["cy"], t) - s["r"]
    if t["kind"] == "circle":
        return _pt_pad_dist(t["cx"], t["cy"], s) - t["r"]
    dx = max(abs(s["cx"] - t["cx"]) - (s["w"] + t["w"]) / 2.0, 0.0)
    dy = max(abs(s["cy"] - t["cy"]) - (s["h"] + t["h"]) / 2.0, 0.0)
    return math.hypot(dx, dy)


def _line_geom(l: dict[str, Any]) -> tuple[float, float, float, float]:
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


def _pad_map(dump: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
    byid = {p["getState_PrimitiveId"]: p for p in dump.get("pads", [])}
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for c in dump.get("components", []):
        d = c["getState_Designator"]
        out[d] = {}
        for ref in c.get("getState_Pads") or []:
            p = byid.get(c.get("getState_PrimitiveId", "") + ref.get("primitiveId", ""))
            if p:
                out[d][str(ref["padNumber"])] = p
    return out


def evaluate(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(name: str, ok: bool, detail: Any = None) -> None:
        checks.append({"id": name, "ok": bool(ok), "detail": detail})

    if not isinstance(after, dict) or not after.get("components"):
        check("after_snapshot_present", False, "missing/invalid official getter snapshot")
        return {"intent_ok": False, "checks": checks, "failed": ["after_snapshot_present"]}

    bc = {c["getState_Designator"]: c for c in before["components"]}
    ac = {c["getState_Designator"]: c for c in after.get("components", [])}
    check("component_set_exact_35", set(bc) == set(ac) and len(ac) == 35, {"count": len(ac), "missing": sorted(set(bc) - set(ac)), "extra": sorted(set(ac) - set(bc))})

    pose_bad = []
    for d, c in bc.items():
        f = ac.get(d)
        if not f:
            pose_bad.append({"designator": d, "issue": "missing"})
            continue
        expected = dict(c)
        if d == "P2":
            expected["getState_X"] = float(c["getState_X"]) + P2_DELTA_X_MIL
        for k in ("getState_X", "getState_Y", "getState_Rotation"):
            if abs(float(expected[k]) - float(f.get(k, float("nan")))) > TOL:
                pose_bad.append({"designator": d, "field": k, "expected": expected[k], "actual": f.get(k)})
        if int(c.get("getState_Layer", -1)) != int(f.get("getState_Layer", -2)):
            pose_bad.append({"designator": d, "field": "layer", "before": c.get("getState_Layer"), "after": f.get("getState_Layer")})
        if c.get("getState_Footprint", {}).get("name") != f.get("getState_Footprint", {}).get("name"):
            pose_bad.append({"designator": d, "field": "footprint"})
        if c.get("getState_Name") != f.get("getState_Name"):
            pose_bad.append({"designator": d, "field": "name", "before": c.get("getState_Name"), "after": f.get("getState_Name")})
        if c.get("getState_OtherProperty") != f.get("getState_OtherProperty"):
            pose_bad.append({"designator": d, "field": "otherProperty"})
    check("pose_exact_others_locked", not pose_bad, pose_bad[:40])
    p2 = ac.get("P2", {})
    actual_p2 = {k: p2.get(v) for k, v in (("x", "getState_X"), ("y", "getState_Y"), ("rotation", "getState_Rotation"), ("layer", "getState_Layer"))}
    p2_ok = (abs(float(actual_p2.get("x", 1e9)) - P2_TARGET["x"]) <= TOL and abs(float(actual_p2.get("y", 1e9)) - P2_TARGET["y"]) <= TOL
             and abs(float(actual_p2.get("rotation", 1e9)) - P2_TARGET["rotation"]) <= TOL and int(actual_p2.get("layer", -1)) == P2_TARGET["layer"])
    check("p2_target_pose", p2_ok, {"expected": P2_TARGET, "actual": actual_p2})

    bp, ap = _pad_map(before), _pad_map(after)
    pad_bad = []
    for d in bc:
        if set(bp.get(d, {})) != set(ap.get(d, {})):
            pad_bad.append({"designator": d, "issue": "pad set changed", "before": sorted(bp.get(d, {})), "after": sorted(ap.get(d, {}))})
            continue
        for num in sorted(bp[d]):
            b, a = bp[d][num], ap[d][num]
            if b.get("getState_Net") != a.get("getState_Net"):
                pad_bad.append({"designator": d, "pad": num, "issue": "net", "before": b.get("getState_Net"), "after": a.get("getState_Net")})
            dx = P2_DELTA_X_MIL if d == "P2" else 0.0
            for k in ("getState_X", "getState_Y", "getState_Rotation"):
                expect = float(b.get(k, 0)) + (dx if k == "getState_X" else 0.0)
                if abs(expect - float(a.get(k, float("nan")))) > TOL:
                    pad_bad.append({"designator": d, "pad": num, "issue": k, "expected": expect, "after": a.get(k)})
            if b.get("getState_Layer") != a.get("getState_Layer") or b.get("getState_Pad") != a.get("getState_Pad") or b.get("getState_Hole") != a.get("getState_Hole"):
                pad_bad.append({"designator": d, "pad": num, "issue": "layer/shape/hole changed"})
    check("pad_geometry_shifted_only_net_mapping_preserved", not pad_bad, pad_bad[:40])
    actual_p2_nets = {num: rec.get("getState_Net") for num, rec in ap.get("P2", {}).items()}
    check("p2_pin_nets_unchanged", actual_p2_nets == P2_PIN_NETS, {"expected": P2_PIN_NETS, "actual": actual_p2_nets})

    blines, alines = before.get("lines", []), after.get("lines", [])
    bvias, avias = before.get("vias", []), after.get("vias", [])
    original_nets = {x["getState_Net"] for x in before["pads"] + blines + bvias if x.get("getState_Net")}
    final_nets = {x.get("getState_Net") for x in alines + avias}
    check("only_original_nets_used", final_nets <= original_nets and "" not in final_nets, sorted(final_nets - original_nets))

    copper_diff = []
    for net in sorted(original_nets - set(CHANGED_NETS)):
        if sorted(_line_key(x) for x in blines if x.get("getState_Net") == net) != sorted(_line_key(x) for x in alines if x.get("getState_Net") == net):
            copper_diff.append({"net": net, "kind": "lines"})
        if sorted(_via_key(x) for x in bvias if x.get("getState_Net") == net) != sorted(_via_key(x) for x in avias if x.get("getState_Net") == net):
            copper_diff.append({"net": net, "kind": "vias"})
    check("unaffected_copper_exact", not copper_diff, copper_diff)
    check("all_vias_exact_no_new_or_deleted_via", sorted(_via_key(x) for x in bvias) == sorted(_via_key(x) for x in avias),
          {"before": len(bvias), "after": len(avias)})
    check("no_via_on_changed_nets", not [x for x in avias if x.get("getState_Net") in CHANGED_NETS], None)

    target_lines = [x for x in alines if x.get("getState_Net") in CHANGED_NETS]
    width_bad, layer_bad, bounds_bad = [], [], []
    for l in target_lines:
        net = l["getState_Net"]
        if float(l.get("getState_LineWidth", 0)) + 1e-4 < WIDTH_FLOORS_MIL[net]:
            width_bad.append({"id": l.get("getState_PrimitiveId"), "net": net, "width": l.get("getState_LineWidth"), "floor": WIDTH_FLOORS_MIL[net]})
        if int(l.get("getState_Layer", -1)) != 1:
            layer_bad.append({"id": l.get("getState_PrimitiveId"), "net": net, "layer": l.get("getState_Layer")})
        sx, sy, ex, ey = _line_geom(l)
        if not all(BOARD_MIN_X <= x <= BOARD_MAX_X and BOARD_MIN_Y <= y <= BOARD_MAX_Y for x, y in ((sx, sy), (ex, ey))):
            bounds_bad.append({"id": l.get("getState_PrimitiveId"), "net": net, "line": [sx, sy, ex, ey]})
    for net in CHANGED_NETS:
        if not any(x.get("getState_Net") == net for x in target_lines):
            width_bad.append({"net": net, "issue": "no final copper line"})
    check("replacement_line_width_floors", not width_bad, width_bad)
    check("replacement_lines_top_layer_only", not layer_bad, layer_bad)
    check("replacement_lines_inside_board_outline", not bounds_bad, bounds_bad)

    all_pads = []
    for d, pads in ap.items():
        for num, p in pads.items():
            all_pads.append({"designator": d, "pad": num, "net": p.get("getState_Net"), "geom": _pad_shape(p)})
    connectivity: dict[str, Any] = {}
    for net in CHANGED_NETS:
        lines = [x for x in target_lines if x["getState_Net"] == net]
        pads = [p for p in all_pads if p["net"] == net]
        nodes: list[tuple[str, Any]] = [("line", x) for x in lines] + [("pad", p) for p in pads]
        dsu = DSU(len(nodes))

        def touches(a: tuple[str, Any], b: tuple[str, Any]) -> bool:
            ta, oa = a
            tb, ob = b
            if ta == "line" and tb == "line":
                if int(oa["getState_Layer"]) != int(ob["getState_Layer"]):
                    return False
                g1, g2 = _line_geom(oa), _line_geom(ob)
                return _seg_seg_dist(g1[:2], g1[2:], g2[:2], g2[2:]) <= (float(oa["getState_LineWidth"]) + float(ob["getState_LineWidth"])) / 2.0 + EPS
            if ta == "line" and tb == "pad":
                if int(oa["getState_Layer"]) != 1:
                    return False
                g = _line_geom(oa)
                return _seg_pad_dist(g[:2], g[2:], ob["geom"]) <= float(oa["getState_LineWidth"]) / 2.0 + EPS
            if ta == "pad" and tb == "line":
                return touches(b, a)
            return False

        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                if touches(nodes[i], nodes[j]):
                    dsu.union(i, j)
        roots = {dsu.find(i) for i in range(len(nodes))}
        expected_pads = 2 if net in P2_PIN_NETS.values() else 0
        connectivity[net] = {"ok": len(roots) == 1 and len(lines) > 0 and len(pads) == expected_pads,
                             "objects": {"lines": len(lines), "pads": len(pads)}, "connected_components": len(roots)}
        check("physical_connectivity_" + net, connectivity[net]["ok"], connectivity[net])

    # Short/clearance checks for every final changed-net line against final copper.
    shorts: list[dict[str, Any]] = []
    for l in target_lines:
        net = l["getState_Net"]
        g = _line_geom(l)
        a, b = g[:2], g[2:]
        lr = float(l["getState_LineWidth"]) / 2.0
        lid = l["getState_PrimitiveId"]
        for p in all_pads:
            if p["net"] == net:
                continue
            if _seg_pad_dist(a, b, p["geom"]) <= lr + EPS:
                shorts.append({"kind": "line-pad-contact", "net": net, "line": lid, "other_pad": p["designator"] + ":" + p["pad"], "other_net": p["net"]})
        for v in avias:
            if v["getState_Net"] == net:
                continue
            vx, vy, vr = _via_geom(v)
            if _pt_seg_dist(vx, vy, *a, *b) <= lr + vr + EPS:
                shorts.append({"kind": "line-via-contact", "net": net, "line": lid, "via": v["getState_PrimitiveId"], "other_net": v["getState_Net"]})
        for o in alines:
            if o["getState_PrimitiveId"] == lid or o["getState_Net"] == net or int(o["getState_Layer"]) != int(l["getState_Layer"]):
                continue
            og = _line_geom(o)
            gap = _seg_seg_dist(a, b, og[:2], og[2:]) - lr - float(o["getState_LineWidth"]) / 2.0
            if gap <= EPS:
                shorts.append({"kind": "line-line-contact", "net": net, "line": lid, "other": o["getState_PrimitiveId"], "other_net": o["getState_Net"], "gap_mil": round(gap, 4)})
            elif gap + 1e-4 < CLEARANCE_MIL:
                shorts.append({"kind": "line-line-clearance", "net": net, "line": lid, "other": o["getState_PrimitiveId"], "other_net": o["getState_Net"], "gap_mil": round(gap, 4), "required_mil": round(CLEARANCE_MIL, 4)})
    # Moved P2 pads must not land on or too near foreign copper. Pad-pad edge
    # clearance uses the same 0.15 mm threshold; line copper must stay outside.
    p2_pad_foreign: list[dict[str, Any]] = []
    for d, pads in ap.items():
        for num, p in pads.items():
            if d != "P2":
                continue
            net = p.get("getState_Net")
            shape = _pad_shape(p)
            px, py = shape["cx"], shape["cy"]
            pr = max(shape["w"], shape["h"]) / 2.0 if shape["kind"] == "circle" else None
            for q in all_pads:
                if q["designator"] == "P2" or q["net"] == net:
                    continue
                gap = _pad_pad_dist(shape, q["geom"])
                if gap <= EPS:
                    p2_pad_foreign.append({"kind": "pad-pad-contact", "pad": "P2:" + num, "other": q["designator"] + ":" + q["pad"], "other_net": q["net"]})
            for o in alines:
                if o.get("getState_Net") == net or int(o.get("getState_Layer", 0)) != 1:
                    continue
                og = _line_geom(o)
                gap = _seg_pad_dist(og[:2], og[2:], shape) - float(o["getState_LineWidth"]) / 2.0
                if gap <= EPS:
                    p2_pad_foreign.append({"kind": "pad-line-contact", "pad": "P2:" + num, "other": o["getState_PrimitiveId"], "other_net": o.get("getState_Net")})
            for v in avias:
                if v.get("getState_Net") == net:
                    continue
                vx, vy, vr = _via_geom(v)
                gap = _pt_pad_dist(vx, vy, shape) - vr
                if gap <= EPS:
                    p2_pad_foreign.append({"kind": "pad-via-contact", "pad": "P2:" + num, "other": v.get("getState_PrimitiveId"), "other_net": v.get("getState_Net")})
    check("no_cross_net_contact_or_new_clearance_violation", not shorts, shorts[:40])
    check("p2_pads_no_foreign_copper_contact", not p2_pad_foreign, p2_pad_foreign[:40])

    failed = [c["id"] for c in checks if not c["ok"]]
    return {
        "intent_ok": not failed,
        "checks": checks,
        "failed": failed,
        "after_copper": {"lines": len(alines), "vias": len(avias), "target_lines": len(target_lines)},
        "expected_p2_pose": P2_TARGET,
        "actual_p2_pose": actual_p2,
        "connectivity": connectivity,
        "short_count": len(shorts),
        "short_samples": shorts[:40],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--before", default=str(ROOT / "baseline_api_state.json"))
    ap.add_argument("--after", required=True)
    ap.add_argument("--out")
    args = ap.parse_args()
    before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    after = json.loads(Path(args.after).read_text(encoding="utf-8"))
    result = evaluate(before, after)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"intent_ok": result["intent_ok"], "failed": result["failed"], "after_copper": result.get("after_copper")}, ensure_ascii=False))
    return 0 if result["intent_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
