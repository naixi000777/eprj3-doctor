# -*- coding: utf-8 -*-
"""v0.2.1 内置演示/基线信任分界线/launcher API 的端到端回归。

覆盖：
- CASES 声明且可打开的 8 个视图（material 3 + connector 2 + fakefix 3）逐项结果；
- 独立 run_case_standalone 与真实 ThreadingHTTPServer /launch/api/demo/open；
- fakefix/ruleoff：显式 rules-off 覆盖不得误报 before 篡改，依赖规则关闭且配置改变
  → no_new_findings INCONCLUSIVE/config_changed，总体 INCONCLUSIVE/exit 3；
- 存储基线完整性/外部绑定始终生效：真篡改、重算内部摘要、替换合法基线均 ERROR/exit 2；
- 同一显式配置下关闭规则仍报 relied_rule_disabled；同配置的真实 before 篡改仍阻断；
- 低优先兼容：parse_component_value 委托统一电气解析；板归属/NaN IR 防护。
"""
from __future__ import annotations

import copy
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
WINDOWS = ROOT / "packaging" / "windows"
for _p in (str(WINDOWS), str(SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from launcher import demos  # noqa: E402
from launcher import server as launcher_server  # noqa: E402
from launcher.state import StateHolder  # noqa: E402

from eprj3_doctor.baseline import (  # noqa: E402
    create_baseline,
    effective_identity_sha256,
    full_semantic_sha256,
    load_baseline,
    semantic_sha256,
    verify_baseline_integrity,
)
from eprj3_doctor.design_tests import (  # noqa: E402
    generate_candidate_tests,
    parse_component_value,
    run_design_tests,
)
from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402

GOOD = ROOT / "tests" / "fixtures" / "good-board" / "project"
SILK = ROOT / "tests" / "fixtures" / "silk-over-pad" / "project"
TYPC = ROOT / "tests" / "fixtures" / "typec-breath-led"


def _counts(total, passed, failed=0, inconclusive=0, error=0, skip=0):
    return {"total": total, "pass": passed, "fail": failed, "inconclusive": inconclusive,
            "error": error, "skip": skip}


# CASES 实际声明 8 项（material 3 + connector 2 + fakefix 3）；不把仅 _view_paths 可用的
# 隐藏 material/original 计成第九个内置视图。
EXPECTED = {
    ("material", "error"): {
        "overall": "FAIL", "exit_code": 1, "counts": _counts(7, 6, failed=1),
        "tests": {
            "T001": ("PASS", "position_within_tolerance"),
            "T002": ("PASS", "sch_pcb_value_consistent"),
            "T003": ("PASS", "value_equal"),
            "T004": ("PASS", "footprint_unchanged"),
            "T005": ("PASS", "no_unexpected_deletions"),
            "T006": ("PASS", "procurement_identity_consistent"),
            "T007": ("FAIL", "supplier_manufacturer_mismatch"),
        },
    },
    ("material", "fixed"): {
        "overall": "PASS", "exit_code": 0, "counts": _counts(7, 7),
        "tests": {
            "T001": ("PASS", "position_within_tolerance"),
            "T002": ("PASS", "sch_pcb_value_consistent"),
            "T003": ("PASS", "value_equal"),
            "T004": ("PASS", "footprint_unchanged"),
            "T005": ("PASS", "no_unexpected_deletions"),
            "T006": ("PASS", "procurement_identity_consistent"),
            "T007": ("PASS", "procurement_spec_matches_design"),
        },
    },
    ("material", "compare"): {
        "overall": "PASS", "exit_code": 0, "counts": _counts(7, 7),
        "tests": {
            "T001": ("PASS", "position_within_tolerance"),
            "T002": ("PASS", "sch_pcb_value_consistent"),
            "T003": ("PASS", "value_equal"),
            "T004": ("PASS", "footprint_unchanged"),
            "T005": ("PASS", "no_unexpected_deletions"),
            "T006": ("PASS", "procurement_identity_consistent"),
            "T007": ("PASS", "procurement_spec_matches_design"),
        },
    },
    ("connector", "compare"): {
        "overall": "FAIL", "exit_code": 1, "counts": _counts(2, 1, failed=1),
        "tests": {
            "T001": ("FAIL", "position_out_of_tolerance"),
            "T002": ("PASS", "no_new_findings"),
        },
    },
    ("connector", "before"): {
        "overall": "PASS", "exit_code": 0, "counts": _counts(2, 2),
        "tests": {
            "T001": ("PASS", "position_within_tolerance"),
            "T002": ("PASS", "no_new_findings"),
        },
    },
    ("fakefix", "deleted"): {
        "overall": "FAIL", "exit_code": 1, "counts": _counts(3, 2, failed=1),
        "tests": {
            "T001": ("FAIL", "unexpected_deletions"),
            "T002": ("PASS", "no_new_findings"),
            "T003": ("PASS", "position_within_tolerance"),
        },
    },
    ("fakefix", "ruleoff"): {
        "overall": "INCONCLUSIVE", "exit_code": 3, "counts": _counts(3, 2, inconclusive=1),
        "tests": {
            "T001": ("PASS", "no_unexpected_deletions"),
            "T002": ("INCONCLUSIVE", "config_changed"),
            "T003": ("PASS", "position_within_tolerance"),
        },
    },
    ("fakefix", "moved"): {
        "overall": "FAIL", "exit_code": 1, "counts": _counts(3, 2, failed=1),
        "tests": {
            "T001": ("PASS", "no_unexpected_deletions"),
            "T002": ("PASS", "no_new_findings"),
            "T003": ("FAIL", "position_out_of_tolerance"),
        },
    },
}


class LauncherRuleOffTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="eprj3-v021-launcher-")
        self.tmp = Path(self._tmp.name)
        self._env = mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.tmp / "local")})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()

    def _assert_view_matches(self, result: dict, expected: dict):
        self.assertEqual(result["overall_status"], expected["overall"])
        self.assertEqual(result["exit_code"], expected["exit_code"])
        self.assertEqual(result["counts"], expected["counts"])
        observed = {r["id"]: (r["status"], r["reason"]) for r in result["results"]}
        self.assertEqual(observed, expected["tests"])

    @staticmethod
    def _start_launcher():
        holder = StateHolder()
        ctx = launcher_server.AppContext(holder)
        httpd, port = launcher_server.make_server(holder, ctx, 0)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        return holder, httpd, port, thread

    @staticmethod
    def _stop_launcher(httpd, thread):
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=10)

    @staticmethod
    def _post_json(port: int, path: str, payload: dict):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
        try:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            conn.request("POST", path, body=raw,
                         headers={"Content-Type": "application/json", "Host": f"127.0.0.1:{port}"})
            resp = conn.getresponse()
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body)
        finally:
            conn.close()

    def _fakefix_inputs(self):
        demos.prepare("fakefix")
        ws = demos.workspace("fakefix")
        spec = json.loads((ws / "design-tests.json").read_text(encoding="utf-8"))
        baseline = load_baseline(ws / "baseline.json")
        before_ir = parse_eprj3_project(ws / "before").to_dict()
        after_ir = parse_eprj3_project(ws / "after-ruleoff").to_dict()
        return ws, spec, baseline, before_ir, after_ir

    def test_declared_builtin_views_are_exactly_eight(self):
        declared = {(case, view) for case, meta in demos.CASES.items() for view in meta["views"]}
        self.assertEqual(len(declared), 8)
        self.assertEqual(sum(len(meta["views"]) for meta in demos.CASES.values()), 8)
        self.assertEqual(declared, set(EXPECTED))

    def test_run_case_standalone_all_eight_views(self):
        for (case, view), expected in EXPECTED.items():
            with self.subTest(case=case, view=view):
                result = demos.run_case_standalone(case, view)
                self.assertEqual(set(result), {"case", "view", "overall_status", "counts",
                                               "exit_code", "results"})
                self._assert_view_matches(result, expected)

    def test_http_demo_open_fakefix_ruleoff_autorun_config_changed(self):
        holder, httpd, port, thread = self._start_launcher()
        try:
            status, body = self._post_json(
                port, "/launch/api/demo/open",
                {"case": "fakefix", "view": "ruleoff", "autorun": True},
            )
            self.assertEqual(status, 200, body)
            self.assertTrue(body.get("ok"), body)
            self.assertEqual((body["case"], body["view"]), ("fakefix", "ruleoff"))
            self._assert_view_matches(body["results"], EXPECTED[("fakefix", "ruleoff")])
            # 响应为 API 投影（不含 actual）；完整诊断来自同一 StateHolder 当前结果。
            self.assertEqual(holder.current.results["overall_status"], "INCONCLUSIVE")
            self.assertEqual(holder.current.results["exit_code"], 3)
            detail = next(r for r in holder.current.results["results"] if r["id"] == "T002")
            actual = detail["actual"]
            self.assertEqual((detail["status"], detail["reason"]), ("INCONCLUSIVE", "config_changed"))
            self.assertTrue(actual["config_changed"])
            self.assertNotEqual(actual["before_sha256"], actual["after_sha256"])
            self.assertEqual(actual["relied_rules"], ["E005"])
            self.assertEqual(actual["unresolved_rules"], {"E005": "disabled"})
        finally:
            self._stop_launcher(httpd, thread)

    def test_http_launcher_api_all_eight_views(self):
        holder, httpd, port, thread = self._start_launcher()
        try:
            for (case, view), expected in EXPECTED.items():
                with self.subTest(case=case, view=view):
                    status, body = self._post_json(
                        port, "/launch/api/demo/open",
                        {"case": case, "view": view, "autorun": True},
                    )
                    self.assertEqual(status, 200, body)
                    self.assertTrue(body.get("ok"), body)
                    self.assertEqual((body["case"], body["view"]), (case, view))
                    self._assert_view_matches(body["results"], expected)
                    self.assertEqual(holder.current.results["overall_status"], expected["overall"])
        finally:
            self._stop_launcher(httpd, thread)

    def test_true_baseline_tamper_still_error_exit2_with_config_override(self):
        ws, spec, baseline, before_ir, after_ir = self._fakefix_inputs()
        tampered = copy.deepcopy(baseline)
        target = next(c for c in tampered["snapshot"]["components"] if c.get("designator") == "R1")
        target["x_mm"] += 10.0  # 改内容但保留旧摘要
        r = run_design_tests(spec, after_ir, baseline=tampered, before_ir=before_ir,
                             config_path=str(ws / "rules-off.json"))
        self.assertEqual((r["overall_status"], r["exit_code"]), ("ERROR", 2))
        self.assertIn("baseline_content_hash_mismatch", r["baseline_trust_errors"])
        self.assertTrue(r["baseline_trust_errors"])
        self.assertEqual(r["counts"]["error"], len(spec["tests"]))
        for item in r["results"]:
            self.assertEqual((item["status"], item["reason"]), ("ERROR", "baseline_integrity_blocked"))

    def test_recomputed_anchor_and_replacement_baseline_still_error_exit2(self):
        ws, spec, baseline, before_ir, after_ir = self._fakefix_inputs()
        recomputed = copy.deepcopy(baseline)
        target = next(c for c in recomputed["snapshot"]["components"] if c.get("designator") == "R1")
        target["x_mm"] += 10.0
        snap = recomputed["snapshot"]
        recomputed["semantic_sha256"] = semantic_sha256(snap)
        recomputed["full_semantic_sha256"] = full_semantic_sha256(snap)
        recomputed["effective_identity_sha256"] = effective_identity_sha256(snap)
        self.assertTrue(verify_baseline_integrity(recomputed)["ok"],
                        verify_baseline_integrity(recomputed)["errors"])
        replacement = create_baseline(ws / "after-moved")
        self.assertTrue(verify_baseline_integrity(replacement)["ok"])
        self.assertNotEqual(replacement["semantic_sha256"], baseline["semantic_sha256"])
        for case, bad_baseline, err in (
            ("recomputed_internal_anchor", recomputed, "binding_sha256_mismatch"),
            ("replacement_valid_baseline", replacement, "binding_sha256_mismatch"),
        ):
            with self.subTest(case=case):
                r = run_design_tests(spec, after_ir, baseline=bad_baseline, before_ir=before_ir,
                                     config_path=str(ws / "rules-off.json"))
                self.assertEqual((r["overall_status"], r["exit_code"]), ("ERROR", 2))
                self.assertIn(err, r["baseline_trust_errors"])
                self.assertNotIn("baseline_content_hash_mismatch", r["baseline_trust_errors"])
                self.assertTrue(all(item["reason"] == "baseline_integrity_blocked" for item in r["results"]))

    def test_same_explicit_disabled_config_baseline_reports_relied_rule_disabled(self):
        cfg = self.tmp / "rules-off-silk.json"
        cfg.write_text(json.dumps({"rules": {"silkscreen_clearance": {"enabled": False}}}),
                       encoding="utf-8")
        baseline = create_baseline(SILK, config_path=cfg)
        ir = parse_eprj3_project(SILK).to_dict()
        spec = {"schema_version": "1.0", "tests": [
            {"id": "N", "assert": "no_new_findings", "severity": ["warning"], "rule_ids": ["W001"]},
        ], "baseline": {"file": "baseline.json", "sha256": baseline["semantic_sha256"],
                        "full_sha256": baseline["full_semantic_sha256"]}}
        r = run_design_tests(spec, ir, baseline=baseline, before_ir=ir, config_path=str(cfg))
        self.assertEqual((r["overall_status"], r["exit_code"]), ("INCONCLUSIVE", 3))
        self.assertNotIn("baseline_trust_errors", r)
        detail = r["results"][0]
        self.assertEqual((detail["status"], detail["reason"]), ("INCONCLUSIVE", "relied_rule_disabled"))
        self.assertFalse(detail["actual"]["config_changed"])
        self.assertEqual(detail["actual"]["unresolved_rules"], {"W001": "disabled"})

    def test_same_config_tampered_runtime_before_is_diagnostic_only_with_baseline(self):
        # v0.2.2 N-01：有存储基线时，断言真值只来自通过完整性/外部绑定的 baseline.snapshot；
        # 运行时 before 被篡改只作诊断，不能覆盖冻结真值，也不应据此把合法基线判成篡改。
        ws, spec, baseline, before_ir, after_ir = self._fakefix_inputs()
        forged_before = copy.deepcopy(before_ir)
        target = next(c for c in forged_before["pcb"]["components"] if c.get("designator") == "R1")
        target["x_mm"] += 10.0  # 有效配置未变；仅运行时 before 被篡改，baseline 与 after 仍是原板
        r = run_design_tests(spec, after_ir, baseline=baseline, before_ir=forged_before)
        self.assertEqual((r["overall_status"], r["exit_code"]), ("PASS", 0), r.get("baseline_trust_errors"))
        self.assertNotIn("baseline_trust_errors", r)
        detail = next(item for item in r["results"] if item["id"] == "T003")
        self.assertEqual((detail["status"], detail["reason"]), ("PASS", "position_within_tolerance"))
        stored = next(c for c in baseline["snapshot"]["components"] if c.get("designator") == "R1")
        self.assertAlmostEqual(detail["expected"]["x_mm"], stored["x_mm"])
        self.assertNotAlmostEqual(target["x_mm"], detail["expected"]["x_mm"])

    def test_explicit_cfg_dict_override_with_legacy_and_full_bindings(self):
        ir = parse_eprj3_project(TYPC).to_dict()
        baseline = create_baseline(TYPC)
        spec = generate_candidate_tests(
            ir, designators=["J1"], locks=["position"],
            baseline_sha=baseline["semantic_sha256"],
            baseline_full_sha=baseline["full_semantic_sha256"],
        )
        self.assertIn("full_sha256", spec["baseline"])
        cfg = {"rules": {"silkscreen_clearance": {"pad_margin_mm": 0.42}}}
        r = run_design_tests(spec, ir, baseline=baseline, before_ir=ir, cfg=cfg)
        self.assertNotIn("baseline_trust_errors", r)
        self.assertEqual((r["overall_status"], r["exit_code"]), ("INCONCLUSIVE", 3))
        detail = next(item for item in r["results"] if item["assertion"] == "no_new_findings")
        self.assertEqual((detail["status"], detail["reason"]), ("INCONCLUSIVE", "config_changed"))
        self.assertNotEqual(detail["actual"]["before_sha256"], detail["actual"]["after_sha256"])
        position = next(item for item in r["results"] if item["assertion"] == "position_unchanged")
        self.assertEqual(position["status"], "PASS")


class LauncherV021LowPriorityBoundaryTest(unittest.TestCase):
    def test_parse_component_value_compat_delegates_to_electrical_parser(self):
        self.assertEqual(parse_component_value("4K7"), (4700.0, "resistance", None))
        self.assertEqual(parse_component_value("10uF")[:2], (1e-5, "capacitance"))
        self.assertEqual(parse_component_value("BLUE"), (None, "unknown", "uninterpretable_value"))
        self.assertEqual(parse_component_value(None), (None, "unknown", "missing_value"))

    def test_board_attribution_and_nan_ir_guards_end_to_end(self):
        ir = parse_eprj3_project(GOOD).to_dict()
        board_spec = {"schema_version": "1.0", "tests": [
            {"id": "E", "assert": "component_exists",
             "target": {"designator": "R1", "board": "NO_SUCH_BOARD"}},
        ]}
        rb = run_design_tests(board_spec, ir)
        self.assertEqual((rb["overall_status"], rb["exit_code"]), ("INCONCLUSIVE", 3))
        self.assertEqual((rb["results"][0]["status"], rb["results"][0]["reason"]),
                         ("INCONCLUSIVE", "board_not_found"))

        nan_ir = copy.deepcopy(ir)
        target = next(c for c in nan_ir["pcb"]["components"] if c.get("designator") == "R1")
        target["angle"] = float("nan")
        pos_spec = {"schema_version": "1.0", "tests": [
            {"id": "P", "assert": "position_unchanged", "target": {"designator": "R1"},
             "tolerance_mm": 0.05, "check_angle": True},
        ]}
        rn = run_design_tests(pos_spec, nan_ir, before_ir=ir)
        self.assertEqual((rn["overall_status"], rn["exit_code"]), ("INCONCLUSIVE", 3))
        self.assertEqual((rn["results"][0]["status"], rn["results"][0]["reason"]),
                         ("INCONCLUSIVE", "non_finite_geometry"))


if __name__ == "__main__":
    unittest.main()
