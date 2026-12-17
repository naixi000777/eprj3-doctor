# -*- coding: utf-8 -*-
"""Project REAL 可靠性整改 TD-001：finding 身份路径大小写归一与基线向后兼容。

客户端保存归一文件名大小写（MCU.esch2→mcu.esch2）不得把同一既有问题误判新增；
fid 本身保留原始路径（基线哈希/信任锚不变）；匹配仅归一文件路径段，不整体 lower()；
真实新增/同名不同文档/大小写敏感盘独立文档不得被吞掉。
"""
from __future__ import annotations

import unittest

from eprj3_doctor.fix_contract import (finding_fid, finding_match_key, fold_fid_file_case,
                                       baseline_fid_match_keys)
from eprj3_doctor.design_tests import _assert_no_new_findings


def _finding(rule, scope, file, desig="-", pin="-", obj_id=None, severity="error"):
    extra = {"scope": scope}
    if pin != "-":
        extra["pin_number"] = pin
    if obj_id is not None:
        extra["component_id"] = obj_id
    return {"rule_id": rule, "severity": severity, "designator": desig,
            "location": {"file": file, "designator": desig}, "extra": extra, "message": "x"}


def _ctx(before_fids, after_findings, *, rules=None):
    return {
        "before_snapshot": {"findings": [{"fid": f, "rule_id": f.split(":")[0], "severity": "error"} for f in before_fids],
                            "config": {"config_sha256": "a" * 64}},
        "after_report": {"findings": after_findings},
        "coverage": {"effective_config": {"sha256": "a" * 64},
                     "rules": rules or {"E001": {"status": "executed"}}},
    }


TEST = {"id": "N", "assert": "no_new_findings", "severity": ["error"]}


class FidNormalizationTest(unittest.TestCase):
    def test_file_case_folded_only(self):
        fid = "E001:13:sch/TraceveilV2/MCU.esch2|M1|13"
        self.assertEqual(fold_fid_file_case(fid), "E001:13:sch/traceveilv2/mcu.esch2|M1|13")

    def test_designator_case_preserved(self):
        # 位号/网名真实大小写不得被归一
        fid = "E001:-:sch/p.esch2|NetA|1"
        self.assertEqual(fold_fid_file_case(fid), "E001:-:sch/p.esch2|NetA|1")
        self.assertNotEqual(fold_fid_file_case("E001:-:f|NetA|1"), fold_fid_file_case("E001:-:f|neta|1"))

    def test_object_id_fid_unchanged(self):
        fid = "E001:-:616e1fbe72a949dc:e33"
        self.assertEqual(fold_fid_file_case(fid), fid)

    def test_fid_preserves_original_path(self):
        f = _finding("E001", "13", "sch/MCU.esch2", "M1", "13")
        self.assertIn("MCU.esch2", finding_fid(f))           # fid 保留原始大小写
        self.assertIn("mcu.esch2", finding_match_key(f))      # 匹配键归一

    def test_same_object_different_rule_distinct(self):
        f1 = _finding("E001", "-", "sch/p.esch2", "R1")
        f2 = _finding("E002", "-", "sch/p.esch2", "R1")
        self.assertNotEqual(finding_match_key(f1), finding_match_key(f2))

    def test_same_rule_different_object_distinct(self):
        f1 = _finding("E001", "-", "sch/p.esch2", "R1")
        f2 = _finding("E001", "-", "sch/p.esch2", "R2")
        self.assertNotEqual(finding_match_key(f1), finding_match_key(f2))

    def test_baseline_case_distinct_docs_ambiguous(self):
        # Linux 大小写敏感盘：两个仅大小写不同的独立文档 fid → 归一会合并 → ambiguous
        keys, amb = baseline_fid_match_keys(["E001:-:sch/P.esch2|R1|1", "E001:-:sch/p.esch2|R1|1"])
        self.assertTrue(amb)
        self.assertEqual(len(keys), 1)

    def test_baseline_no_collapse_not_ambiguous(self):
        keys, amb = baseline_fid_match_keys(["E001:-:sch/p.esch2|R1|1", "E001:-:sch/p.esch2|R2|1"])
        self.assertFalse(amb)


class NoNewFindingsCaseTest(unittest.TestCase):
    def test_path_case_only_change_pass(self):
        # T01/T02 型：仅文件名大小写变化 → 同一既有问题，no_new_findings PASS
        before = ["E001:13:sch/TraceveilV2/MCU.esch2|M1|13"]
        after = [_finding("E001", "13", "sch/TraceveilV2/mcu.esch2", "M1", "13")]
        r = _assert_no_new_findings(TEST, _ctx(before, after))
        self.assertEqual(r["status"], "PASS")

    def test_real_new_error_with_case_change_detected(self):
        # 大小写变化同时发生真实新增错误 → 仍 FAIL
        before = ["E001:13:sch/MCU.esch2|M1|13"]
        after = [_finding("E001", "13", "sch/mcu.esch2", "M1", "13"),
                 _finding("E001", "7", "sch/mcu.esch2", "M1", "7")]  # 新增 pin7
        r = _assert_no_new_findings(TEST, _ctx(before, after))
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(len(r["actual"]["new"]), 1)

    def test_same_count_old_gone_new_appears(self):
        # 数量相同但旧问题消失/新问题出现 → FAIL
        before = ["E001:-:sch/p.esch2|R1|1"]
        after = [_finding("E001", "-", "sch/p.esch2", "R2", "1")]
        r = _assert_no_new_findings(TEST, _ctx(before, after))
        self.assertEqual(r["status"], "FAIL")

    def test_object_id_stable_across_rename(self):
        # 文件重命名但对象 id 稳定 → fid 用 object_id，匹配不变
        before = ["E001:-:abc123:e1"]
        after = [_finding("E001", "-", "sch/renamed.esch2", "R1", obj_id="abc123:e1")]
        # object_id 形式 fid：extra.component_id="abc123:e1" → fid "E001:-:abc123:e1"
        r = _assert_no_new_findings(TEST, _ctx(before, after))
        self.assertEqual(r["status"], "PASS")

    def test_ambiguous_baseline_falls_back_exact(self):
        # 基线含大小写敏感独立文档 → 回退精确匹配，不合并
        before = ["E001:-:sch/P.esch2|R1|1", "E001:-:sch/p.esch2|R1|1"]
        after = [_finding("E001", "-", "sch/p.esch2", "R1", "1")]
        r = _assert_no_new_findings(TEST, _ctx(before, after))
        self.assertEqual(r["actual"]["matching"], "exact")
        self.assertTrue(r["actual"]["file_case_ambiguous"])

    def test_relied_rule_disabled_inconclusive(self):
        before = ["E001:-:sch/p.esch2|R1|1"]
        after = []
        r = _assert_no_new_findings(TEST, _ctx(before, after, rules={"E001": {"status": "disabled"}}))
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["reason"], "relied_rule_disabled")


if __name__ == "__main__":
    unittest.main()