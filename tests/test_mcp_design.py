"""RC3 MCP 设计测试工具端到端测试（真实 stdio 会话，复用 test_mcp 辅助）。"""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.baseline import create_baseline
from eprj3_doctor.design_tests import generate_candidate_tests
from eprj3_doctor.project_parser import parse_eprj3_project

# 兼容两种发现模式：unittest tests.* 包导入 与 verify.py discover(tests) 顶层导入。
try:
    from tests.test_mcp import _run_session, _initialize, _call, _by_id, GOOD_BOARD
except ModuleNotFoundError:
    from test_mcp import _run_session, _initialize, _call, _by_id, GOOD_BOARD


def _structured(resp):
    return resp["result"].get("structuredContent")


def _make_moved_copy(dst: Path) -> str:
    """复制 good-board 并把首个器件沿 +X 平移 1mm（真实文件修改）。返回被移动位号。"""
    shutil.copytree(GOOD_BOARD, dst)
    ir = parse_eprj3_project(dst).to_dict()
    comp = ir["pcb"]["components"][0]
    cid, desig = comp["id"], comp["designator"]
    epcb = dst / "pcb" / "PCB1.epcb2"
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if '"type":"COMPONENT"' in line and f'"id":"{cid}"' in line:
            head, _, rest = line.partition("||")
            data_str, sep, tail = rest.rpartition("|")
            data = json.loads(data_str)
            data["x"] = round(data.get("x", 0) + 1.0 / 0.0254, 6)
            lines[i] = head + "||" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + sep + tail
            break
    epcb.write_text("".join(lines), encoding="utf-8")
    return desig


class McpDesignToolsTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.bl = self.tmp / "baseline.json"
        self.bl.write_text(json.dumps(create_baseline(GOOD_BOARD)), encoding="utf-8")
        self.ir = parse_eprj3_project(GOOD_BOARD).to_dict()

    def tearDown(self):
        self.td.cleanup()

    def _session(self, calls):
        msgs = [_initialize(1)] + [_call(i + 2, name, args) for i, (name, args) in enumerate(calls)]
        return _by_id(_run_session(msgs))

    def test_inspect_baseline(self):
        by = self._session([("inspect_baseline", {"baseline_path": str(self.bl)})])
        s = _structured(by[2])
        self.assertEqual(s["schema_version"], "eprj3-doctor.baseline/v2")
        self.assertGreater(s["counts"]["components"], 0)
        self.assertTrue(s["semantic_sha256"])

    def test_validate_test_spec_ok_and_bad(self):
        good = generate_candidate_tests(self.ir, designators=["R1"], locks=["no_delete"])
        by = self._session([
            ("validate_test_spec", {"spec": good}),
            ("validate_test_spec", {"spec": {"schema_version": "1.0", "tests": []}}),
        ])
        self.assertTrue(_structured(by[2])["ok"])
        self.assertFalse(_structured(by[3])["ok"])

    def test_run_design_tests_pass_and_inconclusive(self):
        spec_exists = {"schema_version": "1.0", "tests": [
            {"id": "T1", "assert": "component_exists", "target": {"designator": "R1"}}]}
        spec_pos = generate_candidate_tests(self.ir, designators=["R1"], locks=["position"])
        by = self._session([
            ("run_design_tests", {"project_path": str(GOOD_BOARD), "spec": spec_exists}),
            ("run_design_tests", {"project_path": str(GOOD_BOARD), "spec": spec_pos}),
        ])
        self.assertEqual(_structured(by[2])["overall_status"], "PASS")
        self.assertEqual(_structured(by[3])["overall_status"], "INCONCLUSIVE")  # 无基线

    def test_run_with_baseline_pass(self):
        spec = generate_candidate_tests(self.ir, designators=["R1"], locks=["position"],
                                        baseline_sha=create_baseline(GOOD_BOARD)["semantic_sha256"])
        by = self._session([("run_design_tests", {
            "project_path": str(GOOD_BOARD), "spec": spec, "baseline_path": str(self.bl)})])
        result = _structured(by[2])
        self.assertEqual(result["overall_status"], "PASS", json.dumps(result, ensure_ascii=False)[:2500])

    def test_compare_designs_identical(self):
        by = self._session([("compare_designs", {"before_path": str(GOOD_BOARD), "after_path": str(GOOD_BOARD)})])
        s = _structured(by[2])
        self.assertTrue(s["semantic_diff"]["net_topology_equal"])
        self.assertIn(s["verified_fix"]["verdict"], ("PASS", "PASS_WITH_REMAINING"))

    def test_compare_designs_detects_different_project_local_configs(self):
        before, after = self.tmp / "before", self.tmp / "after"
        shutil.copytree(GOOD_BOARD, before)
        shutil.copytree(GOOD_BOARD, after)
        for proj, margin in ((before, 0.42), (after, 0.43)):
            (proj / ".eprj3doctor.json").write_text(json.dumps(
                {"rules": {"silkscreen_clearance": {"pad_margin_mm": margin}}}
            ), encoding="utf-8")
        by = self._session([("compare_designs", {
            "before_path": str(before), "after_path": str(after)})])
        s = _structured(by[2])
        self.assertFalse(s["verified_fix"]["verification_context_equal"])
        self.assertEqual(s["verified_fix"]["verdict_reason"], "context_mismatch")

    def test_compare_designs_moved_with_spec(self):
        moved = self.tmp / "moved"
        desig = _make_moved_copy(moved)
        spec = generate_candidate_tests(self.ir, designators=[desig], locks=["position"],
                                        baseline_sha=create_baseline(GOOD_BOARD)["semantic_sha256"])
        by = self._session([("compare_designs", {
            "before_path": str(GOOD_BOARD), "after_path": str(moved),
            "spec": spec, "baseline_path": str(self.bl)})])
        s = _structured(by[2])
        self.assertFalse(s["semantic_diff"]["net_topology_equal"] is None)
        self.assertEqual(s["design_tests"]["overall_status"], "FAIL")

    def test_explain_test_failure(self):
        spec = {"schema_version": "1.0", "tests": [
            {"id": "T1", "assert": "component_exists", "target": {"designator": "NOPE"}}]}
        by = self._session([("explain_test_failure", {"project_path": str(GOOD_BOARD), "spec": spec})])
        s = _structured(by[2])
        self.assertTrue(s["found"])
        self.assertEqual(s["reason_code"], "component_missing")
        self.assertTrue(s["reason_zh"])

    def test_original_six_still_work(self):
        by = self._session([("check_project", {"project_path": str(GOOD_BOARD)})])
        s = _structured(by[2])
        self.assertEqual(s["summary"]["error"], 0)

    def test_guard_rejects_unknown_param(self):
        msgs = [_initialize(1), _call(2, "inspect_baseline", {"baseline_path": str(self.bl), "bogus": 1})]
        resp = _run_session(msgs)
        by = _by_id(resp)
        self.assertIn("error", by[2])  # -32602 未知参数


if __name__ == "__main__":
    unittest.main()
