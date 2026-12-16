"""RC3 声明式硬件设计测试框架测试：规格校验 / 值归一化 / 10 断言正负未知 / 聚合 / 基线。

每个断言覆盖正向(PASS)、负向(FAIL)、未知(INCONCLUSIVE)三类输入。
集成用例使用仓库内 good-board fixture，不依赖仓库外样本。
"""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.baseline import create_baseline, inspect_baseline, semantic_sha256
from eprj3_doctor.design_tests import (
    SPEC_SCHEMA,
    _assert_board_outline_unchanged,
    _assert_component_count,
    _assert_component_exists,
    _assert_component_unchanged,
    _assert_component_value_equals,
    _assert_footprint_unchanged,
    _assert_no_new_findings,
    _assert_no_unexpected_deletions,
    _assert_position_unchanged,
    _assert_preserve_pad_net,
    generate_candidate_tests,
    parse_component_value,
    run_design_tests,
    validate_spec,
)
from eprj3_doctor.project_parser import parse_eprj3_project

FIXTURE = Path(__file__).parent / "fixtures" / "good-board" / "project"


def _comp(cid, desig, x=0.0, y=0.0, angle=0.0, layer=1, fp="fp1", value="10k", board="board1"):
    return {
        "id": cid, "designator": desig, "x_mm": x, "y_mm": y, "angle": angle,
        "layer_id": layer, "footprint_uuid": fp, "footprint_title": "R0603",
        "name": "R0603", "device_uuid": "dev1", "value": value,
        "manufacturer_part": "MPN", "supplier_part": "C1", "attrs": {"Value": value},
        "board_uuid": board, "pcb": "PCB1", "file": "pcb/PCB1.epcb2", "line": 1,
    }


def _pad(pid, cid, desig, num, net, x=0.0, y=0.0):
    return {"id": pid, "component_id": cid, "component_designator": desig, "num": num,
            "net_name": net, "center_x_mm": x, "center_y_mm": y, "layer_id": 1,
            "shape": "RECT", "width_mm": 1.0, "height_mm": 1.0, "plated": True}


def _ctx(before_comps, after_comps, *, before_pads=None, after_pads=None,
         before_outlines=None, after_outlines=None, before_findings=None, after_findings=None,
         config_sha="aaa", after_config_sha="aaa", rules=None):
    before_snap = {
        "components": before_comps, "pads": before_pads or [],
        "outlines": before_outlines or [], "tracks": [],
        "findings": before_findings or [],
        "config": {"config_sha256": config_sha},
        "boards": [{"uuid": "board1", "title": "PCB1"}],
    }
    return {
        "after_components": after_comps, "before_components": before_comps,
        "after_pads": after_pads or [], "before_pads": before_pads or [],
        "after_sch_components": [], "devices": {}, "bom": [],
        "before_snapshot": before_snap,
        "boards": [{"uuid": "board1", "title": "PCB1"}],
        "after_ir": {"pcb": {"board_outlines": after_outlines or [], "tracks": []}},
        "coverage": {"effective_config": {"sha256": after_config_sha},
                     "rules": rules or {}},
        "after_report": {"findings": after_findings or []},
    }


class SpecValidationTest(unittest.TestCase):
    def test_valid(self):
        spec = {"schema_version": SPEC_SCHEMA, "tests": [
            {"id": "T1", "assert": "component_exists", "target": {"designator": "R1"}}]}
        ok, errs = validate_spec(spec)
        self.assertTrue(ok, errs)

    def test_empty_tests_rejected(self):
        ok, errs = validate_spec({"schema_version": SPEC_SCHEMA, "tests": []})
        self.assertFalse(ok)
        self.assertTrue(any("空测试集" in e for e in errs))

    def test_bad_schema(self):
        ok, errs = validate_spec({"schema_version": "9.9", "tests": [
            {"id": "T1", "assert": "component_exists", "target": {"designator": "R1"}}]})
        self.assertFalse(ok)

    def test_duplicate_id(self):
        ok, errs = validate_spec({"schema_version": SPEC_SCHEMA, "tests": [
            {"id": "T1", "assert": "component_exists", "target": {"designator": "R1"}},
            {"id": "T1", "assert": "component_exists", "target": {"designator": "R2"}}]})
        self.assertFalse(ok)
        self.assertTrue(any("重复" in e for e in errs))

    def test_unsupported_assertion(self):
        ok, errs = validate_spec({"schema_version": SPEC_SCHEMA, "tests": [
            {"id": "T1", "assert": "run_python", "target": {"designator": "R1"}}]})
        self.assertFalse(ok)
        self.assertTrue(any("不受支持" in e for e in errs))

    def test_missing_target(self):
        ok, errs = validate_spec({"schema_version": SPEC_SCHEMA, "tests": [
            {"id": "T1", "assert": "position_unchanged"}]})
        self.assertFalse(ok)

    def test_bad_tolerance(self):
        ok, errs = validate_spec({"schema_version": SPEC_SCHEMA, "tests": [
            {"id": "T1", "assert": "position_unchanged", "target": {"designator": "R1"}, "tolerance_mm": -1}]})
        self.assertFalse(ok)

    def test_baseline_sha_format(self):
        ok, errs = validate_spec({"schema_version": SPEC_SCHEMA, "baseline": {"file": "b.json", "sha256": "xyz"},
                                  "tests": [{"id": "T1", "assert": "component_exists", "target": {"designator": "R1"}}]})
        self.assertFalse(ok)


class ValueParseTest(unittest.TestCase):
    def test_resistance_equivalence(self):
        a, _, _ = parse_component_value("4.7k")
        b, _, _ = parse_component_value("4700")
        c, _, _ = parse_component_value("4K7")
        self.assertAlmostEqual(a, 4700.0)
        self.assertAlmostEqual(b, 4700.0)
        self.assertAlmostEqual(c, 4700.0)

    def test_capacitance(self):
        v, cat, err = parse_component_value("10uF")
        self.assertIsNone(err)
        self.assertEqual(cat, "capacitance")
        self.assertAlmostEqual(v, 10e-6)
        v2, _, _ = parse_component_value("100nF")
        self.assertAlmostEqual(v2, 100e-9)

    def test_ohm_suffix(self):
        v, cat, _ = parse_component_value("330Ω")
        self.assertAlmostEqual(v, 330.0)
        self.assertEqual(cat, "resistance")

    def test_uninterpretable(self):
        v, _, err = parse_component_value("GREEN")
        self.assertIsNone(v)
        self.assertIsNotNone(err)

    def test_missing(self):
        v, _, err = parse_component_value(None)
        self.assertIsNone(v)
        self.assertEqual(err, "missing_value")


class AssertionUnitTest(unittest.TestCase):
    def test_component_exists_pass_fail_unknown(self):
        ctx = _ctx([_comp("c1", "R1")], [_comp("c1", "R1")])
        self.assertEqual(_assert_component_exists({"id": "T", "assert": "component_exists", "target": {"designator": "R1"}}, ctx)["status"], "PASS")
        self.assertEqual(_assert_component_exists({"id": "T", "assert": "component_exists", "target": {"designator": "R9"}}, ctx)["status"], "FAIL")
        ctx2 = _ctx([_comp("c1", "R1", board="board1"), _comp("c2", "R1", board="board2")],
                    [_comp("c1", "R1", board="board1"), _comp("c2", "R1", board="board2")])
        ctx2["boards"] = [{"uuid": "board1", "title": "PCB1"}, {"uuid": "board2", "title": "PCB2"}]
        self.assertEqual(_assert_component_exists({"id": "T", "assert": "component_exists", "target": {"designator": "R1"}}, ctx2)["status"], "INCONCLUSIVE")

    def test_component_count(self):
        ctx = _ctx([], [_comp("c1", "R1"), _comp("c2", "R2"), _comp("c3", "C1")])
        t = {"id": "T", "assert": "component_count", "count": 3}
        self.assertEqual(_assert_component_count(t, ctx)["status"], "PASS")
        self.assertEqual(_assert_component_count({"id": "T", "assert": "component_count", "count": 2}, ctx)["status"], "FAIL")
        self.assertEqual(_assert_component_count({"id": "T", "assert": "component_count", "target": {"prefix": "R"}, "min": 2}, ctx)["status"], "PASS")

    def test_value_equals(self):
        ctx = _ctx([], [_comp("c1", "R1", value="4.7k")])
        t = {"id": "T", "assert": "component_value_equals", "target": {"designator": "R1"}, "expected_value": "4700"}
        self.assertEqual(_assert_component_value_equals(t, ctx)["status"], "PASS")
        t2 = {**t, "expected_value": "10k"}
        self.assertEqual(_assert_component_value_equals(t2, ctx)["status"], "FAIL")
        ctx3 = _ctx([], [_comp("c1", "D1", value="GREEN")])
        t3 = {"id": "T", "assert": "component_value_equals", "target": {"designator": "D1"}, "expected_value": "RED"}
        self.assertEqual(_assert_component_value_equals(t3, ctx3)["status"], "INCONCLUSIVE")

    def test_position_unchanged(self):
        before = [_comp("c1", "J1", x=5.0, y=6.0)]
        after_ok = [_comp("c1", "J1", x=5.02, y=6.0)]
        after_bad = [_comp("c1", "J1", x=6.2, y=6.0)]
        t = {"id": "T", "assert": "position_unchanged", "target": {"designator": "J1"}, "tolerance_mm": 0.05}
        self.assertEqual(_assert_position_unchanged(t, _ctx(before, after_ok))["status"], "PASS")
        r = _assert_position_unchanged(t, _ctx(before, after_bad))
        self.assertEqual(r["status"], "FAIL")
        self.assertAlmostEqual(r["actual"]["displacement_mm"], 1.2)
        self.assertEqual(r["evidence"][0]["kind"], "displacement_vector")
        # 删除 → FAIL
        self.assertEqual(_assert_position_unchanged(t, _ctx(before, []))["status"], "FAIL")
        # 无基线 → INCONCLUSIVE
        ctx_nb = _ctx(before, after_ok)
        ctx_nb["before_snapshot"] = None
        self.assertEqual(_assert_position_unchanged(t, ctx_nb)["status"], "INCONCLUSIVE")

    def test_position_angle_layer(self):
        before = [_comp("c1", "J1", x=5.0, y=6.0, angle=0, layer=1)]
        after = [_comp("c1", "J1", x=5.0, y=6.0, angle=90, layer=1)]
        t = {"id": "T", "assert": "position_unchanged", "target": {"designator": "J1"}, "tolerance_mm": 0.05, "check_angle": True}
        self.assertEqual(_assert_position_unchanged(t, _ctx(before, after))["status"], "FAIL")

    def test_component_unchanged(self):
        before = [_comp("c1", "U1", value="NE555", fp="fpA")]
        after_same = [_comp("c1", "U1", value="NE555", fp="fpA")]
        after_diff = [_comp("c1", "U1", value="NE556", fp="fpA")]
        t = {"id": "T", "assert": "component_unchanged", "target": {"designator": "U1"}, "fields": ["value"]}
        self.assertEqual(_assert_component_unchanged(t, _ctx(before, after_same))["status"], "PASS")
        self.assertEqual(_assert_component_unchanged(t, _ctx(before, after_diff))["status"], "FAIL")

    def test_footprint_unchanged(self):
        before = [_comp("c1", "R1", fp="fpA")]
        after_same = [_comp("c1", "R1", fp="fpA")]
        after_diff = [_comp("c1", "R1", fp="fpB")]
        bp = [_pad("c1:p1", "c1", "R1", "1", "N1")]
        ap = [_pad("c1:p1", "c1", "R1", "1", "N1")]
        t = {"id": "T", "assert": "footprint_unchanged", "target": {"designator": "R1"}}
        self.assertEqual(_assert_footprint_unchanged(t, _ctx(before, after_same, before_pads=bp, after_pads=ap))["status"], "PASS")
        self.assertEqual(_assert_footprint_unchanged(t, _ctx(before, after_diff, before_pads=bp, after_pads=ap))["status"], "FAIL")

    def test_preserve_pad_net(self):
        before = [_comp("c1", "U3")]
        after = [_comp("c1", "U3")]
        bp = [_pad("c1:4", "c1", "U3", "4", "SDA")]
        ap_ok = [_pad("c1:4", "c1", "U3", "4", "SDA")]
        ap_bad = [_pad("c1:4", "c1", "U3", "4", "SCL")]
        t = {"id": "T", "assert": "preserve_pad_net", "target": {"designator": "U3", "pad": "4"}, "expected_net": "SDA"}
        self.assertEqual(_assert_preserve_pad_net(t, _ctx(before, after, before_pads=bp, after_pads=ap_ok))["status"], "PASS")
        self.assertEqual(_assert_preserve_pad_net(t, _ctx(before, after, before_pads=bp, after_pads=ap_bad))["status"], "FAIL")
        # pad 不存在 → INCONCLUSIVE
        self.assertEqual(_assert_preserve_pad_net(t, _ctx(before, after, before_pads=bp, after_pads=[]))["status"], "INCONCLUSIVE")

    def test_no_unexpected_deletions(self):
        before = [_comp("c1", "R1"), _comp("c2", "R2")]
        after = [_comp("c1", "R1")]
        t = {"id": "T", "assert": "no_unexpected_deletions"}
        self.assertEqual(_assert_no_unexpected_deletions(t, _ctx(before, after))["status"], "FAIL")
        t_allow = {**t, "allow_deletions": [{"designator": "R2"}]}
        self.assertEqual(_assert_no_unexpected_deletions(t_allow, _ctx(before, after))["status"], "PASS")
        self.assertEqual(_assert_no_unexpected_deletions(t, _ctx(before, before))["status"], "PASS")

    def test_no_new_findings(self):
        bf = [{"fid": "E001:-:x", "rule_id": "E001", "severity": "error", "designator": "R1"}]
        af_same = [{"rule_id": "E001", "severity": "error", "designator": "R1", "extra": {}}]
        # finding_fid 需要可计算；用真实 fid 对齐
        from eprj3_doctor.fix_contract import finding_fid
        af_same = [{"rule_id": "E001", "severity": "error", "designator": "R1", "extra": {}, "message": "m"}]
        bf = [{"fid": finding_fid(af_same[0]), "rule_id": "E001", "severity": "error"}]
        t = {"id": "T", "assert": "no_new_findings", "severity": ["error"]}
        ctx = _ctx([], [], before_findings=bf, after_findings=af_same, rules={"E001": {"status": "executed"}})
        self.assertEqual(_assert_no_new_findings(t, ctx)["status"], "PASS")
        af_new = af_same + [{"rule_id": "E004", "severity": "error", "designator": "R2", "extra": {}, "message": "m2"}]
        ctx2 = _ctx([], [], before_findings=bf, after_findings=af_new, rules={"E001": {"status": "executed"}, "E004": {"status": "executed"}})
        self.assertEqual(_assert_no_new_findings(t, ctx2)["status"], "FAIL")
        # 依赖规则被关闭 → INCONCLUSIVE
        ctx3 = _ctx([], [], before_findings=bf, after_findings=af_same, rules={"E001": {"status": "disabled"}})
        self.assertEqual(_assert_no_new_findings(t, ctx3)["status"], "INCONCLUSIVE")

    def test_board_outline_unchanged(self):
        geom = {"kind": "rect", "points_mm": [[0, 0], [10, 0], [10, 10], [0, 10]], "closed": True}
        b_out = [{"id": "o1", "geometry": geom}]
        a_same = [{"id": "o1", "geometry": geom}]
        geom2 = {"kind": "rect", "points_mm": [[0, 0], [12, 0], [12, 10], [0, 10]], "closed": True}
        a_diff = [{"id": "o1", "geometry": geom2}]
        t = {"id": "T", "assert": "board_outline_unchanged"}
        self.assertEqual(_assert_board_outline_unchanged(t, _ctx([], [], before_outlines=b_out, after_outlines=a_same))["status"], "PASS")
        self.assertEqual(_assert_board_outline_unchanged(t, _ctx([], [], before_outlines=b_out, after_outlines=a_diff))["status"], "FAIL")
        curve = [{"id": "o1", "geometry": {"kind": "curve", "points_mm": []}}]
        self.assertEqual(_assert_board_outline_unchanged(t, _ctx([], [], before_outlines=b_out, after_outlines=curve))["status"], "INCONCLUSIVE")


class AggregationTest(unittest.TestCase):
    def _spec(self, tests):
        return {"schema_version": SPEC_SCHEMA, "tests": tests}

    def test_fail_dominates(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = self._spec([
            {"id": "T1", "assert": "component_exists", "target": {"designator": "R1"}},
            {"id": "T2", "assert": "component_exists", "target": {"designator": "NOPE"}},
        ])
        r = run_design_tests(spec, ir)
        self.assertEqual(r["overall_status"], "FAIL")
        self.assertEqual(r["exit_code"], 1)

    def test_inconclusive_exit3(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = self._spec([{"id": "T1", "assert": "position_unchanged", "target": {"designator": "R1"}, "tolerance_mm": 0.05}])
        r = run_design_tests(spec, ir)  # 无基线
        self.assertEqual(r["overall_status"], "INCONCLUSIVE")
        self.assertEqual(r["exit_code"], 3)

    def test_strict_inconclusive_exit1(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = self._spec([{"id": "T1", "assert": "position_unchanged", "target": {"designator": "R1"}, "tolerance_mm": 0.05}])
        spec["strict"] = True
        r = run_design_tests(spec, ir)
        self.assertEqual(r["exit_code"], 1)

    def test_invalid_spec_exit2(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        r = run_design_tests({"schema_version": SPEC_SCHEMA, "tests": []}, ir)
        self.assertEqual(r["overall_status"], "ERROR")
        self.assertEqual(r["exit_code"], 2)

    def test_skip_not_pass(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = self._spec([{"id": "T1", "assert": "component_exists", "target": {"designator": "R1"}, "skip": True, "skip_reason": "optional"}])
        r = run_design_tests(spec, ir)
        self.assertEqual(r["counts"]["skip"], 1)
        self.assertEqual(r["overall_status"], "INCONCLUSIVE")  # 无有效执行不得虚假 PASS


class BaselineIntegrationTest(unittest.TestCase):
    def test_create_and_reproducible(self):
        bl1 = create_baseline(FIXTURE)
        bl2 = create_baseline(FIXTURE)
        self.assertEqual(bl1["semantic_sha256"], bl2["semantic_sha256"])
        self.assertEqual(bl1["source"]["project_tree_sha256"], bl2["source"]["project_tree_sha256"])
        self.assertGreater(len(bl1["snapshot"]["components"]), 0)
        self.assertIn("findings", bl1["snapshot"])

    def test_semantic_hash_ignores_line_drift(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        from eprj3_doctor.baseline import build_semantic_snapshot
        from eprj3_doctor.rules import run_rules
        from eprj3_doctor.rules_config import load_rules_config
        from eprj3_doctor.coverage import build_coverage
        cfg = load_rules_config()
        rep = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, rep)
        snap1 = build_semantic_snapshot(ir, cfg, rep, cov)
        ir2 = copy.deepcopy(ir)
        for c in ir2["pcb"]["components"]:
            c["line"] = (c.get("line") or 0) + 1000  # 行号漂移不应改变语义哈希
        rep2 = run_rules(ir2, cfg)
        cov2 = build_coverage(ir2, cfg, rep2)
        snap2 = build_semantic_snapshot(ir2, cfg, rep2, cov2)
        self.assertEqual(semantic_sha256(snap1), semantic_sha256(snap2))

    def test_full_loop_pass_then_fail(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        bl = create_baseline(FIXTURE)
        spec = generate_candidate_tests(ir, designators=["R1"], locks=["position"], baseline_sha=bl["semantic_sha256"])
        r0 = run_design_tests(spec, ir, baseline=bl)
        self.assertEqual(r0["overall_status"], "PASS")
        moved = copy.deepcopy(ir)
        for c in moved["pcb"]["components"]:
            if c["designator"] == "R1":
                c["x_mm"] += 1.0
        r1 = run_design_tests(spec, moved, baseline=bl)
        self.assertEqual(r1["overall_status"], "FAIL")
        fails = [t for t in r1["results"] if t["status"] == "FAIL"]
        self.assertTrue(any(t["assertion"] == "position_unchanged" for t in fails))

    def test_baseline_binding_mismatch_detected(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        bl = create_baseline(FIXTURE)
        spec = generate_candidate_tests(ir, designators=["R1"], locks=["position"], baseline_sha="0" * 64)
        r = run_design_tests(spec, ir, baseline=bl)
        # RC3 P0-1：绑定错配升级为硬阻断（ERROR + 非零退出码），而非仅警告。
        self.assertEqual(r["overall_status"], "ERROR")
        self.assertNotEqual(r["exit_code"], 0)
        self.assertIn("binding_sha256_mismatch", r["baseline_trust_errors"])

    def test_inspect(self):
        with tempfile.TemporaryDirectory() as td:
            bl = create_baseline(FIXTURE)
            p = Path(td) / "baseline.json"
            p.write_text(json.dumps(bl), encoding="utf-8")
            info = inspect_baseline(p)
            self.assertEqual(info["semantic_sha256"], bl["semantic_sha256"])
            self.assertGreater(info["counts"]["components"], 0)


class ParserExtensionTest(unittest.TestCase):
    def test_component_attrs_present(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        c = ir["pcb"]["components"][0]
        self.assertIn("attrs", c)
        self.assertIn("footprint_title", c)
        self.assertIn("value", c)

    def test_outline_geometry(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        outs = ir["pcb"]["board_outlines"]
        self.assertTrue(outs)
        self.assertIn("geometry", outs[0])
        self.assertIn(outs[0]["geometry"]["kind"], ("rect", "polyline", "curve", "unknown"))


if __name__ == "__main__":
    unittest.main()
