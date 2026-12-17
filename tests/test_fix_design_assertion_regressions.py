# -*- coding: utf-8 -*-
"""FIX-14/15/16/17/34 断言引擎回归：引脚拓扑、规则依赖、有限值、严格 schema、聚合/跳过、共享物料判定。"""
from __future__ import annotations

import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eprj3_doctor.design_tests import (
    SPEC_SCHEMA,
    _assert_board_outline_unchanged,
    _assert_component_value_equals,
    _assert_net_track_length_max,
    _assert_no_new_findings,
    _assert_pad_distance_max,
    _assert_position_unchanged,
    _assert_procurement_spec_matches_design,
    _assert_track_width_min,
    _assert_via_count_change,
    load_spec_file,
    loads_spec_json,
    run_design_tests,
    validate_spec,
)
from eprj3_doctor.fix_contract import finding_fid
from eprj3_doctor.material_snapshot import build_snapshot, evaluate_material_spec
from eprj3_doctor.pin_topology import extract_pin_nets, sch_pcb_pin_net_consistency
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules_config import load_rules_config

REPO = Path(__file__).resolve().parents[1]
GOOD = REPO / "tests" / "fixtures" / "good-board" / "project"
SILK = REPO / "tests" / "fixtures" / "silk-over-pad" / "project"


def _spec(tests, **extra):
    return {"schema_version": SPEC_SCHEMA, "tests": tests, **extra}


def _pin(comp_id, designator, num, x=0.0, y=0.0, *, nc=False):
    return {"component_id": comp_id, "designator": designator, "pin_number": str(num),
            "x_raw": float(x), "y_raw": float(y), "nc": nc}


def _wire(x1, y1, x2, y2):
    return {"kind": "schematic_wire_line", "start_x_raw": x1, "start_y_raw": y1,
            "end_x_raw": x2, "end_y_raw": y2}


def _label(name, x=0.0, y=0.0):
    return {"net_name": name, "x_raw": float(x), "y_raw": float(y)}


def _topo_ir(sch_components, pcb_components, pads, pages, documents):
    return {
        "schematics": {"components": sch_components, "pages": pages},
        "pcb": {"components": pcb_components, "pads": pads, "documents": documents},
        "devices": {}, "nets": [],
    }


class PinTopologyBoundaryTest(unittest.TestCase):
    def test_duplicate_schematic_same_board_inconclusive_not_first(self):
        sch = [
            {"id": "s1", "kind": "device", "designator": "R1", "board_uuid": "b1"},
            {"id": "s2", "kind": "device", "designator": "R1", "board_uuid": "b1"},
        ]
        page = {"uuid": "pg1", "wire_lines": [], "ports": [],
                "pins": [_pin("s1", "R1", 1, 0, 0), _pin("s2", "R1", 1, 20, 0)],
                "net_labels": [_label("VCC", 0, 0), _label("VCC", 20, 0)]}
        ir = _topo_ir(sch, [{"id": "p1", "designator": "R1", "board_uuid": "b1"}],
                      [{"id": "pad1", "component_id": "p1", "num": "1", "net_name": "VCC"}],
                      [page], [{"uuid": "d1", "title": "PCB1", "board_uuid": "b1"}])
        res = sch_pcb_pin_net_consistency(ir, "R1")
        self.assertEqual(res["overall"], "inconclusive")
        self.assertEqual(res["reason"], "ambiguous_identity")
        self.assertEqual(res["sch_candidate_count"], 2)
        self.assertNotEqual(res["coverage_status"], "full")
        self.assertEqual(res["mismatch_count"], 0)
        r = run_design_tests(_spec([
            {"id": "P", "assert": "pin_net_consistency", "target": {"designator": "R1", "board": "PCB1"}}
        ]), ir)
        self.assertEqual(r["results"][0]["status"], "INCONCLUSIVE")
        self.assertNotEqual(r["exit_code"], 0)

    def test_multiboard_board_selector_passed_and_isolated(self):
        sch = [
            {"id": "s1", "kind": "device", "designator": "R1", "board_uuid": "b1"},
            {"id": "s2", "kind": "device", "designator": "R1", "board_uuid": "b2"},
        ]
        page = {"uuid": "pg1", "wire_lines": [], "ports": [],
                "pins": [_pin("s1", "R1", 1, 0, 0), _pin("s2", "R1", 1, 20, 0)],
                "net_labels": [_label("VCC", 0, 0), _label("GND", 20, 0)]}
        pcb = [
            {"id": "p1", "designator": "R1", "board_uuid": "b1"},
            {"id": "p2", "designator": "R1", "board_uuid": "b2"},
        ]
        pads = [
            {"id": "p1:1", "component_id": "p1", "num": "1", "net_name": "VCC"},
            {"id": "p2:1", "component_id": "p2", "num": "1", "net_name": "VCC"},
        ]
        docs = [{"uuid": "doc1", "title": "PCB1", "board_uuid": "b1"},
                {"uuid": "doc2", "title": "PCB2", "board_uuid": "b2"}]
        ir = _topo_ir(sch, pcb, pads, [page], docs)
        self.assertEqual(sch_pcb_pin_net_consistency(ir, "R1")["reason"], "ambiguous_identity")
        ok = sch_pcb_pin_net_consistency(ir, "R1", "PCB1")
        self.assertEqual((ok["overall"], ok["board_uuid"], ok["coverage_status"]), ("consistent", "b1", "full"))
        bad = sch_pcb_pin_net_consistency(ir, "R1", "PCB2")
        self.assertEqual((bad["overall"], bad["board_uuid"], bad["coverage_status"]), ("mismatch", "b2", "partial"))
        self.assertEqual(sch_pcb_pin_net_consistency(ir, "R1", "doc2")["overall"], "mismatch")
        pass_r = run_design_tests(_spec([
            {"id": "P", "assert": "pin_net_consistency", "target": {"designator": "R1", "board": "PCB1"}}
        ]), ir)
        self.assertEqual(pass_r["results"][0]["status"], "PASS")
        fail_r = run_design_tests(_spec([
            {"id": "P", "assert": "pin_net_consistency", "target": {"designator": "R1", "board": "PCB2"}}
        ]), ir)
        self.assertEqual(fail_r["results"][0]["status"], "FAIL")
        self.assertEqual(fail_r["results"][0]["reason"], "pin_net_mismatch")
        self.assertEqual(fail_r["results"][0]["actual"]["coverage_status"], "partial")

    def test_nc_with_real_pcb_net_confirmed_mismatch_not_full(self):
        sch = [{"id": "s1", "kind": "device", "designator": "R1", "board_uuid": "b1"}]
        page = {"uuid": "pg1", "wire_lines": [], "net_labels": [], "ports": [],
                "pins": [_pin("s1", "R1", 1, 0, 0, nc=True)]}
        pcb = [{"id": "p1", "designator": "R1", "board_uuid": "b1"}]
        pads = [{"id": "p1:1", "component_id": "p1", "num": "1", "net_name": "VCC"}]
        ir = _topo_ir(sch, pcb, pads, [page], [{"uuid": "d1", "title": "PCB1", "board_uuid": "b1"}])
        res = sch_pcb_pin_net_consistency(ir, "R1")
        self.assertEqual(res["overall"], "mismatch")
        self.assertEqual(res["reason"], "confirmed_pin_net_mismatch")
        self.assertEqual(res["mismatch_count"], 1)
        self.assertEqual(len(res["nc_conflicts"]), 1)
        self.assertEqual(res["confirmed_mismatches"][0]["conflict"], "nc_with_pcb_net")
        self.assertEqual(res["pins"][0]["effective_status"], "mismatch")
        self.assertEqual(res["coverage_status"], "partial")
        r = run_design_tests(_spec([
            {"id": "P", "assert": "pin_net_consistency", "target": {"designator": "R1"}}
        ]), ir)
        self.assertEqual(r["results"][0]["status"], "FAIL")
        self.assertEqual(r["results"][0]["actual"]["mismatch_count"], 1)
        # NC 且 PCB 真正无网络：明确一致，可作为 full 覆盖。
        pads_ok = [{"id": "p1:1", "component_id": "p1", "num": "1", "net_name": None}]
        ir_ok = _topo_ir(sch, pcb, pads_ok, [page], [{"uuid": "d1", "title": "PCB1", "board_uuid": "b1"}])
        ok = sch_pcb_pin_net_consistency(ir_ok, "R1")
        self.assertEqual((ok["overall"], ok["coverage_status"], ok["pins"][0]["status"]), ("consistent", "full", "nc"))

    def test_t_junction_and_mid_segment_pin_are_resolved(self):
        sch = [{"id": "s1", "kind": "device", "designator": "R1", "board_uuid": "b1"}]
        page = {"uuid": "pg1", "ports": [], "net_labels": [_label("SIG", 0, 0)],
                "pins": [_pin("s1", "R1", 1, 5, 0), _pin("s1", "R1", 2, 10, 10)],
                "wire_lines": [_wire(0, 0, 20, 0), _wire(10, 0, 10, 10)]}
        pcb = [{"id": "p1", "designator": "R1", "board_uuid": "b1"}]
        pads = [
            {"id": "p1:1", "component_id": "p1", "num": "1", "net_name": "SIG"},
            {"id": "p1:2", "component_id": "p1", "num": "2", "net_name": "SIG"},
        ]
        ir = _topo_ir(sch, pcb, pads, [page], [{"uuid": "d1", "title": "PCB1", "board_uuid": "b1"}])
        pn = extract_pin_nets(ir)
        entries = pn["pin_nets_by_component"]["s1"]
        self.assertEqual({e["status"] for e in entries.values()}, {"resolved"})
        self.assertEqual({e["net"] for e in entries.values()}, {"SIG"})
        self.assertGreaterEqual(pn["diagnostics"]["mid_segment_pin_count"], 1)
        self.assertGreaterEqual(pn["diagnostics"]["t_junction_count"], 1)
        res = sch_pcb_pin_net_consistency(ir, "R1")
        self.assertEqual((res["overall"], res["coverage_status"]), ("consistent", "full"))
        r = run_design_tests(_spec([
            {"id": "P", "assert": "pin_net_consistency", "target": {"designator": "R1"}}
        ]), ir)
        self.assertEqual(r["results"][0]["status"], "PASS")
        # 断开 T 接后中段引脚仍解析，但竖线末端引脚变为无网络源 → 降级 partial/INCONCLUSIVE。
        broken = copy.deepcopy(ir)
        broken["schematics"]["pages"][0]["wire_lines"][1] = _wire(10, 2, 10, 10)
        res_bad = sch_pcb_pin_net_consistency(broken, "R1")
        self.assertEqual(res_bad["overall"], "inconclusive")
        self.assertEqual(res_bad["coverage_status"], "partial")
        self.assertGreaterEqual(res_bad["inconclusive_count"], 1)


def _nn_finding(rule, severity="warning", designator="R1", message="m"):
    return {"rule_id": rule, "severity": severity, "designator": designator,
            "extra": {"scope": "silk"}, "location": {"file": "pcb/PCB1.epcb2", "line": 1},
            "message": message}


def _nn_ctx(before_findings, after_findings, rules):
    return {
        "before_snapshot": {"findings": before_findings, "config": {"config_sha256": "a" * 64}},
        "after_report": {"findings": after_findings},
        "coverage": {"effective_config": {"sha256": "a" * 64}, "rules": rules},
    }


class NoNewFindingsRuleStatusTest(unittest.TestCase):
    def test_real_coverage_rule_id_mapping_disabled_before_baseline_inconclusive(self):
        ir = parse_eprj3_project(GOOD).to_dict()
        cfg = load_rules_config()
        cfg["rules"]["silkscreen_clearance"]["enabled"] = False
        for rid in ("W001", "silkscreen_clearance"):
            with self.subTest(rule=rid):
                spec = _spec([{"id": "N", "assert": "no_new_findings",
                               "severity": ["warning"], "rule_ids": [rid]}])
                r = run_design_tests(spec, ir, before_ir=ir, cfg=cfg)
                res = r["results"][0]
                self.assertEqual(res["status"], "INCONCLUSIVE")
                self.assertEqual(res["reason"], "relied_rule_disabled")
                self.assertEqual(res["actual"]["unresolved_rules"][rid], "disabled")
                self.assertIn(rid, res["actual"]["relied_rules"])
                self.assertEqual((r["overall_status"], r["exit_code"]), ("INCONCLUSIVE", 3))

    def test_enabled_same_input_uses_real_findings(self):
        silk_ir = parse_eprj3_project(SILK).to_dict()
        cfg = load_rules_config()
        spec = _spec([{"id": "N", "assert": "no_new_findings",
                       "severity": ["warning"], "rule_ids": ["W001"]}])
        same = run_design_tests(spec, silk_ir, before_ir=silk_ir, cfg=cfg)
        self.assertEqual(same["results"][0]["status"], "PASS")
        self.assertIn("W001", same["results"][0]["actual"]["relied_rules"])
        good_ir = parse_eprj3_project(GOOD).to_dict()
        new = run_design_tests(spec, silk_ir, before_ir=good_ir, cfg=cfg)
        self.assertEqual(new["results"][0]["status"], "FAIL")
        self.assertEqual(new["results"][0]["reason"], "new_findings")
        self.assertTrue(any(n["rule_id"] == "W001" for n in new["results"][0]["actual"]["new"]))

    def test_disabled_after_enabled_baseline_still_guarded(self):
        from eprj3_doctor.baseline import create_baseline
        baseline = create_baseline(SILK)
        silk_ir = parse_eprj3_project(SILK).to_dict()
        cfg = load_rules_config()
        cfg["rules"]["silkscreen_clearance"]["enabled"] = False
        spec = _spec([{"id": "N", "assert": "no_new_findings", "rule_ids": ["W001"]}])
        r = run_design_tests(spec, silk_ir, baseline=baseline, cfg=cfg)
        self.assertEqual(r["results"][0]["status"], "INCONCLUSIVE")
        self.assertIn(r["results"][0]["reason"], ("relied_rule_disabled", "config_changed"))
        self.assertNotEqual(r["exit_code"], 0)

    def test_na_and_unknown_relied_statuses_inconclusive(self):
        for entry, expected in (
            ({"silkscreen_clearance": {"rule_id": "W001", "status": "na"}}, "na"),
            ({"silkscreen_clearance": {"rule_id": "W001", "status": "unknown"}}, "unknown"),
            ({}, "unknown"),
        ):
            with self.subTest(entry=entry):
                r = _assert_no_new_findings(
                    {"id": "N", "assert": "no_new_findings", "severity": ["warning"], "rule_ids": ["W001"]},
                    _nn_ctx([], [], entry))
                self.assertEqual(r["status"], "INCONCLUSIVE")
                self.assertEqual(r["reason"], "relied_rule_disabled")
                self.assertEqual(r["actual"]["unresolved_rules"]["W001"], expected)

    def test_string_filters_are_single_values_not_character_sets(self):
        f = _nn_finding("W001", "warning")
        ctx = _nn_ctx([], [f], {"silkscreen_clearance": {"rule_id": "W001", "status": "executed"}})
        t = {"id": "N", "assert": "no_new_findings", "severity": "warning", "rule_ids": "W001"}
        self.assertTrue(validate_spec(_spec([t]))[0])
        r = _assert_no_new_findings(t, ctx)
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["actual"]["new"][0]["rule_id"], "W001")
        # rule_ids 字符串只选 W001；既有 W001 不新增，另一个 W002 新告警被过滤掉。
        f2 = _nn_finding("W002", "warning")
        ctx2 = _nn_ctx([{"fid": finding_fid(f), "rule_id": "W001", "severity": "warning"}], [f, f2],
                       {"silkscreen_clearance": {"rule_id": "W001", "status": "executed"},
                        "bom_and_lcsc_part": {"rule_id": "W002", "status": "executed"}})
        self.assertEqual(_assert_no_new_findings(t, ctx2)["status"], "PASS")


def _comp(cid="c1", desig="R1", x=0.0, y=0.0, **extra):
    out = {"id": cid, "designator": desig, "x_mm": x, "y_mm": y, "angle": 0.0, "layer_id": 1,
           "footprint_uuid": "fp1", "footprint_title": "R0603", "name": "R0603",
           "device_uuid": "d1", "value": "10k", "manufacturer_part": "MPN", "supplier_part": "C1",
           "attrs": {"Value": "10k"}, "board_uuid": "b1", "pcb": "PCB1",
           "file": "pcb/PCB1.epcb2", "line": 1}
    out.update(extra)
    return out


def _pad(pid="p1", cid="c1", desig="R1", num="1", net="VCC", x=0.0, y=0.0, w=1.0):
    return {"id": pid, "component_id": cid, "component_designator": desig, "num": num,
            "net_name": net, "center_x_mm": x, "center_y_mm": y, "layer_id": 1,
            "shape": "RECT", "width_mm": w, "height_mm": w, "plated": True}


def _runtime_ctx(*, before_components=None, after_components=None, pads=None, tracks=None,
                 before_outlines=None, after_outlines=None):
    return {
        "after_components": after_components or [], "before_components": before_components or [],
        "after_pads": pads or [], "before_pads": pads or [], "after_sch_components": [], "devices": {"d1": {}},
        "bom": [], "boards": [{"uuid": "doc1", "title": "PCB1", "board_uuid": "b1"}],
        "before_snapshot": {"components": before_components or [], "pads": pads or [], "tracks": tracks or [],
                            "outlines": before_outlines or [], "findings": [], "config": {"config_sha256": "a"}},
        "after_ir": {"pcb": {"tracks": tracks or [], "board_outlines": after_outlines or []}},
        "coverage": {"effective_config": {"sha256": "a"}, "rules": {}},
        "after_report": {"findings": []},
    }


def _geometric_specs():
    return {
        "position_unchanged": ({"id": "T", "assert": "position_unchanged", "target": {"designator": "J1"},
                                "tolerance_mm": 0.05}, "tolerance_mm"),
        "board_outline_unchanged": ({"id": "T", "assert": "board_outline_unchanged", "tolerance_mm": 0.01},
                                    "tolerance_mm"),
        "pad_distance_max": ({"id": "T", "assert": "pad_distance_max",
                              "from": {"designator": "U1", "pad": "1"},
                              "to": {"designator": "C5", "pad": "1"}, "max_mm": 3.0}, "max_mm"),
        "track_width_min": ({"id": "T", "assert": "track_width_min", "net": "VCC", "min_mm": 0.2}, "min_mm"),
        "net_track_length_max": ({"id": "T", "assert": "net_track_length_max", "net": "VCC", "max_mm": 10.0},
                                 "max_mm"),
    }


class FiniteThresholdTest(unittest.TestCase):
    def _outline(self, width=10.0):
        return {"id": "o1", "geometry": {"kind": "rect", "closed": True,
                                         "points_mm": [[0, 0], [width, 0], [width, 10], [0, 10]]}}

    def test_validate_rejects_nan_infinity_for_five_geometry_assertions(self):
        for name, (base, key) in _geometric_specs().items():
            for bad in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(assertion=name, value=bad):
                    test = {**base, key: bad}
                    ok, errors = validate_spec(_spec([test]))
                    self.assertFalse(ok)
                    self.assertTrue(any(key in e or "有限" in e for e in errors), errors)
                    r = run_design_tests(_spec([test]), _runtime_ctx())
                    self.assertEqual((r["overall_status"], r["exit_code"]), ("ERROR", 2))
        # 位置/角度相对容差同样只接受有限非负数。
        pos = _geometric_specs()["position_unchanged"][0]
        for key in ("tolerance_mm", "angle_tolerance_deg"):
            for bad in (float("nan"), float("inf"), float("-inf"), True, -0.1):
                self.assertFalse(validate_spec(_spec([{**pos, key: bad}]))[0], (key, bad))
        for assertion, extra in (
            ("component_value_equals", {"target": {"designator": "R1"}, "expected_value": "10k", "rel_tol": float("nan")}),
            ("procurement_spec_matches_design", {"target": {"designator": "R1"}, "rel_tol": float("inf")}),
        ):
            self.assertFalse(validate_spec(_spec([{"id": "T", "assert": assertion, **extra}]))[0])

    def test_runtime_bad_threshold_never_pass_and_finite_still_fail_violations(self):
        bad_values = (float("nan"), float("inf"), float("-inf"))
        before = [_comp("c1", "J1", x=0.0, y=0.0)]
        after = [_comp("c1", "J1", x=5.0, y=0.0)]
        pos_ctx = _runtime_ctx(before_components=before, after_components=after)
        pos_t = _geometric_specs()["position_unchanged"][0]
        for bad in bad_values:
            self.assertEqual(_assert_position_unchanged({**pos_t, "tolerance_mm": bad}, pos_ctx)["status"],
                             "INCONCLUSIVE")
            self.assertEqual(_assert_position_unchanged({**pos_t, "angle_tolerance_deg": bad}, pos_ctx)["status"],
                             "INCONCLUSIVE")
        self.assertEqual(_assert_position_unchanged(pos_t, pos_ctx)["status"], "FAIL")
        self.assertEqual(_assert_position_unchanged({**pos_t, "tolerance_mm": True}, pos_ctx)["status"],
                         "INCONCLUSIVE")
        bad_angle_ctx = _runtime_ctx(
            before_components=[_comp("c1", "J1", x=0.0, y=0.0, angle=float("nan"))],
            after_components=after)
        self.assertEqual(_assert_position_unchanged({**pos_t, "check_angle": True}, bad_angle_ctx)["status"],
                         "INCONCLUSIVE")

        outline_ctx = _runtime_ctx(before_outlines=[self._outline(10)], after_outlines=[self._outline(12)])
        outline_t = _geometric_specs()["board_outline_unchanged"][0]
        for bad in bad_values:
            self.assertEqual(_assert_board_outline_unchanged({**outline_t, "tolerance_mm": bad}, outline_ctx)["status"],
                             "INCONCLUSIVE")
        self.assertEqual(_assert_board_outline_unchanged(outline_t, outline_ctx)["status"], "FAIL")

        comps = [_comp("c1", "U1"), _comp("c2", "C5")]
        pads = [_pad("c1:1", "c1", "U1", "1", x=0, y=0), _pad("c2:1", "c2", "C5", "1", x=2, y=0)]
        pad_ctx = _runtime_ctx(after_components=comps, pads=pads)
        pad_t = _geometric_specs()["pad_distance_max"][0]
        for bad in bad_values:
            self.assertEqual(_assert_pad_distance_max({**pad_t, "max_mm": bad}, pad_ctx)["status"], "INCONCLUSIVE")
        self.assertEqual(_assert_pad_distance_max({**pad_t, "max_mm": 1.0}, pad_ctx)["status"], "FAIL")

        tracks = [{"id": "t1", "type": "LINE", "net_name": "VCC", "width_mm": 0.2,
                   "start_x_mm": 0, "start_y_mm": 0, "end_x_mm": 5, "end_y_mm": 0}]
        track_ctx = _runtime_ctx(tracks=tracks)
        width_t = _geometric_specs()["track_width_min"][0]
        length_t = _geometric_specs()["net_track_length_max"][0]
        for bad in bad_values:
            self.assertEqual(_assert_track_width_min({**width_t, "min_mm": bad}, track_ctx)["status"], "INCONCLUSIVE")
            self.assertEqual(_assert_net_track_length_max({**length_t, "max_mm": bad}, track_ctx)["status"],
                             "INCONCLUSIVE")
        self.assertEqual(_assert_track_width_min({**width_t, "min_mm": 0.3}, track_ctx)["status"], "FAIL")
        self.assertEqual(_assert_net_track_length_max({**length_t, "max_mm": 1.0}, track_ctx)["status"], "FAIL")
        # 运行时几何自身含 NaN 也不能因比较恒假而伪 PASS。
        bad_tracks = copy.deepcopy(tracks)
        bad_tracks[0]["width_mm"] = float("nan")
        self.assertEqual(_assert_track_width_min(width_t, _runtime_ctx(tracks=bad_tracks))["status"], "INCONCLUSIVE")
        bad_tracks = copy.deepcopy(tracks)
        bad_tracks[0]["end_x_mm"] = float("inf")
        self.assertEqual(_assert_net_track_length_max(length_t, _runtime_ctx(tracks=bad_tracks))["status"],
                         "INCONCLUSIVE")

        # 非几何但同样参与判定的 rel_tol / via 上限在运行时二次校验。
        val_t = {"id": "T", "assert": "component_value_equals", "target": {"designator": "R1"},
                 "expected_value": "10k", "rel_tol": float("nan")}
        self.assertEqual(_assert_component_value_equals(val_t, {})["status"], "INCONCLUSIVE")
        proc_t = {"id": "T", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"},
                  "rel_tol": float("inf")}
        self.assertEqual(_assert_procurement_spec_matches_design(proc_t, {})["status"], "INCONCLUSIVE")
        via_ctx = _runtime_ctx(tracks=[{"type": "VIA"}, {"type": "VIA"}])
        via = _assert_via_count_change({"id": "T", "assert": "via_count_change"}, via_ctx)
        self.assertEqual((via["status"], via["reason"]), ("INCONCLUSIVE", "invalid_max_increase"))

    def test_strict_json_loader_rejects_bare_nonfinite_constants_cleanly(self):
        for token in ("NaN", "Infinity", "-Infinity"):
            text = '{"schema_version":"1.0","tests":[{"id":"T","assert":"position_unchanged",' \
                   '"target":{"designator":"R1"},"tolerance_mm":%s}]}' % token
            with self.subTest(token=token):
                with self.assertRaises(ValueError) as cm:
                    loads_spec_json(text)
                self.assertIn("非有限", str(cm.exception))
                self.assertNotIn("Traceback", str(cm.exception))
                with tempfile.TemporaryDirectory() as td:
                    p = Path(td) / "bad.json"
                    p.write_text(text, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_spec_file(p)
        with self.assertRaises(ValueError) as cm:
            loads_spec_json("{broken")
        self.assertIn("合法 JSON", str(cm.exception))
        self.assertEqual(loads_spec_json('{"a": 1, "b": [2]}'), {"a": 1, "b": [2]})


def _all_valid_specs():
    return [
        {"id": "A01", "assert": "component_exists", "target": {"designator": "R1", "board": "PCB1"}},
        {"id": "A02", "assert": "component_count", "target": {"prefix": "R", "board": "PCB1"}, "min": 1, "max": 5},
        {"id": "A03", "assert": "component_value_equals", "target": {"designator": "R1"},
         "expected_value": "10k", "scope": "both", "context_category": "resistance", "rel_tol": 0.01},
        {"id": "A04", "assert": "sch_pcb_value_consistent", "target": {"designator": "R1", "board": "PCB1"}},
        {"id": "A05", "assert": "procurement_identity_consistent", "target": {"designator": "R1"}},
        {"id": "A06", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"},
         "material_snapshot": "snapshot.json", "expected_snapshot_sha256": "a" * 64, "rel_tol": 0.01},
        {"id": "A07", "assert": "pin_net_consistency", "target": {"designator": "R1", "board": "PCB1"}},
        {"id": "A08", "assert": "component_unchanged", "target": {"designator": "R1"},
         "fields": ["value", "supplier_part", "footprint"]},
        {"id": "A09", "assert": "footprint_unchanged", "target": {"designator": "R1"}},
        {"id": "A10", "assert": "position_unchanged", "target": {"designator": "J1"},
         "tolerance_mm": 0.05, "check_angle": True, "angle_tolerance_deg": 0.1, "check_layer": True},
        {"id": "A11", "assert": "board_outline_unchanged", "target": {"board": "PCB1"}, "tolerance_mm": 0.01},
        {"id": "A12", "assert": "preserve_pad_net", "target": {"designator": "U1", "pad": "4", "board": "PCB1"},
         "expected_net": "SDA"},
        {"id": "A13", "assert": "no_unexpected_deletions", "scope": "all", "identity_mode": "semantic",
         "allow_deletions": [{"designator": "R9"}, {"object_id": "obj-1"}]},
        {"id": "A14", "assert": "no_new_findings", "severity": ["warning"], "rule_ids": ["W001"]},
        {"id": "A15", "assert": "pad_distance_max", "from": {"designator": "U1", "pad": "1", "board": "PCB1"},
         "to": {"designator": "C5", "pad": "2"}, "max_mm": 3.0},
        {"id": "A16", "assert": "track_width_min", "net": "VCC", "min_mm": 0.2},
        {"id": "A17", "assert": "via_count_change", "max_increase": 0},
        {"id": "A18", "assert": "net_track_length_max", "net": "VCC", "max_mm": 10.0},
    ]


class StrictAssertionSchemaTest(unittest.TestCase):
    def test_all_18_normal_assertions_validate_and_string_filters_mean_single_value(self):
        tests = _all_valid_specs()
        self.assertEqual(len(tests), 18)
        ok, errors = validate_spec(_spec(tests))
        self.assertTrue(ok, errors)
        # target.net 旧合法写法；字符串过滤条件归一为单元素集合语义。
        alt = [
            {"id": "N1", "assert": "track_width_min", "target": {"net": "VCC"}, "min_mm": 0.2},
            {"id": "N2", "assert": "net_track_length_max", "target": {"net": "VCC"}, "max_mm": 10.0},
            {"id": "N3", "assert": "no_new_findings", "severity": "warning", "rule_ids": "W001"},
            {"id": "N4", "assert": "component_count", "count": 0},
        ]
        ok, errors = validate_spec(_spec(alt))
        self.assertTrue(ok, errors)

    def test_unknown_field_rejected_for_every_assertion(self):
        for base in _all_valid_specs():
            with self.subTest(assertion=base["assert"]):
                ok, errors = validate_spec(_spec([{**base, "typo_unknown": 1}]))
                self.assertFalse(ok)
                self.assertTrue(any("未知字段" in e and "typo_unknown" in e for e in errors), errors)
        base = _all_valid_specs()[0]
        for extra in (
            {"target": {"designator": "R1", "typo": "x"}},
            {"name": 123},
        ):
            self.assertFalse(validate_spec(_spec([{**base, **extra}]))[0], extra)
        self.assertFalse(validate_spec({**_spec([base]), "typo_top": 1})[0])
        self.assertFalse(validate_spec({**_spec([base]), "strict": "yes"})[0])

    def test_required_fields_types_enums_mutual_exclusion_and_bounds(self):
        self.assertFalse(validate_spec(_spec([{"id": "T", "assert": "via_count_change"}]))[0])
        for bad in (True, False, -1, 1.5, "2", None, float("nan"), float("inf")):
            self.assertFalse(validate_spec(_spec([{"id": "T", "assert": "via_count_change", "max_increase": bad}]))[0],
                             repr(bad))
        # count 与 min/max 互斥；min>max 拒绝；count 必须是真整数。
        for test in (
            {"id": "T", "assert": "component_count", "count": 1, "min": 0},
            {"id": "T", "assert": "component_count", "min": 3, "max": 2},
            {"id": "T", "assert": "component_count", "count": True},
            {"id": "T", "assert": "component_count", "count": -1},
            {"id": "T", "assert": "component_count", "count": 1.0},
            {"id": "T", "assert": "component_count", "max": "2"},
            {"id": "T", "assert": "component_count"},
        ):
            with self.subTest(test=test):
                self.assertFalse(validate_spec(_spec([test]))[0])
        value_base = {"id": "T", "assert": "component_value_equals", "target": {"designator": "R1"},
                      "expected_value": "10k"}
        for bad_scope in ("", "component", "both,pcb", None, ["pcb"]):
            self.assertFalse(validate_spec(_spec([{**value_base, "scope": bad_scope}]))[0], repr(bad_scope))
        for key, bad in (("expected_value", None), ("expected_value", ""), ("expected_value", True),
                         ("expected_value", []), ("field", 3), ("context_category", "power"),
                         ("rel_tol", -0.1), ("rel_tol", 1.1), ("rel_tol", True)):
            self.assertFalse(validate_spec(_spec([{**value_base, key: bad}]))[0], (key, bad))
        self.assertTrue(validate_spec(_spec([{**value_base, "expected_value": 4700, "rel_tol": 0.0}]))[0])
        unchanged = {"id": "T", "assert": "component_unchanged", "target": {"designator": "R1"}}
        for bad_fields in ("value", [], ["value", "value"], ["vaule"], ["value", 1], None):
            self.assertFalse(validate_spec(_spec([{**unchanged, "fields": bad_fields}]))[0], repr(bad_fields))
        deletion = {"id": "T", "assert": "no_unexpected_deletions"}
        for key, bad in (("scope", "component"), ("scope", ""), ("identity_mode", "fuzzy"),
                         ("allow_deletions", "R1"), ("allow_deletions", [{}]),
                         ("allow_deletions", [{"designator": "R1", "why": "x"}]),
                         ("allow_deletions", [{"designator": ""}])):
            self.assertFalse(validate_spec(_spec([{**deletion, key: bad}]))[0], (key, bad))
        nn = {"id": "T", "assert": "no_new_findings"}
        for key, bad in (("severity", []), ("severity", ["fatal"]), ("severity", "fatal"), ("severity", 1),
                         ("severity", ""), ("severity", True), ("rule_ids", []), ("rule_ids", [""]),
                         ("rule_ids", 123), ("rule_ids", True), ("rule_ids", " W001 ")):
            self.assertFalse(validate_spec(_spec([{**nn, key: bad}]))[0], (key, bad))
        pos = {"id": "T", "assert": "position_unchanged", "target": {"designator": "J1"}}
        for key, bad in (("tolerance_mm", True), ("tolerance_mm", -0.1), ("angle_tolerance_deg", -1),
                         ("check_angle", 1), ("check_angle", "true"), ("check_layer", 0)):
            self.assertFalse(validate_spec(_spec([{**pos, key: bad}]))[0], (key, bad))
        pad = {"id": "T", "assert": "pad_distance_max", "from": {"designator": "U1", "pad": "1"},
               "to": {"designator": "C5", "pad": "2"}, "max_mm": 3.0}
        for key, bad in (("max_mm", -1), ("max_mm", True), ("max_mm", "3"), ("from", {"designator": "U1"}),
                         ("to", {"designator": "C5", "pad": True}), ("from", {"designator": "U1", "pad": "1", "oops": 1})):
            self.assertFalse(validate_spec(_spec([{**pad, key: bad}]))[0], (key, bad))
        for assertion, bound in (("track_width_min", "min_mm"), ("net_track_length_max", "max_mm")):
            base = {"id": "T", "assert": assertion, bound: 1.0}
            for test in ({**base}, {**base, "net": "VCC", "target": {"net": "VCC"}},
                         {**base, "net": 3}, {**base, "net": "VCC", bound: -1},
                         {**base, "net": "VCC", "target": {"net": "VCC", "extra": 1}},
                         {**base, "net": "VCC", bound: True}):
                self.assertFalse(validate_spec(_spec([test]))[0], test)
            self.assertTrue(validate_spec(_spec([{**base, "net": "VCC"}]))[0])
        proc = {"id": "T", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"}}
        for key, bad in (("material_snapshot", 3), ("material_snapshot", ""),
                         ("expected_snapshot_sha256", "xyz"), ("rel_tol", -0.1), ("rel_tol", 1.5)):
            self.assertFalse(validate_spec(_spec([{**proc, key: bad}]))[0], (key, bad))
        base = _all_valid_specs()[0]
        self.assertFalse(validate_spec({**_spec([base]), "baseline": {"file": "b.json", "sha256": "a" * 64, "oops": 1}})[0])
        self.assertFalse(validate_spec(_spec([{**base, "target": {"designator": "R1", "extra": "x"}}]))[0])


class StrictSkipAggregationTest(unittest.TestCase):
    def setUp(self):
        self.ir = parse_eprj3_project(GOOD).to_dict()

    def test_skip_schema_requires_bool_and_nonempty_reason(self):
        base = {"id": "T", "assert": "component_exists", "target": {"designator": "R1"}}
        for bad in (1, 0, "true", None, []):
            self.assertFalse(validate_spec(_spec([{**base, "skip": bad}]))[0], repr(bad))
        for bad_reason in (None, "", "   ", 3, True):
            self.assertFalse(validate_spec(_spec([{**base, "skip": True, "skip_reason": bad_reason}]))[0],
                             repr(bad_reason))
        self.assertFalse(validate_spec(_spec([{**base, "skip": True}]))[0])
        self.assertTrue(validate_spec(_spec([{**base, "skip": True, "skip_reason": "可选测试"}]))[0])
        self.assertTrue(validate_spec(_spec([{**base, "skip": False}]))[0])
        self.assertTrue(validate_spec(_spec([{**base, "skip": False, "skip_reason": "保留说明"}]))[0])
        self.assertFalse(validate_spec(_spec([{**base, "skip": False, "skip_reason": ""}]))[0])

    def test_all_skip_and_all_inconclusive_strict_matrix(self):
        skip_test = {"id": "T", "assert": "component_exists", "target": {"designator": "R1"},
                     "skip": True, "skip_reason": "可选测试"}
        for strict, expected_exit in ((False, 3), (True, 1)):
            with self.subTest(kind="skip", strict=strict):
                r = run_design_tests(_spec([skip_test], strict=strict), self.ir)
                self.assertEqual((r["overall_status"], r["exit_code"]), ("INCONCLUSIVE", expected_exit))
                self.assertEqual(r["counts"]["skip"], 1)
                self.assertEqual(r["results"][0]["status"], "SKIP")
        inconclusive_test = {"id": "T", "assert": "position_unchanged", "target": {"designator": "R1"}}
        for strict, expected_exit in ((False, 3), (True, 1)):
            with self.subTest(kind="inconclusive", strict=strict):
                r = run_design_tests(_spec([inconclusive_test], strict=strict), self.ir)
                self.assertEqual((r["overall_status"], r["exit_code"]), ("INCONCLUSIVE", expected_exit))
        # FAIL 仍高于 SKIP/INCONCLUSIVE，且 strict=false 下 FAIL 恒为 1。
        mixed = [skip_test, {"id": "F", "assert": "component_exists", "target": {"designator": "NOPE"}}]
        for strict in (False, True):
            r = run_design_tests(_spec(mixed, strict=strict), self.ir)
            self.assertEqual((r["overall_status"], r["exit_code"]), ("FAIL", 1))


def _material_ir(*, value="4.7kΩ", manufacturer="0603WAF4701T5E", supplier="C23162"):
    def comp(cid):
        return {"id": cid, "kind": "device", "designator": "R1", "board_uuid": "b1",
                "device_uuid": "d1", "value": value, "supplier_part": supplier,
                "manufacturer_part": manufacturer, "attrs": {}, "embedded_attrs": {},
                "footprint_uuid": "fp1", "footprint_title": "R0603", "pcb": "PCB1"}
    return {
        "schematics": {"components": [comp("s1")], "pages": []},
        "pcb": {"components": [comp("p1")], "pads": [],
                "documents": [{"uuid": "doc1", "title": "PCB1", "board_uuid": "b1"}]},
        "devices": {"d1": {"attributes": {}}}, "nets": [],
    }


class MaterialSharedEvaluationIntegrationTest(unittest.TestCase):
    def _write_snapshot(self, directory, part):
        obj = build_snapshot({"C23162": part}, [{"url": "https://example.invalid", "queried_at": "2026-12-17"}])
        path = Path(directory) / "snap.json"
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        return path

    def _run(self, path, ir, **extra):
        test = {"id": "SP", "assert": "procurement_spec_matches_design",
                "target": {"designator": "R1"}, "material_snapshot": str(path), **extra}
        return run_design_tests(_spec([test]), ir)

    def test_trusted_mpn_missing_null_blank_end_to_end_inconclusive(self):
        with tempfile.TemporaryDirectory() as td:
            cases = [
                {"category": "resistor", "value": "4.7kΩ"},
                {"category": "resistor", "value": "4.7kΩ", "manufacturer_part": None},
                {"category": "resistor", "value": "4.7kΩ", "manufacturer_part": "   "},
            ]
            for part in cases:
                with self.subTest(part=part):
                    path = self._write_snapshot(td, part)
                    r = self._run(path, _material_ir())
                    res = r["results"][0]
                    self.assertEqual(res["status"], "INCONCLUSIVE")
                    self.assertEqual(res["reason"], "trusted_manufacturer_part_missing")
                    self.assertNotEqual(r["exit_code"], 0)
                    self.assertEqual(res["evidence"][0]["kind"], "material_spec")

    def test_design_calls_shared_evaluate_and_passes_evidence_verbatim(self):
        with tempfile.TemporaryDirectory() as td:
            part = {"category": "resistor", "value": "4.7kΩ", "manufacturer_part": "0603WAF4701T5E",
                    "source_url": "https://example.invalid/C23162", "queried_at": "2026-12-17"}
            path = self._write_snapshot(td, part)
            ir = _material_ir()
            captured = []
            real = evaluate_material_spec

            def spy(*args, **kwargs):
                out = real(*args, **kwargs)
                captured.append((args, kwargs, out))
                return out

            with mock.patch("eprj3_doctor.material_snapshot.evaluate_material_spec", side_effect=spy):
                r = self._run(path, ir)
            self.assertEqual(len(captured), 1)
            args, kwargs, shared = captured[0]
            res = r["results"][0]
            self.assertEqual((res["status"], res["reason"]), ("PASS", "procurement_spec_matches_design"))
            self.assertEqual(args[0], "C23162")
            self.assertEqual(args[1], "0603WAF4701T5E")
            self.assertEqual(res["evidence"], shared["evidence"])
            self.assertEqual(res["actual"]["compare_status"], shared["compare_status"])
            self.assertEqual(res["actual"]["trusted_value"], shared["trusted_value"])
            self.assertEqual(res["actual"]["trusted_part"], part)
            self.assertEqual(args[3], part)
            self.assertIn("rel_tol", kwargs)
            # 显式 rel_tol 透传到共享实现并可改变数值容差判定。
            approx_part = {**part, "value": "4.75kΩ"}
            path2 = self._write_snapshot(td, approx_part)
            no_tol = self._run(path2, ir)["results"][0]
            with_tol = self._run(path2, ir, rel_tol=0.02)["results"][0]
            self.assertEqual((no_tol["status"], no_tol["reason"]), ("FAIL", "material_value_mismatch"))
            self.assertEqual(with_tol["status"], "PASS")
            # 设计/可信 MPN 真矛盾仍 FAIL。
            wrong = self._run(path, _material_ir(manufacturer="WRONG-MPN"))["results"][0]
            self.assertEqual((wrong["status"], wrong["reason"]), ("FAIL", "supplier_manufacturer_mismatch"))


if __name__ == "__main__":
    unittest.main()
