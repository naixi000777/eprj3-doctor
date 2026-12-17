# -*- coding: utf-8 -*-
"""R3 唯一 P0：新增有效身份的独立外部信任锚绑定（版本化完整语义哈希）。

覆盖：正常/变更/合法基线替换/删摘要/重算内部摘要/旧基线迁移/旧基线legacy可信验证/
多板共享ID采购不串板/自动生成规格携带外部绑定/CLI·MCP·Studio 一致。
"""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.baseline import (create_baseline, build_semantic_snapshot, semantic_sha256,
                                    full_semantic_sha256, effective_identity_sha256,
                                    verify_baseline_integrity, BASELINE_SCHEMA_V2)
from eprj3_doctor.design_tests import run_design_tests, generate_candidate_tests
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config
from eprj3_doctor.coverage import build_coverage

DEV_NEW = {"attributes": {"Value": "4.7kΩ", "Supplier Part": "C23162", "Manufacturer Part": "0603WAF4701T5E"}}


def _comp(cid, desig, *, device="d1", board="b1", embedded=None, sp=None, mp=None, value=None,
          pcb="PCB1", pcb_uuid="pd1"):
    return {"id": cid, "designator": desig, "kind": "device", "device_uuid": device,
            "board_uuid": board, "footprint_uuid": "fp1", "footprint_title": "R0603",
            "embedded_attrs": embedded or {}, "attrs": {}, "value": value, "supplier_part": sp,
            "manufacturer_part": mp, "x_mm": 0.0, "y_mm": 0.0, "angle": 0.0, "pcb": pcb, "pcb_uuid": pcb_uuid}


def _ir(pcb, devices=None, sch=None):
    return {"schematics": {"components": sch or [], "pages": []},
            "pcb": {"components": pcb, "pads": [], "documents": [{"uuid": "pd1", "title": "PCB1", "board_uuid": "b1"}]},
            "devices": devices or {"d1": DEV_NEW}, "nets": []}


def _baseline(ir):
    cfg = load_rules_config()
    rep = run_rules(ir, cfg)
    cov = build_coverage(ir, cfg, rep)
    snap = build_semantic_snapshot(ir, cfg, rep, cov)
    return {"schema_version": BASELINE_SCHEMA_V2, "semantic_sha256": semantic_sha256(snap),
            "full_semantic_sha256": full_semantic_sha256(snap),
            "effective_identity_sha256": effective_identity_sha256(snap), "snapshot": snap}


LOCK = {"id": "LOCK", "assert": "component_unchanged", "fields": ["supplier_part"],
        "target": {"designator": "R12", "board": "PCB1"}}


def _spec(baseline, *, full=True):
    b = {"file": "fixture.json", "sha256": baseline["semantic_sha256"]}
    if full:
        b["full_sha256"] = baseline["full_semantic_sha256"]
    return {"schema_version": "1.0", "tests": [LOCK], "baseline": b}


class TrustAnchorTest(unittest.TestCase):
    def setUp(self):
        self.good_ir = _ir([_comp("p", "R12", embedded={"Supplier Part": "C23162", "Value": "4.7kΩ",
                                                        "Manufacturer Part": "0603WAF4701T5E"})])
        self.bad_ir = _ir([_comp("p", "R12", embedded={"Supplier Part": "C21190", "Value": "4.7kΩ",
                                                       "Manufacturer Part": "0603WAF4701T5E"})])
        self.good = _baseline(self.good_ir)
        self.bad = _baseline(self.bad_ir)

    def test_same_legacy_different_full(self):
        self.assertEqual(self.good["semantic_sha256"], self.bad["semantic_sha256"])
        self.assertNotEqual(self.good["full_semantic_sha256"], self.bad["full_semantic_sha256"])

    def test_normal_baseline_normal_project_pass(self):
        r = run_design_tests(_spec(self.good), self.good_ir, baseline=self.good)["results"][0]
        self.assertEqual(r["status"], "PASS")

    def test_normal_baseline_wrong_project_fail(self):
        r = run_design_tests(_spec(self.good), self.bad_ir, baseline=self.good)["results"][0]
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["reason"], "component_changed")

    def test_swap_legitimate_baseline_blocked(self):
        # 保持外部锚不变，仅替换为另一合法基线（错误工程生成）→ 必须阻断
        r = run_design_tests(_spec(self.good), self.bad_ir, baseline=self.bad)
        self.assertEqual(r["overall_status"], "ERROR")
        self.assertIn("full_binding_sha256_mismatch", r["baseline_trust_errors"])

    def test_remove_internal_hash_no_bypass(self):
        tampered = copy.deepcopy(self.good)
        t = next(c for c in tampered["snapshot"]["components"] if c["designator"] == "R12")
        t["effective_identity"]["supplier_part"] = "C21190"
        tampered.pop("full_semantic_sha256", None)
        tampered.pop("effective_identity_sha256", None)
        r = run_design_tests(_spec(self.good), self.bad_ir, baseline=tampered)
        self.assertEqual(r["overall_status"], "ERROR")  # 外部 full 锚独立，删内部摘要不能绕过

    def test_recompute_internal_hash_no_bypass(self):
        tampered = copy.deepcopy(self.good)
        t = next(c for c in tampered["snapshot"]["components"] if c["designator"] == "R12")
        t["effective_identity"]["supplier_part"] = "C21190"
        tampered["full_semantic_sha256"] = full_semantic_sha256(tampered["snapshot"])
        tampered["effective_identity_sha256"] = effective_identity_sha256(tampered["snapshot"])
        r = run_design_tests(_spec(self.good), self.bad_ir, baseline=tampered)
        self.assertEqual(r["overall_status"], "ERROR")  # 重算内部摘要仍不符外部锚
        self.assertIn("full_binding_sha256_mismatch", r["baseline_trust_errors"])

    def test_legacy_only_spec_migration_inconclusive(self):
        # 旧规格仅锁 legacy 摘要，新基线新增身份无外部绑定 → 明确未决（不得 PASS）
        r = run_design_tests(_spec(self.good, full=False), self.bad_ir, baseline=self.good)["results"][0]
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["reason"], "baseline_full_anchor_required")

    def test_old_baseline_migration_and_legacy_trust(self):
        # 旧版基线（v1，无有效身份投影）：采购锁定迁移未决；legacy 完整性仍可验证
        old = copy.deepcopy(self.good)
        old["schema_version"] = "eprj3-doctor.baseline/v1"
        old.pop("full_semantic_sha256", None)
        old.pop("effective_identity_sha256", None)
        for c in old["snapshot"]["components"]:
            c.pop("effective_identity", None)
            c.pop("pcb_uuid", None)
        integ = verify_baseline_integrity(old, expected_sha256=old["semantic_sha256"])
        self.assertTrue(integ["ok"])  # 旧基线 legacy 可信验证保持
        r = run_design_tests(_spec(self.good, full=False), self.bad_ir, baseline=old)["results"][0]
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["reason"], "baseline_migration_required")

    def test_before_ir_regression_requires_external_full_anchor(self):
        # v0.2.2 N-01：无存储基线的兼容路径不再因“调用方传了 before_ir”自动可信。
        # 未声明外部 full 绑定时，采购/新身份锁定只能 INCONCLUSIVE。
        spec = {"schema_version": "1.0", "tests": [LOCK]}
        for after_ir in (self.bad_ir, self.good_ir):
            with self.subTest(after_changed=after_ir is self.bad_ir):
                r = run_design_tests(spec, after_ir, before_ir=self.good_ir)["results"][0]
                self.assertEqual(r["status"], "INCONCLUSIVE")
                self.assertEqual(r["reason"], "baseline_full_anchor_required")
        # 只有调用方给出与 runtime before 实际匹配的独立 full 锚，才恢复旧回归语义：
        # C23162 → C21190 真实变化 FAIL；原样 PASS；错误 full 锚 ERROR 阻断。
        anchor = self.good["full_semantic_sha256"]
        r_changed = run_design_tests(
            spec, self.bad_ir, before_ir=self.good_ir,
            expected_baseline_full_sha256=anchor,
        )["results"][0]
        self.assertEqual((r_changed["status"], r_changed["reason"]), ("FAIL", "component_changed"))
        r_same = run_design_tests(
            spec, self.good_ir, before_ir=self.good_ir,
            expected_baseline_full_sha256=anchor,
        )["results"][0]
        self.assertEqual(r_same["status"], "PASS")
        r_bad_anchor = run_design_tests(
            spec, self.good_ir, before_ir=self.good_ir,
            expected_baseline_full_sha256="0" * 64,
        )
        self.assertEqual((r_bad_anchor["overall_status"], r_bad_anchor["exit_code"]), ("ERROR", 2))
        self.assertIn("before_snapshot_full_binding_mismatch", r_bad_anchor["baseline_trust_errors"])

    def test_generated_spec_carries_full_binding(self):
        spec = generate_candidate_tests(self.good_ir, designators=["R12"], locks=["value"],
                                        baseline_sha=self.good["semantic_sha256"],
                                        baseline_full_sha=self.good["full_semantic_sha256"])
        self.assertEqual(spec["baseline"]["full_sha256"], self.good["full_semantic_sha256"])
        self.assertEqual(spec["baseline"]["sha256"], self.good["semantic_sha256"])

    def test_schema_downgrade_blocked(self):
        # 含新增身份字段却降级 v1 且无任何保护登记 → 反降级报错
        downgraded = copy.deepcopy(self.good)
        downgraded["schema_version"] = "eprj3-doctor.baseline/v1"
        downgraded.pop("full_semantic_sha256", None)
        downgraded.pop("effective_identity_sha256", None)
        integ = verify_baseline_integrity(downgraded, expected_sha256=downgraded["semantic_sha256"])
        self.assertIn("new_identity_fields_unprotected", integ["errors"])

    def test_multi_board_procurement_no_cross_board(self):
        # 多板共享图元 ID：采购身份按板限定，不串板
        docs = [{"uuid": "pd1", "title": "PCB1", "board_uuid": "b1"},
                {"uuid": "pd2", "title": "PCB2", "board_uuid": "b2"}]
        pcb = [_comp("shared", "R12", board="b1", pcb="PCB1", pcb_uuid="pd1",
                     embedded={"Supplier Part": "C23162", "Value": "4.7kΩ", "Manufacturer Part": "0603WAF4701T5E"}),
               _comp("shared", "R12", board="b2", pcb="PCB2", pcb_uuid="pd2",
                     embedded={"Supplier Part": "C21190", "Value": "4.7kΩ", "Manufacturer Part": "0603WAF4701T5E"})]
        ir = _ir(pcb)
        ir["pcb"]["documents"] = docs
        bl = _baseline(ir)
        lock2 = {"id": "L2", "assert": "component_unchanged", "fields": ["supplier_part"],
                 "target": {"designator": "R12", "board": "PCB2"}}
        spec = {"schema_version": "1.0", "tests": [lock2],
                "baseline": {"file": "f.json", "sha256": bl["semantic_sha256"], "full_sha256": bl["full_semantic_sha256"]}}
        # PCB2 R12 基线 C21190，工程不变 → PASS（不借用 PCB1 的 C23162）
        r = run_design_tests(spec, ir, baseline=bl)["results"][0]
        self.assertEqual(r["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
