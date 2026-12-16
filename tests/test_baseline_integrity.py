"""RC3 基线完整性与绑定信任校验回归（评审 P0-1 两个真实反例 + 扩展负向）。

反例 A：spec.baseline.sha256 改为 64 个零（strict=true）→ 不得 PASS。
反例 B：篡改 baseline.snapshot（J1/R1 x_mm）但保留旧 semantic_sha256 → 不得 PASS。
修复前这些用例返回 PASS（假修复），修复后必须 ERROR/INCONCLUSIVE + 非零退出码。
"""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

from eprj3_doctor.baseline import create_baseline, semantic_sha256, verify_baseline_integrity
from eprj3_doctor.design_tests import generate_candidate_tests, run_design_tests
from eprj3_doctor.project_parser import parse_eprj3_project

FIXTURE = Path(__file__).parent / "fixtures" / "good-board" / "project"


def _moved_ir(ir, desig="R1", dx=1.0):
    out = copy.deepcopy(ir)
    for c in out["pcb"]["components"]:
        if c["designator"] == desig:
            c["x_mm"] += dx
    return out


class BaselineIntegrityReproTest(unittest.TestCase):
    def setUp(self):
        self.ir = parse_eprj3_project(FIXTURE).to_dict()
        self.bl = create_baseline(FIXTURE)
        self.spec = generate_candidate_tests(self.ir, designators=["R1"], locks=["position"],
                                             baseline_sha=self.bl["semantic_sha256"])
        self.moved = _moved_ir(self.ir)

    def test_sanity_moved_fails_with_valid_baseline(self):
        r = run_design_tests(self.spec, self.moved, baseline=self.bl)
        self.assertEqual(r["overall_status"], "FAIL")

    def test_repro_a_wrong_binding_sha_must_not_pass(self):
        spec = copy.deepcopy(self.spec)
        spec["baseline"]["sha256"] = "0" * 64
        spec["strict"] = True
        r = run_design_tests(spec, self.moved, baseline=self.bl)
        self.assertNotEqual(r["overall_status"], "PASS")
        self.assertNotEqual(r["exit_code"], 0)
        self.assertIn(r["overall_status"], ("ERROR", "INCONCLUSIVE"))

    def test_repro_a_wrong_binding_even_not_strict(self):
        spec = copy.deepcopy(self.spec)
        spec["baseline"]["sha256"] = "0" * 64
        r = run_design_tests(spec, self.ir, baseline=self.bl)  # 即便工程本身合格
        self.assertNotEqual(r["overall_status"], "PASS")
        self.assertNotEqual(r["exit_code"], 0)

    def test_repro_b_tampered_snapshot_must_not_pass(self):
        bl = copy.deepcopy(self.bl)
        for c in bl["snapshot"]["components"]:
            if c["designator"] == "R1":
                c["x_mm"] += 1.0  # 篡改基线内容，保留旧 semantic_sha256
        # 确认篡改后内容哈希与登记值不一致
        self.assertNotEqual(semantic_sha256(bl["snapshot"]), bl["semantic_sha256"])
        r = run_design_tests(self.spec, self.moved, baseline=bl)
        self.assertNotEqual(r["overall_status"], "PASS")
        self.assertNotEqual(r["exit_code"], 0)
        self.assertIn(r["overall_status"], ("ERROR", "INCONCLUSIVE"))

    def test_integrity_function_detects_tamper(self):
        bl = copy.deepcopy(self.bl)
        for c in bl["snapshot"]["components"]:
            if c["designator"] == "R1":
                c["x_mm"] += 1.0
        info = verify_baseline_integrity(bl)
        self.assertFalse(info["ok"])
        self.assertIn("baseline_content_hash_mismatch", info["errors"])

    def test_integrity_function_valid(self):
        info = verify_baseline_integrity(self.bl, expected_sha256=self.bl["semantic_sha256"])
        self.assertTrue(info["ok"], info["errors"])

    def test_integrity_bad_version(self):
        bl = copy.deepcopy(self.bl)
        bl["schema_version"] = "eprj3-doctor.baseline/v999"
        info = verify_baseline_integrity(bl)
        self.assertFalse(info["ok"])

    def test_integrity_missing_snapshot(self):
        bl = copy.deepcopy(self.bl)
        del bl["snapshot"]
        info = verify_baseline_integrity(bl)
        self.assertFalse(info["ok"])

    def test_integrity_corrupt_registered_hash(self):
        bl = copy.deepcopy(self.bl)
        bl["semantic_sha256"] = "not-a-hash"
        info = verify_baseline_integrity(bl)
        self.assertFalse(info["ok"])

    def test_regression_binding_checked_with_before_ir(self):
        # regression 直接传 before_ir，但规格有明确绑定 → 仍须校验
        spec = copy.deepcopy(self.spec)
        spec["baseline"]["sha256"] = "0" * 64
        r = run_design_tests(spec, self.moved, before_ir=self.ir)
        self.assertNotEqual(r["overall_status"], "PASS")
        self.assertNotEqual(r["exit_code"], 0)

    def test_external_expected_sha_override(self):
        # CI 独立指定预期摘要：正确摘要 → 正常；错误摘要 → 阻断
        r_ok = run_design_tests(self.spec, self.moved, baseline=self.bl,
                                expected_baseline_sha256=self.bl["semantic_sha256"])
        self.assertEqual(r_ok["overall_status"], "FAIL")  # 真实位移失败，但信任校验通过
        r_bad = run_design_tests(self.spec, self.moved, baseline=self.bl,
                                 expected_baseline_sha256="0" * 64)
        self.assertNotEqual(r_bad["overall_status"], "PASS")
        self.assertNotEqual(r_bad["exit_code"], 0)

    def test_binding_without_baseline_blocked(self):
        spec = copy.deepcopy(self.spec)  # 有绑定 sha 但不提供 baseline
        r = run_design_tests(spec, self.ir, baseline=None)
        self.assertNotEqual(r["overall_status"], "PASS")
        self.assertNotEqual(r["exit_code"], 0)


if __name__ == "__main__":
    unittest.main()