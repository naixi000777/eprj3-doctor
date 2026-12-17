# -*- coding: utf-8 -*-
"""质量门判定逻辑单元测试：状态聚合 / 退出码 / 阶段门禁 / 分组解析。"""
from __future__ import annotations

import importlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

# 以唯一包名从 scripts/competition 加载质量门实现，避免与 unittest discover(tests/)
# 把 tests/competition 注册为顶层 "competition" 包时的命名冲突（_FailedTest 根因）。
_PKG_DIR = Path(__file__).resolve().parents[2] / "scripts" / "competition"
_PKG_NAME = "competition_qa_gate"
if _PKG_NAME not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        _PKG_NAME, _PKG_DIR / "__init__.py", submodule_search_locations=[str(_PKG_DIR)])
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[_PKG_NAME] = _mod
    _spec.loader.exec_module(_mod)
qa_common = importlib.import_module(f"{_PKG_NAME}.qa_common")
qa_gate = importlib.import_module(f"{_PKG_NAME}.qa_gate")

Check = qa_common.Check
aggregate_group_status = qa_common.aggregate_group_status
compute_verdict = qa_common.compute_verdict
status_counts = qa_common.status_counts
gate_approved = qa_gate.gate_approved
load_core_gate = qa_gate.load_core_gate
parse_groups = qa_gate.parse_groups


def _g(status: str, required: bool = False) -> dict:
    return {"status": status, "required": required, "counts": {}, "checks": []}


class TestStatusAggregation(unittest.TestCase):
    def test_empty_is_not_run(self):
        self.assertEqual(aggregate_group_status([]), "NOT_RUN")

    def test_fail_dominates(self):
        checks = [Check("a", "", "PASS"), Check("b", "", "BLOCKED"), Check("c", "", "FAIL")]
        self.assertEqual(aggregate_group_status(checks), "FAIL")

    def test_blocked_over_inconclusive(self):
        checks = [Check("a", "", "PASS"), Check("b", "", "INCONCLUSIVE"), Check("c", "", "BLOCKED")]
        self.assertEqual(aggregate_group_status(checks), "BLOCKED")

    def test_inconclusive_over_pass(self):
        checks = [Check("a", "", "PASS"), Check("b", "", "INCONCLUSIVE")]
        self.assertEqual(aggregate_group_status(checks), "INCONCLUSIVE")

    def test_skip_never_pass(self):
        self.assertEqual(aggregate_group_status([Check("a", "", "SKIP")]), "SKIP")
        self.assertEqual(aggregate_group_status([Check("a", "", "NOT_RUN")]), "NOT_RUN")

    def test_pass_with_skip_is_pass_but_counts_visible(self):
        checks = [Check("a", "", "PASS"), Check("b", "", "SKIP")]
        self.assertEqual(aggregate_group_status(checks), "PASS")
        self.assertEqual(status_counts(checks)["SKIP"], 1)

    def test_all_pass(self):
        self.assertEqual(aggregate_group_status([Check("a", "", "PASS")]), "PASS")


class TestVerdict(unittest.TestCase):
    def test_fail_exit_1(self):
        groups = {"offline": _g("FAIL", True), "integration": _g("PASS", True), "documentation": _g("PASS", True)}
        overall, code, _ = compute_verdict("pre-integration", groups)
        self.assertEqual((overall, code), ("FAIL", 1))

    def test_required_blocked_exit_2(self):
        groups = {"offline": _g("BLOCKED", True), "integration": _g("PASS", True), "documentation": _g("PASS", True)}
        overall, code, _ = compute_verdict("pre-integration", groups)
        self.assertEqual((overall, code), ("BLOCKED", 2))

    def test_real_blocked_optional_in_pre_integration(self):
        groups = {"offline": _g("PASS", True), "integration": _g("PASS", True),
                  "documentation": _g("PASS", True), "real": _g("BLOCKED"),
                  "windows": _g("NOT_RUN"), "extension": _g("NOT_RUN"), "release-artifacts": _g("PASS")}
        overall, code, notes = compute_verdict("pre-integration", groups)
        self.assertEqual(code, 0)
        self.assertEqual(overall, "PASS_WITH_GAPS")
        self.assertTrue(any("PRE-INTEGRATION" in n for n in notes))

    def test_final_candidate_real_blocked_exit_2(self):
        groups = {g: _g("PASS", True) for g in ("offline", "integration", "windows", "extension",
                                               "documentation", "release-artifacts")}
        groups["real"] = _g("BLOCKED", True)
        overall, code, _ = compute_verdict("final-candidate", groups)
        self.assertEqual((overall, code), ("BLOCKED", 2))

    def test_required_inconclusive_exit_0_but_not_pass(self):
        groups = {"offline": _g("PASS", True), "integration": _g("SKIP", True), "documentation": _g("PASS", True)}
        overall, code, _ = compute_verdict("pre-integration", groups)
        self.assertEqual(code, 0)
        self.assertEqual(overall, "INCONCLUSIVE")

    def test_partial_selection_not_full_release(self):
        groups = {"offline": _g("PASS", True)}
        overall, code, notes = compute_verdict("pre-integration", groups, all_selected=False)
        self.assertEqual(code, 0)
        self.assertEqual(overall, "PASS_PARTIAL")
        self.assertTrue(any("未选必需组" in n for n in notes))

    def test_all_pass(self):
        groups = {g: _g("PASS") for g in ("offline", "integration", "windows", "extension",
                                          "real", "documentation", "release-artifacts")}
        overall, code, _ = compute_verdict("final-candidate", groups)
        self.assertEqual((overall, code), ("PASS", 0))


class TestGroupParsing(unittest.TestCase):
    def test_all(self):
        self.assertEqual(len(parse_groups("all")), 7)

    def test_multi_and_dedupe(self):
        self.assertEqual(parse_groups("offline, integration,offline"), ["offline", "integration"])

    def test_unknown_raises(self):
        with self.assertRaises(ValueError):
            parse_groups("offline,bogus")

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            parse_groups(" , ")


class TestCoreGate(unittest.TestCase):
    def test_missing_gate_fail_safe(self):
        with tempfile.TemporaryDirectory() as td:
            gate = load_core_gate(Path(td))
            self.assertEqual(gate["status"], "MISSING")
            self.assertFalse(gate_approved(gate))

    def test_waiting_not_approved(self):
        self.assertFalse(gate_approved({"status": "WAITING_INDEPENDENT_ACCEPTANCE"}))

    def test_approved_requires_fingerprint(self):
        self.assertFalse(gate_approved({"status": "APPROVED", "approved_fingerprint": None}))
        self.assertTrue(gate_approved({"status": "APPROVED", "approved_fingerprint": "abc123"}))

    def test_approved_for_integration(self):
        self.assertTrue(gate_approved({"status": "APPROVED_FOR_INTEGRATION", "approved_fingerprint": "abc"}))
        self.assertFalse(gate_approved({"status": "APPROVED_FOR_INTEGRATION", "approved_fingerprint": None}))
        self.assertFalse(gate_approved({"status": "WAITING_INDEPENDENT_ACCEPTANCE", "approved_fingerprint": "abc"}))

    def test_unreadable_gate(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "integration"
            p.mkdir()
            (p / "CORE_GATE.json").write_text("{bad json", encoding="utf-8")
            gate = load_core_gate(Path(td))
            self.assertEqual(gate["status"], "UNREADABLE")
            self.assertFalse(gate_approved(gate))


class TestFinalCandidateRefusal(unittest.TestCase):
    def test_refuses_when_gate_closed(self):
        run_gate = qa_gate.run_gate
        with tempfile.TemporaryDirectory() as td:
            lab = Path(td)
            out = lab / "result.json"
            code = run_gate(["--phase", "final-candidate", "--groups", "real",
                             "--lab-dir", str(lab), "--json", str(out)])
            self.assertEqual(code, 2)
            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(report["verdict"]["overall"], "BLOCKED")
            self.assertEqual(report["groups"]["real"]["status"], "BLOCKED")
            self.assertIn("boundaries", report)
            self.assertIn("environment", report)


if __name__ == "__main__":
    unittest.main()