"""RC3 M4 跨文档器件一致性测试：BOM value 修复 / sch_pcb_value_consistent / scope / 采购风险。"""
from __future__ import annotations

import unittest
import tempfile
from pathlib import Path

from eprj3_doctor.component_review import review_component, attach_bom
from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

GOOD_BOARD = Path(__file__).parent / "fixtures" / "good-board" / "project"
try:
    from tests.abcd_fixture import build_variants
except ModuleNotFoundError:
    from abcd_fixture import build_variants
ABC = Path(tempfile.mkdtemp(prefix="rc3-crossdoc-"))
build_variants(ABC)


def _ir(sch_val, pcb_val, sch_sp="C23189", pcb_sp="C23189", lib_val="999k"):
    return {
        "schematics": {"components": [
            {"id": "s1", "kind": "device", "designator": "R1", "device_uuid": "d1",
             "value": sch_val, "supplier_part": sch_sp, "manufacturer_part": "MP1", "footprint_uuid": "fp1"}]},
        "pcb": {"components": [
            {"id": "p1", "designator": "R1", "device_uuid": "d1", "board_uuid": "b1",
             "value": pcb_val, "supplier_part": pcb_sp, "manufacturer_part": "MP1", "footprint_uuid": "fp1",
             "x_mm": 0, "y_mm": 0}]},
        "devices": {"d1": {"title": "RES", "attributes": {"Value": lib_val, "Supplier Part": "C999"}}},
        "nets": [],
    }


class CrossDocUnitTest(unittest.TestCase):
    def test_inconsistent_single_side(self):
        rev = review_component(_ir("5.1k", "10k"), "R1")
        self.assertEqual(rev["consistency"]["value"]["status"], "confirmed_inconsistent")
        self.assertTrue(rev["procurement_risk"])  # 值变但采购身份未变

    def test_consistent(self):
        rev = review_component(_ir("10k", "10k"), "R1")
        self.assertEqual(rev["consistency"]["value"]["status"], "consistent")
        self.assertFalse(rev["procurement_risk"])

    def test_instance_overrides_library(self):
        rev = review_component(_ir("10k", "10k"), "R1")
        self.assertEqual(rev["schematic"]["value_source"], "instance_attr")
        self.assertEqual(rev["schematic"]["value"], "10k")  # 不用库值 999k

    def test_missing_value(self):
        rev = review_component(_ir(None, "10k", lib_val=""), "R1")
        self.assertEqual(rev["consistency"]["value"]["status"], "missing")

    def test_not_found(self):
        rev = review_component(_ir("10k", "10k"), "NOPE")
        self.assertFalse(rev["found"])

    def test_assertion_sch_pcb_consistent(self):
        spec = {"schema_version": "1.0", "tests": [{"id": "T", "assert": "sch_pcb_value_consistent", "target": {"designator": "R1"}}]}
        self.assertEqual(run_design_tests(spec, _ir("10k", "10k"))["results"][0]["status"], "PASS")
        self.assertEqual(run_design_tests(spec, _ir("5.1k", "10k"))["results"][0]["status"], "FAIL")
        self.assertEqual(run_design_tests(spec, _ir(None, "10k", lib_val=""))["results"][0]["status"], "INCONCLUSIVE")

    def test_value_scope(self):
        base = {"id": "T", "assert": "component_value_equals", "target": {"designator": "R1"}, "expected_value": "10k"}
        ir = _ir("5.1k", "10k")
        self.assertEqual(run_design_tests({"schema_version": "1.0", "tests": [{**base, "scope": "pcb"}]}, ir)["results"][0]["status"], "PASS")
        self.assertEqual(run_design_tests({"schema_version": "1.0", "tests": [{**base, "scope": "both"}]}, ir)["results"][0]["status"], "FAIL")
        self.assertEqual(run_design_tests({"schema_version": "1.0", "tests": [{**base, "scope": "schematic"}]}, ir)["results"][0]["status"], "FAIL")
        self.assertEqual(run_design_tests({"schema_version": "1.0", "tests": [{**base, "scope": "both"}]}, _ir("10k", "10k"))["results"][0]["status"], "PASS")

    def test_invalid_scope_rejected(self):
        from eprj3_doctor.design_tests import validate_spec
        ok, errs = validate_spec({"schema_version": "1.0", "tests": [
            {"id": "T", "assert": "component_value_equals", "target": {"designator": "R1"}, "expected_value": "10k", "scope": "bogus"}]})
        self.assertFalse(ok)


class BomValueFixTest(unittest.TestCase):
    def test_good_board_bom_value_populated(self):
        ir = parse_eprj3_project(GOOD_BOARD).to_dict()
        rep = run_rules(ir, load_rules_config())
        # good-board 器件库或实例应有 Value；BOM value 不全为空
        vals = [g.get("value") for g in rep["bom"]]
        self.assertTrue(any(v for v in vals), f"BOM value 全为空: {vals}")

    @unittest.skipUnless((ABC / "B").is_dir(), "A/B/C 工程不可用")
    def test_b_project_single_side_detected(self):
        # B = 仅 PCB 改 10k、原理图保留 5.1k（单侧改值）
        ir = parse_eprj3_project(ABC / "B").to_dict()
        rep = run_rules(ir, load_rules_config())
        rev = review_component(attach_bom(ir, rep["bom"]), "R1")
        self.assertEqual(rev["consistency"]["value"]["status"], "confirmed_inconsistent")
        self.assertTrue(rev["procurement_risk"])
        self.assertTrue(rev["bom"]["value"])  # BOM value 不再为空


if __name__ == "__main__":
    unittest.main()
