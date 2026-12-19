"""E008 ARC (DOT) 圆弧走线与 POUR/POURED 实心覆铜精确建模单测及真板回归。"""
from __future__ import annotations

import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from eprj3_doctor.coverage import build_coverage  # noqa: E402
from eprj3_doctor.physical_connectivity import (  # noqa: E402
    CONTACT_TOLERANCE_MM,
    evaluate_physical_connectivity,
)
from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402
from eprj3_doctor.rules_config import DEFAULT_RULES_CONFIG  # noqa: E402

FILE = "pcb/PCB1.epcb2"
PCB = "P1"
CASE3 = REPO / "benchmarks" / "ai-redesign-case3" / "project"


def _cfg() -> dict:
    cfg = copy.deepcopy(DEFAULT_RULES_CONFIG)
    cfg["rules"]["physical_connectivity"]["enabled"] = True
    return cfg


def _pad(
    pid: str,
    net: str,
    x: float,
    y: float,
    *,
    w: float = 1.0,
    h: float = 1.0,
    layer: int = 1,
    shape: str = "RECT",
    rot: float = 0.0,
    pcb: str = PCB,
    line: int = 10,
) -> dict:
    return {
        "id": pid,
        "num": pid,
        "net_name": net,
        "pcb_uuid": pcb,
        "board_uuid": "B-" + pcb,
        "component_designator": "U" + pid,
        "component_id": None,
        "source": "standalone",
        "center_x_mm": x,
        "center_y_mm": y,
        "center_x_mil": x / 0.0254,
        "center_y_mil": y / 0.0254,
        "file": FILE,
        "line": line,
        "plated": True,
        "pad_type": "NORMAL",
        "shape": shape,
        "width_mm": w,
        "height_mm": h,
        "layer_id": layer,
        "hole_width_mm": 0.0,
        "hole_height_mm": 0.0,
        "rotation_deg": rot,
        "corner_radius_mm": 0.0,
        "pad_offset_x_mm": 0.0,
        "pad_offset_y_mm": 0.0,
        "special_pad_types": [],
    }


def _line(tid: str, net: str, a: tuple[float, float], b: tuple[float, float], *, width: float = 0.2, layer: int = 1) -> dict:
    return {
        "id": tid,
        "type": "LINE",
        "net_name": net,
        "pcb_uuid": PCB,
        "board_uuid": "B-" + PCB,
        "file": FILE,
        "line": 20,
        "layer_id": layer,
        "start_x_mm": a[0],
        "start_y_mm": a[1],
        "end_x_mm": b[0],
        "end_y_mm": b[1],
        "width_mm": width,
    }


def _via(tid: str, net: str, x: float, y: float, *, diameter: float = 0.6) -> dict:
    return {
        "id": tid,
        "type": "VIA",
        "net_name": net,
        "pcb_uuid": PCB,
        "board_uuid": "B-" + PCB,
        "file": FILE,
        "line": 30,
        "center_x_mm": x,
        "center_y_mm": y,
        "via_diameter_mm": diameter,
        "hole_diameter_mm": diameter / 2.0,
        "via_type": "NORMAL",
        "layer_id": None,
        "unused_inner_layers": [],
    }


def _dot_arc(
    tid: str,
    net: str,
    start: tuple[float, float],
    end: tuple[float, float],
    angle: float,
    *,
    width: float = 0.2,
    layer: int = 1,
    arc_type: str | None = "DOT",
) -> dict:
    return {
        "id": tid,
        "type": "ARC",
        "net_name": net,
        "pcb_uuid": PCB,
        "board_uuid": "B-" + PCB,
        "file": FILE,
        "line": 40,
        "layer_id": layer,
        "arc_type": arc_type,
        "start_x_mm": start[0],
        "start_y_mm": start[1],
        "end_x_mm": end[0],
        "end_y_mm": end[1],
        "angle": angle,
        "width_mm": width,
    }


def _pour(
    pid: str,
    net: str,
    paths_list: list[list[list]],
    *,
    layer: int = 1,
    pour_type: str = "SOLID",
    has_poured: bool = True,
    fill: bool = True,
    stroke_width: float = 0.0,
    outline_bbox_mm: list[float] | None = None,
) -> dict:
    return {
        "id": pid,
        "type": "POUR",
        "pcb_uuid": PCB,
        "board_uuid": "B-" + PCB,
        "file": FILE,
        "line": 50,
        "net_name": net,
        "layer_id": layer,
        "pour_type": pour_type,
        "width_mm": 0.2,
        "has_poured": has_poured,
        "outline_bbox_mm": outline_bbox_mm,
        "fills": [
            {
                "id": f"{pid}_f{idx}",
                "fill": fill,
                "stroke_width_raw": stroke_width,
                "paths_mm": paths_mm,
                "valid": True,
                "error": None,
            }
            for idx, paths_mm in enumerate(paths_list)
        ],
    }


def _ir(pads: list[dict], tracks: list[dict], *, pours: list[dict] | None = None) -> dict:
    return {"pcb": {"pads": pads, "tracks": tracks, "pours": pours or []}}


def _rect_path(x1: float, y1: float, x2: float, y2: float) -> list:
    return [x1, y1, "L", x2, y1, x2, y2, x1, y2, x1, y1]


class E008ArcGeometryTests(unittest.TestCase):
    def test_ccw_and_cw_dot_arcs_connect_pads(self) -> None:
        for angle in (90.0, -90.0, 180.0, 270.0, -270.0):
            with self.subTest(angle=angle):
                pads = [_pad("a", "SIG", 0.0, 0.0), _pad("b", "SIG", 2.0, 0.0)]
                tracks = [_dot_arc("arc1", "SIG", (0.0, 0.0), (2.0, 0.0), angle, width=0.2)]
                res = evaluate_physical_connectivity(_ir(pads, tracks), CONTACT_TOLERANCE_MM)
                self.assertEqual(res["indeterminate"], [])
                self.assertEqual(res["findings"], [])
                self.assertEqual(len(res["evaluated"]), 1)

    def test_arc_to_rect_and_rotated_rect_tolerance_boundary(self) -> None:
        # Semicircle centered at (0, 0), r=1.0, start=(1,0) end=(-1,0) angle=+180 -> top at (0, 1).
        # Pad b at (0, 1 + 0.5 + 0.1 + gap) = (0, 1.6 + gap) with h=1.0 (hh=0.5), arc hw=0.1.
        for gap, expect_open in ((0.001, False), (0.002, True)):
            with self.subTest(kind="rect", gap=gap):
                pads = [_pad("a", "SIG", 1.0, 0.0), _pad("b", "SIG", 0.0, 1.6 + gap)]
                tracks = [_dot_arc("arc1", "SIG", (1.0, 0.0), (-1.0, 0.0), 180.0, width=0.2)]
                hits = evaluate_physical_connectivity(_ir(pads, tracks), CONTACT_TOLERANCE_MM)["findings"]
                self.assertEqual(len(hits), 1 if expect_open else 0)

        # 45° rotated pad: center (0, 1.0 + sqrt(2)/2 + 0.1 + gap), w=h=1.0 -> corner at cy - sqrt(2)/2.
        cy_touch = 1.0 + math.sqrt(0.5) + 0.1
        for gap, expect_open in ((0.001, False), (0.002, True)):
            with self.subTest(kind="rot45_rect", gap=gap):
                pads = [_pad("a", "SIG", 1.0, 0.0), _pad("b", "SIG", 0.0, cy_touch + gap, rot=45.0)]
                tracks = [_dot_arc("arc1", "SIG", (1.0, 0.0), (-1.0, 0.0), 180.0, width=0.2)]
                hits = evaluate_physical_connectivity(_ir(pads, tracks), CONTACT_TOLERANCE_MM)["findings"]
                self.assertEqual(len(hits), 1 if expect_open else 0)

    def test_arc_to_ellipse_and_rotated_ellipse_boundary(self) -> None:
        # Arc top at (0, 1.0), hw=0.1. Ellipse w=2.0 (rx=1.0), h=1.0 (ry=0.5).
        # Rotated 90° -> vertical semi-axis becomes 1.0. Contact iff cy <= 1.0 + 1.0 + 0.1 + 0.001 = 2.101.
        for gap, expect_open in ((0.001, False), (0.002, True)):
            with self.subTest(gap=gap):
                pads = [
                    _pad("a", "SIG", 1.0, 0.0),
                    _pad("b", "SIG", 0.0, 2.1 + gap, w=2.0, h=1.0, shape="ELLIPSE", rot=90.0),
                ]
                tracks = [_dot_arc("arc1", "SIG", (1.0, 0.0), (-1.0, 0.0), 180.0, width=0.2)]
                hits = evaluate_physical_connectivity(_ir(pads, tracks), CONTACT_TOLERANCE_MM)["findings"]
                self.assertEqual(len(hits), 1 if expect_open else 0)

    def test_arc_to_via_line_and_arc_discriminate_bulge_and_span(self) -> None:
        # Semicircle from (1,0) to (-1,0) +180° has bulge at (0, 1.0), NOT (0, -1.0).
        pads = [_pad("a", "SIG", 1.0, 0.0), _pad("b", "SIG", 0.0, 3.0)]
        # Via at (0, 1.401) touches (hw=0.1 + r=0.3 + tol=0.001); at (0, -1.0) does NOT.
        res_ok = evaluate_physical_connectivity(
            _ir(pads, [
                _dot_arc("arc1", "SIG", (1.0, 0.0), (-1.0, 0.0), 180.0, width=0.2),
                _via("v1", "SIG", 0.0, 1.401, diameter=0.6),
                _line("l1", "SIG", (0.0, 1.401), (0.0, 3.0), width=0.2),
            ]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(res_ok["findings"], [])

        res_miss = evaluate_physical_connectivity(
            _ir(
                [_pad("a", "SIG", 1.0, 0.0), _pad("b", "SIG", 0.0, -3.0)],
                [
                    _dot_arc("arc1", "SIG", (1.0, 0.0), (-1.0, 0.0), 180.0, width=0.2),
                    _via("v1", "SIG", 0.0, -1.0, diameter=0.6),
                    _line("l1", "SIG", (0.0, -1.0), (0.0, -3.0), width=0.2),
                ],
            ),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(len(res_miss["findings"]), 1)

        # Two arcs whose full circles intersect at (0, 1) and (0, -1), but arc2 is bottom-half only -> open!
        res_arcs_open = evaluate_physical_connectivity(
            _ir(
                [_pad("a", "SIG", 1.0, 0.0), _pad("b", "SIG", 1.0, -2.0)],
                [
                    _dot_arc("arc1", "SIG", (1.0, 0.0), (-1.0, 0.0), 180.0, width=0.2),
                    _dot_arc("arc2", "SIG", (-1.0, -2.0), (1.0, -2.0), 180.0, width=0.2),
                ],
            ),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(len(res_arcs_open["findings"]), 1)

    def test_epcb2_dot_arc_end_to_end_parse_and_indeterminate_variants(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "arc_proj"
            (proj / "pcb").mkdir(parents=True)
            (proj / "arc_proj.eprj3").write_text(json.dumps({"name": "arc_proj", "format": "folder"}), encoding="utf-8")
            (proj / "pcb" / "PCB1.epcb2").write_text(
                "\n".join([
                    '{"type":"DOCHEAD","ticket":1}||{"docType":"PCB","uuid":"p1","client":"c1","version":"1","editVersion":"4.1.60","user":{}}|',
                    '{"type":"META","id":"META","ticket":2}||{"title":"PCB1"}|',
                    '{"type":"PAD","id":"pad1","ticket":3}||{"netName":"SIG","layerId":1,"centerX":0,"centerY":0,"padType":"NORMAL","plated":true,"defaultPad":{"padType":"RECT","width":40,"height":40}}|',
                    '{"type":"PAD","id":"pad2","ticket":4}||{"netName":"SIG","layerId":1,"centerX":100,"centerY":0,"padType":"NORMAL","plated":true,"defaultPad":{"padType":"RECT","width":40,"height":40}}|',
                    '{"type":"ARC","id":"arc1","ticket":5}||{"netName":"SIG","layerId":1,"startX":0,"startY":0,"endX":100,"endY":0,"angle":180,"width":10,"arcType":"DOT","locked":false,"zIndex":-1}|',
                ]) + "\n",
                encoding="utf-8",
            )
            ir = parse_eprj3_project(proj).to_dict()
            res = evaluate_physical_connectivity(ir, CONTACT_TOLERANCE_MM)
            self.assertEqual(res["indeterminate"], [])
            self.assertEqual(res["findings"], [])
            self.assertEqual(len(res["evaluated"]), 1)

        # Conservative indeterminate variants
        pads = [_pad("a", "SIG", 0.0, 0.0), _pad("b", "SIG", 2.0, 0.0)]
        for bad_arc, expected_reason in (
            (_dot_arc("a1", "SIG", (0.0, 0.0), (2.0, 0.0), 90.0, arc_type="CENT"), "unsupported_arc_type"),
            (_dot_arc("a1", "SIG", (0.0, 0.0), (2.0, 0.0), 90.0, arc_type=None), "unsupported_arc_type"),
            (_dot_arc("a1", "SIG", (0.0, 0.0), (2.0, 0.0), 0.0), "invalid_arc_geometry"),
            (_dot_arc("a1", "SIG", (0.0, 0.0), (2.0, 0.0), 360.0), "invalid_arc_geometry"),
            (_dot_arc("a1", "SIG", (0.0, 0.0), (0.0, 0.0), 90.0), "invalid_arc_geometry"),
            (_dot_arc("a1", "SIG", (0.0, 0.0), (2.0, 0.0), 90.0, width=0.0), "invalid_arc_geometry"),
            (_dot_arc("a1", "SIG", (0.0, 0.0), (2.0, 0.0), 90.0, layer=11), "unsupported_arc_layer"),
        ):
            with self.subTest(reason=expected_reason, bad_arc=bad_arc):
                res = evaluate_physical_connectivity(_ir(pads, [bad_arc]), CONTACT_TOLERANCE_MM)
                self.assertEqual(res["findings"], [])
                self.assertEqual(len(res["indeterminate"]), 1)
                self.assertEqual(res["indeterminate"][0]["reason"], expected_reason)


class E008PourGeometryTests(unittest.TestCase):
    def test_solid_pour_connects_pads_and_silences_e007(self) -> None:
        pads = [_pad("a", "GND", 2.0, 2.0), _pad("b", "GND", 8.0, 8.0)]
        pours = [_pour("p1", "GND", [[_rect_path(0.0, 0.0, 10.0, 10.0)]])]
        ir = _ir(pads, [], pours=pours)
        cfg = _cfg()
        cfg["rules"]["net_connectivity"]["enabled"] = True
        report = run_rules(ir, cfg)
        self.assertEqual(report["findings"], [])
        cov = build_coverage(ir, cfg, report)
        self.assertEqual(cov["rules"]["physical_connectivity"]["status"], "executed")
        self.assertEqual(cov["rules"]["physical_connectivity"]["objects_checked"], 1)

    def test_pour_with_hole_and_split_islands_detect_open_circuit(self) -> None:
        # Outer [0,10]x[0,10] with hole [4,6]x[4,6]; pad b is inside the hole!
        pads = [_pad("a", "GND", 1.0, 1.0), _pad("b", "GND", 5.0, 5.0, w=0.5, h=0.5)]
        pours = [_pour("p1", "GND", [[_rect_path(0.0, 0.0, 10.0, 10.0), _rect_path(4.0, 4.0, 6.0, 6.0)]])]
        hits = evaluate_physical_connectivity(_ir(pads, [], pours=pours), CONTACT_TOLERANCE_MM)["findings"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["connectivity_components"], 2)

        # Two separate pourFill islands without bridge -> open; bridged by VIA+L2 pour -> connected
        pads2 = [_pad("a", "GND", 1.0, 1.0), _pad("b", "GND", 8.0, 1.0)]
        split_pour = _pour("p1", "GND", [[_rect_path(0.0, 0.0, 3.0, 3.0)], [_rect_path(6.0, 0.0, 9.0, 3.0)]])
        hits_split = evaluate_physical_connectivity(_ir(pads2, [], pours=[split_pour]), CONTACT_TOLERANCE_MM)["findings"]
        self.assertEqual(len(hits_split), 1)
        self.assertEqual(hits_split[0]["extra"]["connectivity_components"], 2)

        l2_pour = _pour("p2", "GND", [[_rect_path(0.0, 0.0, 9.0, 3.0)]], layer=2)
        bridged = _ir(pads2, [_via("v1", "GND", 1.5, 1.5), _via("v2", "GND", 7.5, 1.5)], pours=[split_pour, l2_pour])
        self.assertEqual(evaluate_physical_connectivity(bridged, CONTACT_TOLERANCE_MM)["findings"], [])

    def test_pour_conservative_indeterminate_variants(self) -> None:
        pads = [_pad("a", "GND", 1.0, 1.0), _pad("b", "GND", 8.0, 1.0)]
        cases = (
            (_pour("p1", "GND", [[_rect_path(0.0, 0.0, 10.0, 10.0)]], has_poured=False), "unpoured_copper_pour"),
            (_pour("p1", "GND", [[_rect_path(0.0, 0.0, 10.0, 10.0)]], pour_type="GRID_LINE"), "unsupported_pour_type"),
            (_pour("p1", "GND", [[_rect_path(0.0, 0.0, 10.0, 10.0)]], fill=False), "unsupported_poured_fill_variant"),
            (_pour("p1", "GND", [[_rect_path(0.0, 0.0, 10.0, 10.0)]], stroke_width=0.2), "unsupported_poured_fill_variant"),
            (_pour("p1", "GND", []), "empty_poured_fill"),
            (_pour("p1", "GND", [[_rect_path(0.0, 0.0, 10.0, 10.0)]], layer=11), "unsupported_pour_layer"),
            (
                _pour("p1", "GND", [[_rect_path(0.0, 0.0, 100.0, 100.0)]], outline_bbox_mm=[0.0, 0.0, 10.0, 10.0]),
                "pour_bounds_unit_mismatch",
            ),
        )
        for pour, reason in cases:
            with self.subTest(reason=reason):
                res = evaluate_physical_connectivity(_ir(pads, [], pours=[pour]), CONTACT_TOLERANCE_MM)
                self.assertEqual(res["findings"], [])
                self.assertEqual(len(res["indeterminate"]), 1)
                self.assertEqual(res["indeterminate"][0]["reason"], reason)

    def test_case3_real_pours_modelled_and_detect_l2_removal_open(self) -> None:
        ir = parse_eprj3_project(CASE3).to_dict()
        pours = ir["pcb"]["pours"]
        self.assertEqual({(p["id"], p["layer_id"]) for p in pours}, {("b06041288e5175c1", 1), ("0a450854136b56df", 2)})

        # Drop only the 6 unsupported USB-C POLYGON/SLOT GND pads to isolate real GND pour connectivity
        clean_ir = copy.deepcopy(ir)
        clean_ir["pcb"]["pads"] = [
            p for p in clean_ir["pcb"]["pads"]
            if not (p.get("net_name") == "GND" and (p.get("shape") == "POLYGON" or p.get("hole_type") == "SLOT"))
        ]
        res = evaluate_physical_connectivity(clean_ir, CONTACT_TOLERANCE_MM)
        # All 43 modelled GND pads are in a single connected component via L1/L2 pours + 153 vias
        # (only the unattached USBC1 pourFill[1] island becomes a padless 0-pad island after removing USBC1 pads).
        gnd_finding = next(f for f in res["findings"] if f["net_name"] == "GND")
        pad_comps = [c for c in gnd_finding["extra"]["components"] if c["pad_count"] > 0]
        self.assertEqual(len(pad_comps), 1)
        self.assertEqual(pad_comps[0]["pad_count"], 43)

        # Removing L2 ground pour 0a450854136b56df splits the padded GND components!
        no_l2 = copy.deepcopy(clean_ir)
        no_l2["pcb"]["pours"] = [p for p in no_l2["pcb"]["pours"] if p["id"] != "0a450854136b56df"]
        res_open = evaluate_physical_connectivity(no_l2, CONTACT_TOLERANCE_MM)
        gnd_hits = [f for f in res_open["findings"] if f["net_name"] == "GND"]
        self.assertEqual(len(gnd_hits), 1)
        pad_comps_open = [c for c in gnd_hits[0]["extra"]["components"] if c["pad_count"] > 0]
        self.assertGreaterEqual(len(pad_comps_open), 2)


if __name__ == "__main__":
    unittest.main()
