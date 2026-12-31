"""E008 物理铜连通性：保守几何子图、容差边界、coverage 与真实 case2 回放。"""
from __future__ import annotations

import copy
import json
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
from eprj3_doctor.rules import CANONICAL_RULE_IDS, run_rules  # noqa: E402
from eprj3_doctor.rules_config import DEFAULT_RULES_CONFIG, load_rules_config  # noqa: E402

FILE = "pcb/PCB1.epcb2"
PCB = "P1"
CASE2 = REPO / "benchmarks" / "ai-redesign-case2" / "project"
CASE3 = REPO / "benchmarks" / "ai-redesign-case3" / "project"


def _cfg(enabled: bool = True, **extra):
    cfg = copy.deepcopy(DEFAULT_RULES_CONFIG)
    cfg["rules"]["physical_connectivity"].update({"enabled": enabled, **extra})
    return cfg


def _pad(
    pid: str,
    net: str,
    x: float = 0.0,
    y: float = 0.0,
    *,
    w: float = 1.0,
    h: float = 1.0,
    layer: int | None = 1,
    rot: float = 0.0,
    pcb: str = PCB,
    line: int = 10,
    **extra,
):
    item = {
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
        "shape": "RECT",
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
    item.update(extra)
    return item


def _line(
    tid: str,
    net: str,
    a: tuple[float, float],
    b: tuple[float, float],
    *,
    width: float = 0.2,
    layer: int | None = 1,
    pcb: str = PCB,
    line: int = 20,
    **extra,
):
    item = {
        "id": tid,
        "type": "LINE",
        "net_name": net,
        "pcb_uuid": pcb,
        "board_uuid": "B-" + pcb,
        "file": FILE,
        "line": line,
        "layer_id": layer,
        "start_x_mm": a[0],
        "start_y_mm": a[1],
        "end_x_mm": b[0],
        "end_y_mm": b[1],
        "width_mm": width,
    }
    item.update(extra)
    return item


def _via(
    tid: str,
    net: str,
    x: float,
    y: float,
    *,
    diameter: float = 0.6,
    pcb: str = PCB,
    line: int = 30,
    **extra,
):
    item = {
        "id": tid,
        "type": "VIA",
        "net_name": net,
        "pcb_uuid": pcb,
        "board_uuid": "B-" + pcb,
        "file": FILE,
        "line": line,
        "center_x_mm": x,
        "center_y_mm": y,
        "via_diameter_mm": diameter,
        "hole_diameter_mm": diameter / 2.0,
        "via_type": "NORMAL",
        "layer_id": None,
        "unused_inner_layers": [],
    }
    item.update(extra)
    return item


def _through_pad(
    pid: str,
    net: str,
    x: float,
    y: float,
    *,
    shape: str = "ELLIPSE",
    pcb: str = PCB,
    line: int = 15,
    **extra,
):
    """Plated Multi(12) round-hole pad with the 1.70 mm / 1.10 mm P2 proportions."""
    return _pad(
        pid, net, x, y,
        w=1.7, h=1.7, layer=12, shape=shape, pcb=pcb, line=line,
        hole_width_mm=1.1, hole_height_mm=1.1, hole_type="ROUND", **extra,
    )


def _arc(tid: str, net: str, *, layer: int = 1, pcb: str = PCB, arc_type: str | None = None):
    return {
        "id": tid,
        "type": "ARC",
        "net_name": net,
        "pcb_uuid": pcb,
        "board_uuid": "B-" + pcb,
        "file": FILE,
        "line": 40,
        "layer_id": layer,
        "arc_type": arc_type,
        "start_x_mm": 0.0,
        "start_y_mm": 0.0,
        "end_x_mm": 1.0,
        "end_y_mm": 1.0,
        "angle": 90.0,
        "width_mm": 0.2,
    }


def _ir(pads, tracks, *, components=None, documents=None, unmodeled=None):
    pcb = {"pads": pads, "tracks": tracks}
    if components is not None:
        pcb["components"] = components
    if documents is not None:
        pcb["documents"] = documents
    if unmodeled is not None:
        pcb["unmodeled_copper"] = unmodeled
    return {"pcb": pcb}


def _islands(net: str = "SIG", pcb: str = PCB):
    """Two same-net pad+line islands that do not touch each other."""
    pads = [
        _pad(f"a_{pcb}", net, 0.0, 0.0, pcb=pcb, line=11),
        _pad(f"b_{pcb}", net, 10.0, 0.0, pcb=pcb, line=12),
    ]
    tracks = [
        _line(f"la_{pcb}", net, (0.0, 0.0), (2.0, 0.0), pcb=pcb, line=21),
        _line(f"lb_{pcb}", net, (10.0, 0.0), (8.0, 0.0), pcb=pcb, line=22),
    ]
    return pads, tracks


def _e008(ir, cfg=None):
    report = run_rules(ir, cfg or _cfg())
    return [f for f in report["findings"] if f["rule_key"] == "physical_connectivity"]


def _coverage(ir, cfg):
    report = run_rules(ir, cfg)
    return report, build_coverage(ir, cfg, report)


class E008ContractTests(unittest.TestCase):
    def test_registry_defaults_and_config_schema(self) -> None:
        self.assertEqual(CANONICAL_RULE_IDS["net_connectivity"], "E007")
        self.assertEqual(CANONICAL_RULE_IDS["physical_connectivity"], "E008")
        self.assertEqual(list(DEFAULT_RULES_CONFIG["rules"]), list(CANONICAL_RULE_IDS))
        rule = DEFAULT_RULES_CONFIG["rules"]["physical_connectivity"]
        self.assertEqual(rule["id"], "E008")
        self.assertIs(rule["enabled"], False)
        self.assertEqual(rule["severity"], "error")
        self.assertEqual(rule["contact_tolerance_mm"], CONTACT_TOLERANCE_MM)
        self.assertEqual(CONTACT_TOLERANCE_MM, 0.001)

        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / "enable.json"
            good.write_text(
                json.dumps(
                    {
                        "rules": {
                            "physical_connectivity": {
                                "enabled": True,
                                "severity": "warning",
                                "contact_tolerance_mm": 0.002,
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            loaded = load_rules_config(config_path=str(good))
            self.assertIs(loaded["rules"]["physical_connectivity"]["enabled"], True)
            self.assertEqual(loaded["rules"]["physical_connectivity"]["severity"], "warning")
            self.assertEqual(loaded["rules"]["physical_connectivity"]["contact_tolerance_mm"], 0.002)
            self.assertIs(loaded["rules"]["net_connectivity"]["enabled"], False)

            for bad in (
                {"contact_tolerance_mm": -0.1},
                {"contact_tolerance_mm": "0.01"},
                {"contact_tolerance_mm": True},
                {"enabled": "yes"},
                {"unknown_new_field": 1},
            ):
                path = Path(td) / "bad.json"
                path.write_text(
                    json.dumps({"rules": {"physical_connectivity": bad}}), encoding="utf-8"
                )
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    load_rules_config(config_path=str(path))

    def test_default_disabled_reports_disabled_not_executed(self) -> None:
        pads, tracks = _islands()
        ir = _ir(pads, tracks)
        cfg = copy.deepcopy(DEFAULT_RULES_CONFIG)
        report = run_rules(ir, cfg)
        self.assertEqual([f for f in report["findings"] if f["rule_key"] == "physical_connectivity"], [])
        cov = build_coverage(ir, cfg, report)
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["rule_id"], entry["status"], entry["objects_checked"]), ("E008", "disabled", 0))
        self.assertIn("physical_connectivity", cov["effective_config"]["disabled_rules"])

    def test_rules_only_e008_ignores_e006_even_when_all_others_disabled(self) -> None:
        pads, tracks = _islands()
        ir = _ir(pads, tracks)
        cfg = copy.deepcopy(DEFAULT_RULES_CONFIG)
        for key in cfg["rules"]:
            cfg["rules"][key]["enabled"] = key == "physical_connectivity"
        self.assertIs(cfg["rules"]["clearance"]["enabled"], False)
        self.assertIs(cfg["rules"]["physical_connectivity"]["enabled"], True)
        hits = _e008(ir, cfg)
        self.assertEqual(len(hits), 1)
        self.assertEqual((hits[0]["rule_id"], hits[0]["location"]["net_name"]), ("E008", "SIG"))
        cov = build_coverage(ir, cfg, run_rules(ir, cfg))
        self.assertEqual(cov["rules"]["clearance"]["status"], "disabled")
        self.assertEqual(cov["rules"]["physical_connectivity"]["status"], "executed")
        self.assertEqual(cov["rules"]["physical_connectivity"]["objects_checked"], 1)

    def test_unrouted_belongs_to_e007_only_and_e008_discloses_boundary(self) -> None:
        ir = _ir([_pad("1", "SIG", 0, 0), _pad("2", "SIG", 5, 0)], [])
        both = _cfg(True)
        both["rules"]["net_connectivity"]["enabled"] = True
        report = run_rules(ir, both)
        self.assertEqual([f["rule_id"] for f in report["findings"] if f["rule_key"] in ("net_connectivity", "physical_connectivity")], ["E007"])
        cov = build_coverage(ir, both, report)
        e008 = cov["rules"]["physical_connectivity"]
        self.assertEqual((e008["status"], e008["objects_checked"]), ("na", 0))
        self.assertIn("零布线", e008["reason"])
        self.assertIn("E007", e008["scope_note"])
        self.assertFalse(e008["full_drc_equivalent"])

        only_e008 = _cfg(True)
        self.assertIs(only_e008["rules"]["net_connectivity"]["enabled"], False)
        report2 = run_rules(ir, only_e008)
        self.assertEqual([f for f in report2["findings"] if f["rule_key"] in ("net_connectivity", "physical_connectivity")], [])
        cov2 = build_coverage(ir, only_e008, report2)
        e008_2 = cov2["rules"]["physical_connectivity"]
        self.assertEqual(e008_2["status"], "na")
        self.assertIn("当前生效配置中 E007 未启用", e008_2["scope_note"])
        self.assertIn("E008 不会代为检查或报告", e008_2["scope_note"])
        self.assertEqual(cov2["rules"]["net_connectivity"]["status"], "disabled")
        self.assertNotIn("physical_connectivity", cov2["effective_config"]["disabled_rules"])


class E008GeometryTests(unittest.TestCase):
    def test_real_contact_chain_through_top_bottom_line_and_normal_via(self) -> None:
        pads = [
            _pad("p1", "SIG", 0.0, 0.0, layer=1, line=11),
            _pad("p2", "SIG", 3.4, 0.0, layer=2, line=12),
        ]
        tracks = [
            _line("top", "SIG", (0.0, 0.0), (3.0, 0.0), layer=1, width=0.2),
            _via("v1", "SIG", 3.0, 0.0, diameter=0.6),
            _line("bottom", "SIG", (3.0, 0.0), (3.4, 0.0), layer=2, width=0.2),
        ]
        ir = _ir(pads, tracks)
        self.assertEqual(_e008(ir), [])
        report, cov = _coverage(ir, _cfg())
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["status"], entry["objects_checked"]), ("executed", 1))
        self.assertEqual(entry["reason"], "已执行")
        self.assertFalse(entry["full_drc_equivalent"])
        self.assertIn("0.001 mm", entry["scope_note"])
        self.assertEqual([f for f in report["findings"] if f["rule_key"] == "physical_connectivity"], [])

    def test_missing_via_breaks_cross_layer_connection(self) -> None:
        pads = [
            _pad("p1", "SIG", 0.0, 0.0, layer=1, line=11),
            _pad("p2", "SIG", 3.4, 0.0, layer=2, line=12),
        ]
        tracks = [
            _line("top", "SIG", (0.0, 0.0), (3.0, 0.0), layer=1, width=0.2),
            _line("bottom", "SIG", (3.0, 0.0), (3.4, 0.0), layer=2, width=0.2),
        ]
        hits = _e008(_ir(pads, tracks))
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["connectivity_components"], 2)
        # Different layers at the same coordinates do not touch.
        kinds = [{c["kind"] for c in comp["copper_objects"]} for comp in hits[0]["extra"]["components"]]
        self.assertEqual(kinds, [{"pad", "line"}, {"pad", "line"}])

    def test_two_same_net_islands_finding_has_components_pads_and_copper(self) -> None:
        pads, tracks = _islands()
        hits = _e008(_ir(pads, tracks))
        self.assertEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual(hit["rule_id"], "E008")
        self.assertEqual(hit["rule_key"], "physical_connectivity")
        self.assertEqual(hit["severity"], "error")
        self.assertEqual(hit["location"]["net_name"], "SIG")
        self.assertEqual(hit["location"]["file"], FILE)
        self.assertEqual(hit["location"]["line"], 11)
        self.assertEqual(hit["location"]["x_mm"], 0.0)
        extra = hit["extra"]
        self.assertEqual(extra["issue"], "open_circuit")
        self.assertEqual(extra["connectivity_components"], 2)
        self.assertEqual(extra["component_count"], 2)
        self.assertEqual(extra["pad_count"], 2)
        self.assertEqual(extra["routed_object_count"], 2)
        self.assertEqual(extra["tolerance_mm"], 0.001)
        self.assertEqual(extra["pcb_uuid"], PCB)
        self.assertEqual(extra["pcb_scope"], PCB)
        self.assertEqual(extra["scope"], "pcb")
        self.assertEqual(extra["board_uuid"], "B-" + PCB)
        comps = extra["components"]
        self.assertEqual(len(comps), 2)
        self.assertEqual({tuple(c["pad_ids"]) for c in comps}, {("a_P1",), ("b_P1",)})
        for comp in comps:
            self.assertTrue(comp["has_pad"])
            self.assertEqual(comp["pad_count"], 1)
            self.assertGreaterEqual(comp["copper_object_count"], 1)
            self.assertTrue(comp["copper_objects"])
            self.assertEqual(comp["pads"][0]["file"], FILE)

    def test_all_pads_connected_but_isolated_copper_island_is_reported(self) -> None:
        pads = [_pad("p1", "SIG", 0.0, 0.0, line=11), _pad("p2", "SIG", 2.0, 0.0, line=12)]
        tracks = [
            _line("main", "SIG", (0.0, 0.0), (2.0, 0.0)),
            _line("island", "SIG", (10.0, 5.0), (11.0, 5.0), line=25),
        ]
        hits = _e008(_ir(pads, tracks))
        self.assertEqual(len(hits), 1)
        comps = hits[0]["extra"]["components"]
        self.assertEqual(hits[0]["extra"]["connectivity_components"], 2)
        self.assertEqual(sorted(c["pad_count"] for c in comps), [0, 2])
        island = next(c for c in comps if c["pad_count"] == 0)
        self.assertFalse(island["has_pad"])
        self.assertEqual(island["pad_ids"], [])
        self.assertEqual(island["copper_object_count"], 1)
        self.assertEqual(island["copper_objects"][0]["kind"], "line")
        self.assertEqual(island["copper_objects"][0]["id"], "island")
        self.assertEqual(island["copper_objects"][0]["line"], 25)

    def test_line_line_copper_edge_contact_boundary(self) -> None:
        # Pads span [-0.5,0.5] and [2.5,3.5].  Line center gap d leaves copper
        # gap d - 0.1 - 0.1; contact iff d <= 0.2 + tolerance (0.201).
        for d, expect_disconnected in ((0.201, False), (0.202, True)):
            with self.subTest(d=d):
                pads = [_pad("p1", "SIG", 0.0, 0.0), _pad("p2", "SIG", 3.0, 0.0)]
                tracks = [
                    _line("l1", "SIG", (0.0, 0.0), (1.0, 0.0), width=0.2),
                    _line("l2", "SIG", (1.0 + d, 0.0), (3.0, 0.0), width=0.2),
                ]
                hits = _e008(_ir(pads, tracks))
                self.assertEqual(len(hits), 1 if expect_disconnected else 0)

    def test_pad_line_copper_edge_contact_boundary(self) -> None:
        # Pad1 right copper edge at x=1.0; line half-width 0.1, tolerance 0.001:
        # contact iff the line centreline starts at x <= 1.101.
        for start, expect_disconnected in ((1.101, False), (1.1021, True)):
            with self.subTest(start=start):
                pads = [_pad("p1", "SIG", 0.0, 0.0, w=2.0, h=1.0), _pad("p2", "SIG", 5.0, 0.0)]
                tracks = [_line("l1", "SIG", (start, 0.0), (5.0, 0.0), width=0.2)]
                hits = _e008(_ir(pads, tracks))
                self.assertEqual(len(hits), 1 if expect_disconnected else 0)

    def test_via_line_and_via_via_contact_boundaries(self) -> None:
        # Line1 ends at x=2.0; via centre at x=2+d.  Contact iff
        # d <= half-width(0.1) + via radius(0.3) + tolerance = 0.401.
        for d, expect_disconnected in ((0.401, False), (0.402, True)):
            with self.subTest(kind="line-via", d=d):
                pads = [_pad("p1", "SIG", 0.0, 0.0), _pad("p2", "SIG", 3.5, 0.0)]
                tracks = [
                    _line("l1", "SIG", (0.0, 0.0), (2.0, 0.0), width=0.2),
                    _via("v1", "SIG", 2.0 + d, 0.0, diameter=0.6),
                    _line("l2", "SIG", (2.0 + d, 0.0), (3.5, 0.0), width=0.2),
                ]
                hits = _e008(_ir(pads, tracks))
                self.assertEqual(len(hits), 1 if expect_disconnected else 0)

        # Via1 centre at x=2.0, via2 at x=2+d: contact iff d <= 0.3+0.3+0.001.
        for d, expect_disconnected in ((0.601, False), (0.602, True)):
            with self.subTest(kind="via-via", d=d):
                pads = [_pad("p1", "SIG", 0.0, 0.0), _pad("p2", "SIG", 4.0, 0.0)]
                tracks = [
                    _line("l1", "SIG", (0.0, 0.0), (2.0, 0.0), width=0.2),
                    _via("v1", "SIG", 2.0, 0.0, diameter=0.6),
                    _via("v2", "SIG", 2.0 + d, 0.0, diameter=0.6),
                    _line("l2", "SIG", (2.0 + d, 0.0), (4.0, 0.0), width=0.2),
                ]
                hits = _e008(_ir(pads, tracks))
                self.assertEqual(len(hits), 1 if expect_disconnected else 0)

    def test_round_through_hole_rect_and_ellipse_pads_span_top_and_bottom(self) -> None:
        pads = [
            _through_pad("a", "SIG", 0.0, 0.0, shape="RECT"),
            _through_pad("b", "SIG", 5.0, 0.0, shape="ELLIPSE"),
        ]
        # Only a Bottom track exists; both plated round holes include Bottom copper.
        tracks = [_line("bottom", "SIG", (0.0, 0.0), (5.0, 0.0), width=0.2, layer=2)]
        ir = _ir(pads, tracks)
        self.assertEqual(_e008(ir), [])
        report, cov = _coverage(ir, _cfg())
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["status"], entry["objects_checked"]), ("executed", 1))
        self.assertEqual([f for f in report["findings"] if f["rule_key"] == "physical_connectivity"], [])
        evaluated = evaluate_physical_connectivity(ir, CONTACT_TOLERANCE_MM)["evaluated"][0]
        self.assertEqual(len(evaluated["components"]), 1)
        self.assertEqual(evaluated["components"][0]["pad_count"], 2)
        self.assertEqual(evaluated["components"][0]["copper_object_count"], 3)

    def test_ellipse_and_oval_smd_pads_use_axis_aligned_elliptical_copper(self) -> None:
        # Outer ellipse: width 1.0 mm, height 2.0 mm -> top copper extent ry=1.0.
        # A 0.1 mm wide vertical track approaches from above at y=d; contact holds
        # through the 0.001 mm tolerance when d <= 1.0 + 0.05 + 0.001 = 1.051.
        for shape in ("ELLIPSE", "OVAL"):
            for d, expect_open in ((1.051, False), (1.052, True)):
                with self.subTest(shape=shape, d=d):
                    pads = [
                        _pad("a", "SIG", 0.0, 0.0, w=1.0, h=2.0, shape=shape, line=11),
                        _pad("b", "SIG", 0.0, 5.0, w=1.0, h=1.0, line=12),
                    ]
                    tracks = [_line("top", "SIG", (0.0, d), (0.0, 5.0), width=0.1)]
                    hits = _e008(_ir(pads, tracks))
                    self.assertEqual(len(hits), 1 if expect_open else 0)

    def test_round_through_hole_copper_contact_gap_for_rect_ellipse_and_oval(self) -> None:
        # P2-style outer copper has 0.85 mm radius (or half-width for RECT).
        # Top track width 0.254 mm -> half-width 0.127 mm.  Contact through the
        # default tolerance holds at centre distance <= 0.85+0.127+0.001 = 0.978.
        for shape in ("RECT", "ELLIPSE", "OVAL"):
            for d, expect_open in ((0.978, False), (0.979, True)):
                with self.subTest(shape=shape, d=d):
                    pads = [
                        _through_pad("a", "SIG", 0.0, 0.0, shape=shape, line=11),
                        _pad("b", "SIG", 5.0, 0.0, w=1.0, h=1.0, line=12),
                    ]
                    tracks = [_line("top", "SIG", (d, 0.0), (5.0, 0.0), width=0.254)]
                    hits = _e008(_ir(pads, tracks))
                    self.assertEqual(len(hits), 1 if expect_open else 0)
                    if expect_open:
                        self.assertEqual(hits[0]["extra"]["pad_count"], 2)
                        self.assertEqual(hits[0]["extra"]["connectivity_components"], 2)
                        self.assertEqual(sorted(c["pad_count"] for c in hits[0]["extra"]["components"]), [1, 1])

    def test_noncircular_ellipse_line_and_via_contact_boundaries(self) -> None:
        # Horizontal semi-axis rx=1.0; track half-width 0.05; tolerance 0.001.
        for d, expect_open in ((1.051, False), (1.052, True)):
            with self.subTest(kind="ellipse-line", d=d):
                pads = [
                    _pad("a", "SIG", 0.0, 0.0, w=2.0, h=1.0, shape="ELLIPSE", line=11),
                    _pad("b", "SIG", 5.0, 0.0, w=1.0, h=1.0, line=12),
                ]
                tracks = [_line("top", "SIG", (d, 0.0), (5.0, 0.0), width=0.1)]
                hits = _e008(_ir(pads, tracks))
                self.assertEqual(len(hits), 1 if expect_open else 0)

        # Circular via radius 0.20 mm meets ellipse rx=2.0 mm at d <= 2.201 mm.
        # The top line starts at the via centre and is too narrow to reach the
        # ellipse directly, isolating the ellipse-via support path.
        for d, expect_open in ((2.201, False), (2.202, True)):
            with self.subTest(kind="ellipse-via", d=d):
                pads = [
                    _pad("a", "SIG", 0.0, 0.0, w=4.0, h=2.0, shape="ELLIPSE", line=11),
                    _pad("b", "SIG", 5.0, 0.0, w=1.0, h=1.0, line=12),
                ]
                tracks = [
                    _via("v", "SIG", d, 0.0, diameter=0.4),
                    _line("top", "SIG", (d, 0.0), (5.0, 0.0), width=0.1),
                ]
                hits = _e008(_ir(pads, tracks))
                self.assertEqual(len(hits), 1 if expect_open else 0)

    def test_ellipse_pad_to_rect_and_ellipse_pad_contacts(self) -> None:
        # A small routed line touches only pad A; pad B's direct copper contact
        # decides whether the second pad is already joined.
        for kind in ("rect", "ellipse"):
            for gap, expect_open in ((0.001, False), (0.002, True)):
                with self.subTest(kind=kind, gap=gap):
                    pads = [
                        _pad("a", "SIG", 0.0, 0.0, w=4.0, h=2.0, shape="ELLIPSE", line=11),
                        (_pad("b", "SIG", 3.0 + gap, 0.0, w=2.0, h=2.0, line=12)
                         if kind == "rect" else
                         _pad("b", "SIG", 3.0 + gap, 0.0, w=2.0, h=1.0, shape="ELLIPSE", line=12)),
                    ]
                    tracks = [_line("stub", "SIG", (0.0, 0.0), (0.5, 0.0), width=0.1)]
                    hits = _e008(_ir(pads, tracks))
                    self.assertEqual(len(hits), 1 if expect_open else 0)

    def test_rotated_90_and_270_rect_and_ellipse_pad_contact_boundaries(self) -> None:
        # Unrotated width=0.5 mm (hx=0.25), height=2.0 mm (hy=1.0).
        # Rotating 90° or 270° swaps extents so horizontal semi-extent becomes 1.0 mm.
        # With a 0.1 mm wide horizontal track (half-width 0.05) and tol=0.001,
        # contact holds at centre x <= 1.0 + 0.05 + 0.001 = 1.051.
        for shape in ("RECT", "ELLIPSE"):
            for rot in (90.0, 270.0):
                for d, expect_open in ((1.051, False), (1.052, True)):
                    with self.subTest(shape=shape, rot=rot, d=d):
                        pads = [
                            _pad("a", "SIG", 0.0, 0.0, w=0.5, h=2.0, shape=shape, rot=rot, line=11),
                            _pad("b", "SIG", 5.0, 0.0, w=1.0, h=1.0, line=12),
                        ]
                        tracks = [_line("top", "SIG", (d, 0.0), (5.0, 0.0), width=0.1)]
                        hits = _e008(_ir(pads, tracks))
                        self.assertEqual(len(hits), 1 if expect_open else 0)

    def test_rotated_45_deg_rect_pad_ccw_contact_boundary(self) -> None:
        # Pad 4.0 x 0.4 mm centered at (0,0), rotated +45° CCW -> long axis points
        # toward (+cos45, +sin45), tip edge at (√2, √2) ≈ (1.4142, 1.4142).
        # With line width 0.1 mm (half-width 0.05 mm), (1.44, 1.44) is within
        # 0.0365 mm of the tip and touches; (1.44, -1.44) is far away and does not.
        pad_a = _pad("a", "SIG", 0.0, 0.0, w=4.0, h=0.4, shape="RECT", rot=45.0, line=11)
        pad_b = _pad("b", "SIG", 5.0, 0.0, w=1.0, h=1.0, line=12)
        connected_ir = _ir([pad_a, pad_b], [_line("l1", "SIG", (1.44, 1.44), (5.0, 0.0), width=0.1)])
        disconnected_ir = _ir([pad_a, pad_b], [_line("l1", "SIG", (1.44, -1.44), (5.0, 0.0), width=0.1)])
        self.assertEqual(_e008(connected_ir), [])
        hits = _e008(disconnected_ir)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["connectivity_components"], 2)

    def test_multilayer_inner_copper_chain_through_vias_and_th_pad(self) -> None:
        pads = [
            _pad("p1", "SIG", 0.0, 0.0, layer=1, line=11),
            _through_pad("p2", "SIG", 10.0, 0.0, shape="ELLIPSE", line=12),
        ]
        tracks = [
            _line("top", "SIG", (0.0, 0.0), (2.0, 0.0), layer=1, width=0.2),
            _via("v1", "SIG", 2.0, 0.0, diameter=0.6),
            _line("in1", "SIG", (2.0, 0.0), (6.0, 0.0), layer=15, width=0.2),
            _via("v2", "SIG", 6.0, 0.0, diameter=0.6),
            _line("in2", "SIG", (6.0, 0.0), (10.0, 0.0), layer=16, width=0.2),
        ]
        ir = _ir(pads, tracks)
        self.assertEqual(_e008(ir), [])
        _, cov = _coverage(ir, _cfg())
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["status"], entry["objects_checked"]), ("executed", 1))

    def test_multilayer_different_inner_layers_without_via_is_open_circuit(self) -> None:
        pads = [
            _through_pad("p1", "SIG", 0.0, 0.0, shape="RECT", line=11),
            _through_pad("p2", "SIG", 10.0, 0.0, shape="RECT", line=12),
        ]
        tracks = [
            _line("in1", "SIG", (0.0, 0.0), (6.0, 0.0), layer=15, width=0.2),
            _line("in2", "SIG", (4.0, 0.0), (10.0, 0.0), layer=16, width=0.2),
        ]
        hits = _e008(_ir(pads, tracks))
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["connectivity_components"], 2)

    def test_contact_tolerance_is_configurable(self) -> None:
        pads = [_pad("p1", "SIG", 0.0, 0.0), _pad("p2", "SIG", 3.0, 0.0)]
        tracks = [
            _line("l1", "SIG", (0.0, 0.0), (1.0, 0.0), width=0.2),
            _line("l2", "SIG", (1.205, 0.0), (3.0, 0.0), width=0.2),  # copper gap 0.005
        ]
        ir = _ir(pads, tracks)
        self.assertEqual(len(_e008(ir, _cfg(True, contact_tolerance_mm=0.001))), 1)
        self.assertEqual(_e008(ir, _cfg(True, contact_tolerance_mm=0.005)), [])

    def test_pcb_scopes_are_isolated_for_same_net_name(self) -> None:
        p1_pads = [_pad("a1", "GND", 0.0, 0.0, pcb="P1"), _pad("a2", "GND", 2.0, 0.0, pcb="P1")]
        p1_tracks = [_line("p1l", "GND", (0.0, 0.0), (2.0, 0.0), pcb="P1")]
        p2_pads, p2_tracks = _islands("GND", pcb="P2")
        # Even identical coordinates on P1 must not connect P2's islands.
        p2_tracks = [
            _line("la_P2", "GND", (0.0, 0.0), (2.0, 0.0), pcb="P2", line=21),
            _line("lb_P2", "GND", (10.0, 0.0), (8.0, 0.0), pcb="P2", line=22),
        ]
        ir = _ir(p1_pads + p2_pads, p1_tracks + p2_tracks)
        hits = _e008(ir)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["pcb_uuid"], "P2")
        self.assertEqual(hits[0]["extra"]["pcb_scope"], "P2")
        report, cov = _coverage(ir, _cfg())
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["status"], entry["objects_checked"]), ("executed", 2))
        self.assertEqual(len([f for f in report["findings"] if f["rule_key"] == "physical_connectivity"]), 1)


class E008ConservativeBoundaryTests(unittest.TestCase):
    def _assert_indeterminate(self, ir, reason: str, *, object_type: str | None = None, cfg=None):
        cfg = cfg or _cfg()
        self.assertEqual(_e008(ir, cfg), [], "indeterminate net must not emit a false open-circuit finding")
        report = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, report)
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual(entry["status"], "na")
        self.assertEqual(entry["objects_checked"], 0)
        self.assertGreaterEqual(entry["indeterminate_count"], 1)
        self.assertFalse(entry["scope_complete"])
        self.assertFalse(entry["full_drc_equivalent"])
        indet = entry["indeterminate_objects"]
        self.assertTrue(any(x["reason"] == reason for x in indet), indet)
        if object_type is not None:
            self.assertTrue(any(x["object_type"] == object_type for x in indet))
        self.assertIn("indeterminate_objects", entry["scope_note"])
        return entry

    def test_arc_same_net_is_indeterminate_not_open_or_pass(self) -> None:
        pads, tracks = _islands()
        for arc_type in (None, "CENT"):
            with self.subTest(arc_type=arc_type):
                ir = _ir(pads, tracks + [_arc("arc1", "SIG", arc_type=arc_type)])
                entry = self._assert_indeterminate(ir, "unsupported_arc_type", object_type="ARC")
                self.assertIn("ARC", entry["scope_note"])

    def test_pour_poly_fill_and_unknown_named_copper_are_indeterminate(self) -> None:
        pads, tracks = _islands()
        for native_type in ("POUR", "POLY", "FILL", "REGION", "POURED", "FPC_FILL", "TEARDROP", "CIRCLE"):
            with self.subTest(native_type=native_type):
                ir = _ir(
                    pads,
                    tracks,
                    unmodeled=[
                        {
                            "id": "cu1",
                            "type": native_type,
                            "net_name": "SIG",
                            "pcb_uuid": PCB,
                            "file": FILE,
                            "line": 99,
                            "layer_id": 1,
                        }
                    ],
                )
                self._assert_indeterminate(ir, "unmodeled_copper_object", object_type=native_type)

    def test_via_variants_are_indeterminate(self) -> None:
        pads, tracks = _islands()
        cases = (
            (_via("v1", "SIG", 5.0, 0.0, via_type="BLIND"), "unsupported_via_type"),
            (_via("v1", "SIG", 5.0, 0.0, via_type="BURIED"), "unsupported_via_type"),
            (_via("v1", "SIG", 5.0, 0.0, via_type=None), "unsupported_via_type"),
            (_via("v1", "SIG", 5.0, 0.0, via_shape="SQUARE"), "unsupported_via_shape"),
            (_via("v1", "SIG", 5.0, 0.0, layer_id=1), "unsupported_via_span"),
            (_via("v1", "SIG", 5.0, 0.0, unused_inner_layers=[15]), "unsupported_via_span"),
            (_via("v1", "SIG", 5.0, 0.0, diameter=0.0), "invalid_via_geometry"),
        )
        for track, reason in cases:
            with self.subTest(reason=reason, track=track):
                entry = self._assert_indeterminate(
                    _ir(pads, tracks + [track]), reason, object_type="VIA"
                )
                self.assertIn("过孔", entry["scope_note"])

    def test_pad_variants_are_indeterminate(self) -> None:
        _, tracks = _islands()
        cases = (
            (_pad("b", "SIG", 10.0, 0.0, shape="POLYGON", geometry_type="polygon"), "unsupported_pad_shape"),
            (_pad("b", "SIG", 10.0, 0.0, shape="CIRCLE"), "unsupported_pad_shape"),
            (_pad("b", "SIG", 10.0, 0.0, rot=None), "unsupported_pad_rotation"),
            (_pad("b", "SIG", 10.0, 0.0, rot=float("nan")), "unsupported_pad_rotation"),
            (_pad("b", "SIG", 10.0, 0.0, layer=None), "unsupported_pad_layer"),
            (_pad("b", "SIG", 10.0, 0.0, hole_width_mm=0.5, hole_height_mm=0.5), "unsupported_pad_hole_or_slot"),
            (_pad("b", "SIG", 10.0, 0.0, hole_width_mm=0.5, hole_height_mm=0.2), "unsupported_pad_hole_or_slot"),
            (_pad("b", "SIG", 10.0, 0.0, layer=12, hole_width_mm=0.5, hole_height_mm=0.5, hole_type="SQUARE"), "unsupported_pad_hole_or_slot"),
            (_pad("b", "SIG", 10.0, 0.0, layer=12, hole_width_mm=0.5, hole_height_mm=0.4, hole_type="ROUND"), "unsupported_pad_hole_or_slot"),
            (_pad("b", "SIG", 10.0, 0.0, layer=12, w=1.0, h=1.0, hole_width_mm=1.0, hole_height_mm=1.0, hole_type="ROUND"), "invalid_pad_hole_geometry"),
            (_pad("b", "SIG", 10.0, 0.0, layer=1, hole_width_mm=0.5, hole_height_mm=0.5, hole_type="ROUND"), "unsupported_pad_layer"),
            (_pad("b", "SIG", 10.0, 0.0, corner_radius_mm=0.05), "unsupported_pad_variant"),
            (_pad("b", "SIG", 10.0, 0.0, pad_offset_x_mm=0.05), "unsupported_pad_variant"),
            (_pad("b", "SIG", 10.0, 0.0, special_pad_types=["BRIDGE"]), "unsupported_pad_variant"),
            (_pad("b", "SIG", 10.0, 0.0, pad_type="HOLE"), "__outside__"),
        )
        for pad, reason in cases:
            with self.subTest(reason=reason, pad={k: pad.get(k) for k in ("shape", "rotation_deg", "layer_id", "pad_type")}):
                ir = _ir([_pad("a", "SIG", 0.0, 0.0), pad], tracks)
                if reason == "__outside__":
                    # HOLE/non-plated pads are not copper conductors for E007/E008 grouping.
                    self.assertEqual(_e008(ir), [])
                    cov_entry = build_coverage(ir, _cfg(), run_rules(ir, _cfg()))["rules"]["physical_connectivity"]
                    self.assertEqual(cov_entry["status"], "na")
                    continue
                self._assert_indeterminate(ir, reason, object_type="pad")

    def test_footprint_instance_on_bottom_or_missing_parent_is_indeterminate(self) -> None:
        _, tracks = _islands()
        pad = _pad("b", "SIG", 10.0, 0.0, source="footprint_instance", component_id="u2", layer=1)
        ir = _ir([_pad("a", "SIG", 0.0, 0.0), pad], tracks, components=[{"id": "u2", "layer_id": 2}])
        self._assert_indeterminate(ir, "unsupported_pad_layer", object_type="pad")
        ir_missing = _ir([_pad("a", "SIG", 0.0, 0.0), pad], tracks, components=[])
        self._assert_indeterminate(ir_missing, "unsupported_pad_layer", object_type="pad")

    def test_line_missing_layer_or_invalid_width_is_indeterminate(self) -> None:
        pads = [_pad("a", "SIG", 0.0, 0.0), _pad("b", "SIG", 10.0, 0.0)]
        tracks = [_line("la", "SIG", (0.0, 0.0), (2.0, 0.0), layer=1), _line("lb", "SIG", (10.0, 0.0), (8.0, 0.0))]
        self._assert_indeterminate(_ir(pads, tracks + [_line("lc", "SIG", (4.0, 0.0), (5.0, 0.0), layer=None)]), "unsupported_line_layer", object_type="LINE")
        self._assert_indeterminate(_ir(pads, tracks + [_line("lc", "SIG", (4.0, 0.0), (5.0, 0.0), width=0.0)]), "invalid_line_geometry", object_type="LINE")
        self._assert_indeterminate(_ir(pads, tracks + [_line("lc", "SIG", (4.0, 0.0), (5.0, 0.0), layer=11)]), "unsupported_line_layer", object_type="LINE")

    def test_other_net_unsupported_objects_do_not_block_target_net(self) -> None:
        pads, tracks = _islands("SIG")
        ir = _ir(
            pads,
            tracks + [_arc("other_arc", "OTHER")],
            unmodeled=[
                {"id": "cu_other", "type": "POUR", "net_name": "OTHER", "pcb_uuid": PCB, "file": FILE, "line": 98, "layer_id": 1}
            ],
        )
        hits = _e008(ir)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["location"]["net_name"], "SIG")
        _, cov = _coverage(ir, _cfg())
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["status"], entry["objects_checked"]), ("executed", 1))
        self.assertNotIn("indeterminate_count", entry)

    def test_mixed_complete_and_indeterminate_nets_disclose_partial_coverage(self) -> None:
        pads_a, tracks_a = _islands("SIG")
        pads_b, tracks_b = _islands("OTHER")
        ir = _ir(
            pads_a + pads_b,
            tracks_a + tracks_b + [_arc("arc_other", "OTHER")],
            unmodeled=[
                {"id": "cu_other", "type": "POUR", "net_name": "OTHER", "pcb_uuid": PCB, "file": FILE, "line": 98, "layer_id": 1}
            ],
        )
        report, cov = _coverage(ir, _cfg())
        hits = [f for f in report["findings"] if f["rule_key"] == "physical_connectivity"]
        self.assertEqual([f["location"]["net_name"] for f in hits], ["SIG"])
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["status"], entry["objects_checked"]), ("executed", 1))
        self.assertEqual(entry["indeterminate_count"], 2)
        self.assertFalse(entry["scope_complete"])
        self.assertFalse(entry["full_drc_equivalent"])
        self.assertEqual({x["object_type"] for x in entry["indeterminate_objects"]}, {"ARC", "POUR"})
        self.assertIn("另有 2 个", entry["reason"])


class E008Case2ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ir = parse_eprj3_project(CASE2).to_dict()

    def test_parser_exposes_additive_geometry_and_unmodeled_copper_without_breaking_ir(self) -> None:
        pads = self.ir["pcb"]["pads"]
        self.assertEqual(len(pads), 30)
        for pad in pads:
            self.assertIn("rotation_deg", pad)
            self.assertIn("corner_radius_mm", pad)
            self.assertIn("special_pad_types", pad)
            # Existing fields and units remain untouched.
            self.assertEqual(pad["shape"], "RECT")
            self.assertEqual(pad["layer_id"], 1)
            self.assertGreater(pad["width_mm"], 0)
            self.assertGreater(pad["height_mm"], 0)
        self.assertTrue(all(abs(p["rotation_deg"] % 180.0) <= 1e-6 for p in pads))
        vias = [t for t in self.ir["pcb"]["tracks"] if t["type"] == "VIA"]
        self.assertEqual(len(vias), 10)
        self.assertTrue(all(v.get("via_type") == "NORMAL" for v in vias))
        docs = self.ir["pcb"]["documents"]
        self.assertEqual(len(docs), 1)
        unmodeled = docs[0].get("unmodeled_copper", [])
        self.assertEqual({(u["type"], u["net_name"], u["layer_id"]) for u in unmodeled}, {("POUR", "GND", 15), ("POUR", "VCC3V3", 16)})
        self.assertTrue(all(u["file"] == FILE and u["line"] > 0 for u in unmodeled))

    def test_real_original_board_evaluated_nets_connected_and_pours_indeterminate(self) -> None:
        cfg = _cfg(True)
        report = run_rules(self.ir, cfg)
        self.assertEqual([f for f in report["findings"] if f["rule_key"] == "physical_connectivity"], [])
        cov = build_coverage(self.ir, cfg, report)
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual(entry["rule_id"], "E008")
        self.assertEqual(entry["status"], "executed")
        self.assertEqual(entry["objects_checked"], 6)
        self.assertEqual(entry["indeterminate_count"], 2)
        self.assertFalse(entry["scope_complete"])
        self.assertFalse(entry["full_drc_equivalent"])
        indet = entry["indeterminate_objects"]
        self.assertEqual({(x["object_type"], x["net_name"], x["reason"]) for x in indet}, {("POUR", "GND", "unmodeled_copper_object"), ("POUR", "VCC3V3", "unmodeled_copper_object")})
        self.assertTrue(all(x["file"] == FILE and x["line"] > 0 and x["pcb_uuid"] for x in indet))
        analysis = evaluate_physical_connectivity(self.ir)
        evaluated = {x["net_name"]: x for x in analysis["evaluated"]}
        self.assertEqual(set(evaluated), {"ANT_FEED", "ANT_MAIN", "MCU_ADC0", "MCU_HSE_IN", "MCU_HSE_OUT", "VDD24V"})
        for item in evaluated.values():
            self.assertEqual(len(item["components"]), 1)
            self.assertGreaterEqual(item["pad_count"], 2)
            self.assertGreaterEqual(item["components"][0]["copper_object_count"], item["pad_count"])
        self.assertEqual(analysis["skipped_unrouted_net_count"], 0)

    def test_real_parsed_board_with_one_cut_line_reports_mcu_adc0_open(self) -> None:
        # A single removed top line (source line 799) isolates R1's ADC pad
        # from the other three MCU_ADC0 pads; this is a bad variant derived
        # from real parsed copper, replayed entirely from repository data.
        bad = copy.deepcopy(self.ir)
        removed_id = "ef79f5d50cda446a"
        before = len(bad["pcb"]["tracks"])
        bad["pcb"]["tracks"] = [
            t for t in bad["pcb"]["tracks"]
            if not (t.get("id") == removed_id and t.get("type") == "LINE")
        ]
        self.assertEqual(len(bad["pcb"]["tracks"]), before - 1)
        cfg = _cfg(True)
        report = run_rules(bad, cfg)
        hits = [f for f in report["findings"] if f["rule_key"] == "physical_connectivity"]
        self.assertEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual((hit["rule_id"], hit["location"]["net_name"]), ("E008", "MCU_ADC0"))
        self.assertEqual(hit["location"]["file"], FILE)
        self.assertIsInstance(hit["location"]["line"], int)
        extra = hit["extra"]
        self.assertEqual(extra["connectivity_components"], 2)
        self.assertEqual(extra["component_count"], 2)
        self.assertEqual(extra["pad_count"], 4)
        self.assertGreaterEqual(extra["routed_object_count"], 1)
        self.assertEqual(len(extra["components"]), 2)
        self.assertEqual(sorted(c["pad_count"] for c in extra["components"]), [1, 3])
        for comp in extra["components"]:
            self.assertGreaterEqual(comp["copper_object_count"], 1)
            self.assertTrue(comp["copper_objects"])
            self.assertTrue(comp["pads"])
        self.assertTrue(extra["pcb_uuid"])
        cov = build_coverage(bad, cfg, report)
        entry = cov["rules"]["physical_connectivity"]
        self.assertEqual((entry["status"], entry["objects_checked"], entry["indeterminate_count"]), ("executed", 6, 2))

    def test_real_original_board_default_remains_opt_in(self) -> None:
        cfg = copy.deepcopy(DEFAULT_RULES_CONFIG)
        report = run_rules(self.ir, cfg)
        self.assertEqual([f for f in report["findings"] if f["rule_key"] == "physical_connectivity"], [])
        cov = build_coverage(self.ir, cfg, report)
        self.assertEqual(cov["rules"]["physical_connectivity"]["status"], "disabled")


class E008Case3ThroughHoleProjectionTests(unittest.TestCase):
    """The shipped original weather-station board exercises real ELLIPSE/ROUND pad records."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ir = parse_eprj3_project(CASE3).to_dict()

    def test_original_p2_round_holes_and_elliptical_pads_are_fully_modelled(self) -> None:
        p2 = [p for p in self.ir["pcb"]["pads"] if p.get("component_designator") == "P2"]
        self.assertEqual(len(p2), 4)
        self.assertEqual([p["num"] for p in p2], ["1", "2", "3", "4"])
        self.assertEqual([p["shape"] for p in p2], ["RECT", "ELLIPSE", "ELLIPSE", "ELLIPSE"])
        self.assertTrue(all(
            p["layer_id"] == 12 and p["plated"] is True and p["pad_type"] == "NORMAL"
            and p["hole_type"] == "ROUND" and abs(p["hole_width_mm"] - p["hole_height_mm"]) <= 1e-9
            for p in p2
        ))

        analysis = evaluate_physical_connectivity(self.ir, CONTACT_TOLERANCE_MM)
        self.assertEqual(analysis["findings"], [])
        evaluated = {item["net_name"]: item for item in analysis["evaluated"]}
        self.assertEqual(len(evaluated), 29)
        self.assertEqual(len(analysis["indeterminate"]), 0)
        self.assertEqual([x for x in analysis["indeterminate"] if x["object_type"] == "POUR"], [])
        for net in ("IO13", "IO14", "IO27", "IO33"):
            item = evaluated[net]
            self.assertEqual(len(item["components"]), 1, net)
            self.assertEqual(item["components"][0]["pad_count"], 2, net)
            self.assertEqual({p["designator"] for p in item["components"][0]["pads"]}, {"P2", "U1"})
        for net in ("3V3", "BAT", "LED_A", "LED_P", "SCL", "SDA"):
            self.assertIn(net, evaluated, net)
            self.assertEqual(len(evaluated[net]["components"]), 1, net)


if __name__ == "__main__":
    unittest.main()
