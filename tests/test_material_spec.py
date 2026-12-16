"""RC3 M4 可信物料快照 + procurement_spec_matches_design + 基线物料变更风险测试。"""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.material_snapshot import build_snapshot, load_snapshot, snapshot_sha256
from eprj3_doctor.component_review import review_component, attach_bom
from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO = Path(__file__).resolve().parents[1]
SNAP = REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"
# 自包含：从署名 MIT fixture 派生 A/B/C/D（不依赖 evidence 内完整工程副本）
try:
    from tests.abcd_fixture import build_variants
except ModuleNotFoundError:
    from abcd_fixture import build_variants
ABC = Path(tempfile.mkdtemp(prefix="rc3-mat-")) 
build_variants(ABC)


class SnapshotIntegrityTest(unittest.TestCase):
    def test_load_valid(self):
        s = load_snapshot(SNAP)
        self.assertEqual(s["_verified_sha256"], s["snapshot_sha256"])
        self.assertIn("C23189", s["parts"])

    def test_tamper_detected(self):
        s = json.loads(SNAP.read_text(encoding="utf-8"))
        s["parts"]["C23189"]["value"] = "10k"  # 篡改规格
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "tampered.json"
            p.write_text(json.dumps(s), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_snapshot(p)

    def test_expected_sha_anchor(self):
        s = load_snapshot(SNAP)
        with self.assertRaises(ValueError):
            load_snapshot(SNAP, expected_sha256="0" * 64)
        load_snapshot(SNAP, expected_sha256=s["snapshot_sha256"])  # 正确锚点通过

    def test_hash_deterministic(self):
        s = json.loads(SNAP.read_text(encoding="utf-8"))
        self.assertEqual(snapshot_sha256(s["parts"], s["sources"]), s["snapshot_sha256"])


@unittest.skipUnless((ABC / "A").is_dir() and SNAP.is_file(), "A/B/C/D 工程或快照不可用")
class ProcurementSpecTest(unittest.TestCase):
    def _spec(self, **extra):
        return {"schema_version": "1.0", "tests": [
            {"id": "P1", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"},
             "material_snapshot": str(SNAP), **extra}]}

    def _run(self, variant, **extra):
        ir = parse_eprj3_project(ABC / variant).to_dict()
        return run_design_tests(self._spec(**extra), ir)["results"][0]

    def test_a_original_mismatch_fail(self):
        r = self._run("A")
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["reason"], "supplier_manufacturer_mismatch")

    def test_c_wrong_identity_fail(self):
        r = self._run("C")
        self.assertEqual(r["status"], "FAIL")  # 不能仅凭两文档同 C 号合格

    def test_d_verified_pass(self):
        r = self._run("D")
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(r["reason"], "procurement_spec_matches_design")

    def test_no_snapshot_inconclusive(self):
        ir = parse_eprj3_project(ABC / "D").to_dict()
        spec = {"schema_version": "1.0", "tests": [
            {"id": "P1", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"}}]}
        self.assertEqual(run_design_tests(spec, ir)["results"][0]["status"], "INCONCLUSIVE")

    def test_unknown_supplier_inconclusive(self):
        # 构造一个快照不含的供应商号
        ir = parse_eprj3_project(ABC / "D").to_dict()
        for c in ir["pcb"]["components"]:
            if c.get("designator") == "R1":
                c["supplier_part"] = "C9999999"
        r = run_design_tests(self._spec(), ir)["results"][0]
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["reason"], "no_trusted_source_for_supplier")

    def test_tampered_snapshot_error(self):
        s = json.loads(SNAP.read_text(encoding="utf-8"))
        s["parts"]["C25804"]["value"] = "999k"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            p.write_text(json.dumps(s), encoding="utf-8")
            ir = parse_eprj3_project(ABC / "D").to_dict()
            r = run_design_tests(self._spec(material_snapshot=str(p)), ir)["results"][0]
            self.assertEqual(r["status"], "ERROR")


@unittest.skipUnless((ABC / "C").is_dir(), "A/B/C/D 工程不可用")
class BaselineChangeRiskTest(unittest.TestCase):
    def test_c_change_risk_core(self):
        a_ir = parse_eprj3_project(ABC / "A").to_dict()
        c_ir = parse_eprj3_project(ABC / "C").to_dict()
        rep = run_rules(c_ir, load_rules_config())
        rev = review_component(attach_bom(c_ir, rep["bom"]), "R1", baseline_ir=a_ir)
        self.assertTrue(rev["procurement_change_risk"])  # 值变(5.1k→10k)但采购身份未变
        self.assertTrue(rev["baseline_compare"]["value_changed"])
        self.assertTrue(rev["baseline_compare"]["identity_unchanged"])

    def test_d_no_change_risk(self):
        a_ir = parse_eprj3_project(ABC / "A").to_dict()
        d_ir = parse_eprj3_project(ABC / "D").to_dict()
        rep = run_rules(d_ir, load_rules_config())
        rev = review_component(attach_bom(d_ir, rep["bom"]), "R1", baseline_ir=a_ir)
        self.assertFalse(rev["procurement_change_risk"])  # 采购身份已同步更新


if __name__ == "__main__":
    unittest.main()
