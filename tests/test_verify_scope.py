"""RC2 P0-1：verify_fix 目标化修复验收语义回归（第六轮评审 GPT 独立实测驱动）。

核心命题：**指定目标不存在不能被解释为目标修复成功**。
区分「普通工程比较」（scope=None/空）与「明确目标的修复验收」（scope 含真实目标），
并输出结构化信息：目标修改前匹配情况 / 实际修复进展 / 无操作状态 / 目标是否满足。

本文件先于实现编写，用于暴露 6669b1f 的验收语义缺陷：
- 不存在的位号 C33 空命中 scoped_zeroed=True → 误判 PASS_WITH_REMAINING/PASS。
覆盖评审要求的 12 类场景 + GPT 四个实测复现。旧接口字段保持兼容。
"""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract, mcp_server
from eprj3_doctor.apply_fix import apply_actions
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
GOOD_BOARD = FIXTURES / "good-board" / "project"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"
SCH_PCB_MISMATCH = FIXTURES / "sch-pcb-mismatch" / "project"

SCH_C3_ID = "622a30ec54eebe12"
PCB_C99_ID = "d2f9327f64b04b27"


def _ir(project: Path) -> dict[str, Any]:
    return parse_eprj3_project(project).to_dict()


def _context(cfg: dict[str, Any], report: dict[str, Any], profile: str | None = None) -> dict[str, Any]:
    cov = report.get("coverage") or {}
    rules_executed = cov.get("rules_executed")
    if rules_executed is None and isinstance(cov.get("rules"), dict):
        rules_executed = sum(
            1 for r in cov["rules"].values() if isinstance(r, dict) and r.get("status") == "executed"
        )
    return {
        "config_sha256": hashlib.sha256(
            json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
        "enabled_rules": sorted(
            k for k, v in cfg.get("rules", {}).items() if isinstance(v, dict) and v.get("enabled", True)
        ),
        "profile": profile,
        "coverage_status": cov.get("coverage_status"),
        "rules_executed": rules_executed,
        "documents_parsed": cov.get("documents_parsed"),
    }


def _full_verify(
    before_path: Path,
    after_path: Path,
    scope: dict[str, Any] | None = None,
    allowed_changes: list[dict[str, Any]] | None = None,
    profile: str | None = None,
) -> dict[str, Any]:
    """复刻（RC2 后的）MCP verify_fix 完整路径：两侧 parse + run_rules + coverage + 语义 Diff + 上下文。"""
    bp = parse_eprj3_project(before_path)
    ap = parse_eprj3_project(after_path)
    b_ir, a_ir = bp.to_dict(), ap.to_dict()
    cfg_b = load_rules_config(profile=profile, project_dir=bp.project_dir)
    cfg_a = load_rules_config(profile=profile, project_dir=ap.project_dir)
    b_rep = run_rules(b_ir, cfg_b)
    a_rep = run_rules(a_ir, cfg_a)
    b_rep["coverage"] = build_coverage(b_ir, cfg_b, b_rep, profile=profile)
    a_rep["coverage"] = build_coverage(a_ir, cfg_a, a_rep, profile=profile)
    return fix_contract.verify_fix(
        b_rep, a_rep, scope,
        before_ir=b_ir, after_ir=a_ir, allowed_changes=allowed_changes,
        context_before=_context(cfg_b, b_rep, profile),
        context_after=_context(cfg_a, a_rep, profile),
    )


def _delete_component_lines(project: Path, rel: str, comp_id: str) -> None:
    p = project / rel
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [l for l in lines if not (f'"id":"{comp_id}"' in l and '"type":"COMPONENT"' in l)]
    p.write_text("".join(kept), encoding="utf-8")


def _two_bad_silk_board(dest: Path) -> dict[str, Any]:
    """基于 good-board 新增两条压焊盘丝印（BAD1/BAD2），返回 before IR。"""
    shutil.copytree(GOOD_BOARD, dest)
    ir = _ir(dest)
    pads = {p["id"]: p for p in ir["pcb"]["pads"]}
    p1 = pads["1de0f43175bc7d3e:e15"]
    p2 = pads["699b6f3504f08517:e7"]

    def silk(sid: str, x: float, y: float, text: str) -> str:
        return (
            '{"type":"STRING","ticket":9990,"id":"%s"}||'
            '{"partitionId":"","groupId":0,"locked":false,"zIndex":1,"layerId":3,'
            '"x":%s,"y":%s,"text":"%s","fontFamily":"default","fontSize":45,'
            '"strokeWidth":6,"bold":0,"italic":0,"origin":"LEFT_BOTTOM","angle":0}|\n'
            % (sid, x / 0.0254, y / 0.0254, text)
        )

    p = dest / "pcb" / "PCB1.epcb2"
    t = p.read_text(encoding="utf-8")
    if not t.endswith("\n"):
        t += "\n"
    t += silk("bad_silk_1", p1["center_x_mm"], p1["center_y_mm"], "BAD1")
    t += silk("bad_silk_2", p2["center_x_mm"], p2["center_y_mm"], "BAD2")
    p.write_text(t, encoding="utf-8")
    return _ir(dest)


def _swap_c1_pad_nets(project: Path) -> None:
    p = project / "pcb" / "PCB1.epcb2"
    t = p.read_text(encoding="utf-8")
    a = '"id":"[\\"PAD_NET\\",\\"1de0f43175bc7d3e\\",\\"2\\",\\"e14\\"]"}||{"partitionId":"","padNet":"GND"'
    b = '"id":"[\\"PAD_NET\\",\\"1de0f43175bc7d3e\\",\\"1\\",\\"e15\\"]"}||{"partitionId":"","padNet":"TIM_RC"'
    a2 = a.replace('"padNet":"GND"', '"padNet":"TIM_RC"')
    b2 = b.replace('"padNet":"TIM_RC"', '"padNet":"GND"')
    assert a in t and b in t, "PAD_NET 定位失败"
    t = t.replace(a, "@@TMP@@").replace(b, b2).replace("@@TMP@@", a2)
    p.write_text(t, encoding="utf-8")


class ScopeAcceptanceSemanticsTest(unittest.TestCase):
    """fix_contract.verify_fix 目标化验收语义（full-IR 路径，12 类场景）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # ---- GPT 四个实测复现 -------------------------------------------------
    def test_gpt1_no_scope_unchanged_bad_board(self) -> None:
        # 不指定目标：普通比较，坏板前后无变化 → PASS_WITH_REMAINING + no_op，resolved=0/remaining=2。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, None)
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        self.assertEqual(v["mode"], "comparison")
        self.assertEqual(len(v["resolved"]), 0)
        self.assertEqual(len(v["remaining"]), 2)
        self.assertTrue(v["no_op"])
        self.assertEqual(v["progress"]["resolved"], 0)
        self.assertEqual(v["progress"]["remaining"], 2)

    def test_gpt2_existing_target_unfixed_fail(self) -> None:
        # 指定存在问题的 C3 但未修 → FAIL（符合预期）。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"designators": ["C3"]})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["mode"], "targeted_acceptance")
        self.assertFalse(v["scoped_zeroed"])
        self.assertTrue(v["scope_analysis"]["all_targets_found"])

    def test_gpt3_nonexistent_target_must_not_succeed(self) -> None:
        # 核心缺陷：指定不存在的 C33 → 不得判成功（旧版误判 PASS_WITH_REMAINING/scoped_zeroed=True）。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"designators": ["C33"]})
        self.assertNotIn(v["verdict"], ("PASS", "PASS_WITH_REMAINING"))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "scope_target_not_found")
        sa = v["scope_analysis"]
        self.assertFalse(sa["all_targets_found"])
        self.assertIn({"kind": "designator", "value": "C33"}, sa["missing_targets"])
        self.assertFalse(sa["target_satisfied"])
        # 目标修改前匹配情况：C33 在 before 既非真实对象也无 finding。
        t = next(t for t in sa["targets"] if t["value"] == "C33")
        self.assertFalse(t["exists_in_before"])
        self.assertEqual(t["before_findings"], 0)

    def test_gpt4_healthy_nonexistent_target_must_not_succeed(self) -> None:
        # 正常工程指定不存在位号 → 同样不得判 PASS（旧版误判 PASS）。
        v = _full_verify(GOOD_BOARD, GOOD_BOARD, {"designators": ["C33"]})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "scope_target_not_found")
        self.assertFalse(v["scope_analysis"]["all_targets_found"])

    # ---- 评审 12 类场景 ---------------------------------------------------
    def test_scenario02_unknown_rule_not_found(self) -> None:
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"rule_ids": ["E999"]})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "scope_target_not_found")
        self.assertIn({"kind": "rule_id", "value": "E999"}, v["scope_analysis"]["missing_targets"])

    def test_scenario03_empty_scope_is_comparison(self) -> None:
        # 空 scope 等价普通比较（保持旧兼容）：坏板 scoped_zeroed=False，不得 PASS。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {})
        self.assertEqual(v["mode"], "comparison")
        self.assertFalse(v["scoped_zeroed"])
        self.assertNotEqual(v["verdict"], "PASS")
        v2 = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"rule_ids": [], "designators": []})
        self.assertEqual(v2["mode"], "comparison")

    def test_scenario03_illegal_scope_raises(self) -> None:
        ir = _ir(GOOD_BOARD)
        rep = run_rules(ir)
        with self.assertRaises(ValueError):
            fix_contract.verify_fix(rep, rep, {"rule_ids": "W001"}, before_ir=ir, after_ir=ir)
        with self.assertRaises(ValueError):
            fix_contract.verify_fix(rep, rep, {"designators": [1]}, before_ir=ir, after_ir=ir)
        with self.assertRaises(ValueError):
            fix_contract.verify_fix(rep, rep, "W001", before_ir=ir, after_ir=ir)  # type: ignore[arg-type]

    def test_scenario04_unchanged_bad_board_targeted_fail(self) -> None:
        # 同一坏板前后完全无变化 + 明确目标 → FAIL（无操作不得冒充修复）。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"designators": ["C3"]})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(v["no_op"])
        self.assertFalse(v["scope_analysis"]["target_satisfied"])

    def test_scenario05_partial_fix_pass_with_remaining(self) -> None:
        src = self.tmp / "two"
        before_ir = _two_bad_silk_board(src)
        before_rep = run_rules(before_ir)
        self.assertEqual(len(before_rep["findings"]), 2)
        actions = [
            a for a in fix_contract.suggest_fixes(before_rep, before_ir)
            if a["risk_level"] == "safe" and a["params"]["object_id"] == "bad_silk_1"
        ]
        out = self.tmp / "fixed1"
        apply_actions(src, actions, out_dir=out, backend="text")
        v = _full_verify(src, out, None)
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        self.assertEqual(len(v["resolved"]), 1)
        self.assertEqual(len(v["remaining"]), 1)
        self.assertFalse(v["no_op"])
        self.assertEqual(v["progress"]["resolved"], 1)

    def test_scenario06_target_resolved_unrelated_remain(self) -> None:
        # 目标正确解决但仍有无关问题 → 目标化验收 PASS_WITH_REMAINING，target_satisfied=True。
        src = self.tmp / "two2"
        before_ir = _two_bad_silk_board(src)
        before_rep = run_rules(before_ir)
        actions = [
            a for a in fix_contract.suggest_fixes(before_rep, before_ir)
            if a["risk_level"] == "safe" and a["params"]["object_id"] == "bad_silk_1"
        ]
        out = self.tmp / "fixed-target"
        apply_actions(src, actions, out_dir=out, backend="text")
        # 先找出被解决 finding 的位号，作为验收目标。
        v0 = _full_verify(src, out, None)
        resolved_des = (v0["resolved"][0].get("location") or {}).get("designator")
        self.assertTrue(resolved_des)
        v = _full_verify(src, out, {"designators": [resolved_des]})
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        self.assertTrue(v["scoped_zeroed"])
        self.assertTrue(v["scope_analysis"]["target_satisfied"])
        self.assertEqual(v["scope_analysis"]["resolved_in_scope"], 1)
        self.assertEqual(len(v["remaining"]), 1)  # 无关 BAD2 仍在

    def test_scenario07_fix_introduces_unexpected_change(self) -> None:
        # 修复一个问题同时引入非预期修改（换网）→ FAIL。
        before_ir = _ir(SILK_OVER_PAD)
        before_rep = run_rules(before_ir)
        actions = [a for a in fix_contract.suggest_fixes(before_rep, before_ir) if a["risk_level"] == "safe"]
        out = self.tmp / "fix-plus-swap"
        apply_actions(SILK_OVER_PAD, actions, out_dir=out, backend="text")
        _swap_c1_pad_nets(out)
        v = _full_verify(SILK_OVER_PAD, out, None)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any(f["rule_id"] == "W001" for f in v["resolved"]))
        self.assertFalse(v["net_topology_equal"])

    def test_scenario08_delete_component_zeroed_fail(self) -> None:
        after = self.tmp / "del"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        _delete_component_lines(after, "sch/Schematic1/P1.esch2", SCH_C3_ID)
        _delete_component_lines(after, "pcb/PCB1.epcb2", PCB_C99_ID)
        v = _full_verify(SCH_PCB_MISMATCH, after, None)
        self.assertTrue(v["zeroed"])
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("C3", {d["designator"] for d in v["deleted_objects"]})

    def test_scenario09_coverage_minimal_inconclusive(self) -> None:
        # 未知覆盖范围（MINIMAL 空工程/解析失败）导致目标无法验证 → INCONCLUSIVE，不得 PASS。
        ir = _ir(GOOD_BOARD)
        rep = run_rules(ir)
        ctx = _context(load_rules_config(), rep)
        ctx_min = dict(ctx, coverage_status="MINIMAL")
        v = fix_contract.verify_fix(
            rep, rep, {"designators": ["C1"]}, before_ir=ir, after_ir=ir,
            context_before=ctx_min, context_after=ctx_min,
        )
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertEqual(v["verdict_reason"], "coverage_minimal")

    def test_scenario09_target_association_unknown_inconclusive(self) -> None:
        # 目标位号落在板级关联不明集合 → 无法验证 → INCONCLUSIVE。
        ir = _ir(SCH_PCB_MISMATCH)
        rep = run_rules(ir)
        b_ir = copy.deepcopy(ir)
        b_ir.setdefault("board_association", {})["unknown"] = ["C3"]
        ctx = _context(load_rules_config(), rep)
        v = fix_contract.verify_fix(
            rep, rep, {"designators": ["C3"]}, before_ir=b_ir, after_ir=ir,
            context_before=ctx, context_after=ctx,
        )
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertEqual(v["verdict_reason"], "target_association_unknown")

    def test_scenario10_healthy_identical_comparison(self) -> None:
        v = _full_verify(GOOD_BOARD, GOOD_BOARD, None)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["mode"], "comparison")
        self.assertTrue(v["no_op"])
        self.assertEqual(v["progress"]["before_total"], 0)

    def test_scenario11_rerun_completed_fix(self) -> None:
        # 重复执行已完成的修复：before=after=已修好工程 → PASS + no_op，目标已满足、before 无违规。
        before_ir = _ir(SILK_OVER_PAD)
        before_rep = run_rules(before_ir)
        actions = [a for a in fix_contract.suggest_fixes(before_rep, before_ir) if a["risk_level"] == "safe"]
        fixed = self.tmp / "fixed-rerun"
        apply_actions(SILK_OVER_PAD, actions, out_dir=fixed, backend="text")
        v = _full_verify(fixed, fixed, {"rule_ids": ["W001"], "designators": ["C1"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertTrue(v["no_op"])
        self.assertTrue(v["scope_analysis"]["target_satisfied"])
        self.assertEqual(v["scope_analysis"]["before_matched"], 0)

    def test_scenario12_target_exists_no_original_violation(self) -> None:
        # 目标存在但目标规则原本没有违规 → PASS + no_op，before_matched=0（非 FAIL）。
        v = _full_verify(GOOD_BOARD, GOOD_BOARD, {"designators": ["C1"], "rule_ids": ["W001"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertTrue(v["no_op"])
        sa = v["scope_analysis"]
        self.assertTrue(sa["all_targets_found"])
        self.assertEqual(sa["before_matched"], 0)
        self.assertTrue(sa["target_satisfied"])
        c1 = next(t for t in sa["targets"] if t["value"] == "C1")
        self.assertTrue(c1["exists_in_before"])
        self.assertEqual(c1["before_findings"], 0)

    # ---- 旧接口兼容 -------------------------------------------------------
    def test_legacy_fields_preserved(self) -> None:
        v = _full_verify(SILK_OVER_PAD, GOOD_BOARD, None)
        for key in (
            "resolved", "remaining", "new", "before_summary", "after_summary",
            "zeroed", "scoped_zeroed", "verdict", "completeness",
            "verification_context_equal", "coverage_regression", "semantic_changes",
            "unexpected_changes", "deleted_objects", "added_objects", "net_topology_equal",
        ):
            self.assertIn(key, v)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["completeness"], "full")

    def test_findings_only_nonexistent_designator_not_success(self) -> None:
        # 缺 IR 直调：不存在位号（before/after findings 均无）→ 不得判成功。
        ir = _ir(SCH_PCB_MISMATCH)
        rep = run_rules(ir)
        v = fix_contract.verify_fix(rep, rep, {"designators": ["C33"]})
        self.assertNotIn(v["verdict"], ("PASS", "PASS_WITH_REMAINING"))
        self.assertEqual(v["completeness"], "findings_only")


class ScopeMcpContractTest(unittest.TestCase):
    """MCP verify_fix 工具契约：GPT 实测路径 + 结构化字段 + 业务/执行异常区分。"""

    def _call(self, arguments: dict[str, Any]) -> tuple[bool, dict[str, Any] | str]:
        resp = mcp_server._handle_message(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": "verify_fix", "arguments": arguments}}
        )
        if "error" in resp:
            return True, resp["error"]["message"]
        result = resp["result"]
        text = result["content"][0]["text"]
        try:
            return result["isError"], json.loads(text)
        except json.JSONDecodeError:
            return result["isError"], text

    def test_mcp_gpt3_nonexistent_target_fail(self) -> None:
        is_error, payload = self._call(
            {"before_path": str(SCH_PCB_MISMATCH), "after_path": str(SCH_PCB_MISMATCH),
             "scope": {"designators": ["C33"]}}
        )
        self.assertTrue(is_error)
        self.assertIsInstance(payload, dict)
        self.assertEqual(payload["verdict"], "FAIL")
        self.assertEqual(payload["verdict_reason"], "scope_target_not_found")
        self.assertFalse(payload["scope_analysis"]["all_targets_found"])

    def test_mcp_gpt4_healthy_nonexistent_fail(self) -> None:
        is_error, payload = self._call(
            {"before_path": str(GOOD_BOARD), "after_path": str(GOOD_BOARD),
             "scope": {"designators": ["C33"]}}
        )
        self.assertTrue(is_error)
        self.assertEqual(payload["verdict"], "FAIL")

    def test_mcp_gpt1_no_scope_comparison(self) -> None:
        is_error, payload = self._call(
            {"before_path": str(SCH_PCB_MISMATCH), "after_path": str(SCH_PCB_MISMATCH)}
        )
        self.assertFalse(is_error)  # PASS_WITH_REMAINING 非 FAIL
        self.assertEqual(payload["verdict"], "PASS_WITH_REMAINING")
        self.assertEqual(payload["mode"], "comparison")
        self.assertTrue(payload["no_op"])

    def test_mcp_gpt2_existing_target_fail(self) -> None:
        is_error, payload = self._call(
            {"before_path": str(SCH_PCB_MISMATCH), "after_path": str(SCH_PCB_MISMATCH),
             "scope": {"designators": ["C3"]}}
        )
        self.assertTrue(is_error)
        self.assertEqual(payload["verdict"], "FAIL")

    def test_mcp_unknown_rule_fail(self) -> None:
        is_error, payload = self._call(
            {"before_path": str(GOOD_BOARD), "after_path": str(GOOD_BOARD),
             "scope": {"rule_ids": ["E999"]}}
        )
        self.assertTrue(is_error)
        self.assertEqual(payload["verdict_reason"], "scope_target_not_found")

    def test_mcp_empty_scope_comparison(self) -> None:
        is_error, payload = self._call(
            {"before_path": str(SCH_PCB_MISMATCH), "after_path": str(SCH_PCB_MISMATCH), "scope": {}}
        )
        self.assertFalse(is_error)
        self.assertEqual(payload["mode"], "comparison")

    def test_mcp_illegal_scope_unknown_key_is_error(self) -> None:
        # 非法 scope（未知键）→ 工具执行异常（isError 文本），区别于业务 verdict。
        is_error, payload = self._call(
            {"before_path": str(GOOD_BOARD), "after_path": str(GOOD_BOARD), "scope": {"bogus": []}}
        )
        self.assertTrue(is_error)
        self.assertIsInstance(payload, str)
        self.assertIn("scope", payload)

    def test_mcp_structured_fields_present(self) -> None:
        is_error, payload = self._call(
            {"before_path": str(SILK_OVER_PAD), "after_path": str(GOOD_BOARD),
             "scope": {"rule_ids": ["W001"]}}
        )
        self.assertFalse(is_error)
        for key in ("mode", "no_op", "progress", "scope_analysis", "verdict_reason"):
            self.assertIn(key, payload)
        self.assertEqual(payload["mode"], "targeted_acceptance")
        self.assertTrue(payload["scope_analysis"]["target_satisfied"])
        self.assertEqual(payload["progress"]["resolved"], 1)


class MatchModeSemanticsTest(unittest.TestCase):
    """RC2 中期复测：scope 并集/交集语义、空白归一、无操作 vs 真修复、findings_only MINIMAL。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_match_mode_any_union(self) -> None:
        # 默认并集：{E005, C3} 匹配所有 E005（C3+C99）→ before_matched=2。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"rule_ids": ["E005"], "designators": ["C3"]})
        self.assertEqual(v["scope_analysis"]["match_mode"], "any")
        self.assertEqual(v["scope_analysis"]["before_matched"], 2)
        self.assertEqual(v["verdict"], "FAIL")  # 未修复，scope_unmet

    def test_match_mode_all_intersection(self) -> None:
        # 交集：{E005, C3} 仅匹配 C3 的 E005 → before_matched=1。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH,
                         {"rule_ids": ["E005"], "designators": ["C3"], "match_mode": "all"})
        self.assertEqual(v["scope_analysis"]["match_mode"], "all")
        self.assertEqual(v["scope_analysis"]["before_matched"], 1)
        self.assertEqual(v["verdict"], "FAIL")

    def test_match_mode_all_empty_intersection(self) -> None:
        # 好板 {W001, R1} 交集为空（R1 无 W001）→ before_matched=0，PASS/no_op，非「修复了问题」。
        v = _full_verify(GOOD_BOARD, GOOD_BOARD,
                         {"rule_ids": ["W001"], "designators": ["R1"], "match_mode": "all"})
        self.assertEqual(v["scope_analysis"]["before_matched"], 0)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verdict_reason"], "no_op_clean")
        self.assertTrue(v["no_op"])
        self.assertFalse(v["fix_performed"])
        self.assertTrue(v["scope_analysis"]["target_satisfied"])

    def test_match_mode_all_partial_fix(self) -> None:
        # 两条压焊盘丝印，交集目标 {W001, C1} 只修 C1 → 目标解决，无关 C2 仍在 → PASS_WITH_REMAINING。
        src = self.tmp / "two-mm"
        before_ir = _two_bad_silk_board(src)
        before_rep = run_rules(before_ir)
        actions = [
            a for a in fix_contract.suggest_fixes(before_rep, before_ir)
            if a["risk_level"] == "safe" and a["params"]["object_id"] == "bad_silk_1"
        ]
        out = self.tmp / "fixed-mm"
        apply_actions(src, actions, out_dir=out, backend="text")
        v0 = _full_verify(src, out, None)
        des = (v0["resolved"][0].get("location") or {}).get("designator")
        v = _full_verify(src, out, {"rule_ids": ["W001"], "designators": [des], "match_mode": "all"})
        self.assertEqual(v["scope_analysis"]["before_matched"], 1)
        self.assertEqual(v["scope_analysis"]["resolved_in_scope"], 1)
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        self.assertTrue(v["scope_analysis"]["target_satisfied"])
        self.assertTrue(v["fix_performed"])

    def test_match_mode_invalid_raises(self) -> None:
        ir = _ir(GOOD_BOARD)
        rep = run_rules(ir)
        with self.assertRaises(ValueError):
            fix_contract.verify_fix(rep, rep, {"rule_ids": ["W001"], "match_mode": "bogus"}, before_ir=ir, after_ir=ir)

    def test_scope_designator_strip_normalized(self) -> None:
        # 前导/尾随空白归一：' C3 ' → C3 真实存在，不得误判 scope_target_not_found。
        v = _full_verify(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"designators": [" C3 "]})
        self.assertTrue(v["scope_analysis"]["all_targets_found"])
        self.assertEqual(v["verdict_reason"], "scope_unmet")  # 未修复，而非目标不存在

    def test_findings_only_minimal_inconclusive(self) -> None:
        # 缺 IR + context coverage MINIMAL → INCONCLUSIVE（不再因 has_ir 缺失而漏判）。
        # 目标 C3 须在 findings 中有证据（findings_only 以 findings 为存在证据），避免落入保守 not_found。
        ir = _ir(SCH_PCB_MISMATCH)
        rep = run_rules(ir)
        ctx = {"config_sha256": "x", "enabled_rules": [], "coverage_status": "MINIMAL"}
        v = fix_contract.verify_fix(rep, rep, {"designators": ["C3"]}, context_before=ctx, context_after=ctx)
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertEqual(v["verdict_reason"], "coverage_minimal")
        self.assertEqual(v["completeness"], "findings_only")
        self.assertFalse(v["scope_analysis"]["target_satisfied"])

    def test_no_op_healthy_not_described_as_fix(self) -> None:
        # 好板指定 E005（原本无违规）：PASS/no_op_clean，fix_performed=False，status=no_original_violation。
        v = _full_verify(GOOD_BOARD, GOOD_BOARD, {"rule_ids": ["E005"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verdict_reason"], "no_op_clean")
        self.assertTrue(v["no_op"])
        self.assertFalse(v["fix_performed"])
        self.assertEqual(v["progress"]["resolved"], 0)
        t = next(t for t in v["scope_analysis"]["targets"] if t["value"] == "E005")
        self.assertEqual(t["status"], "no_original_violation")

    def test_multi_designator_cross_board(self) -> None:
        # 多位号 + 跨板同位号：multiboard-scope 含跨板 R1；scope 多位号不崩溃、按 fid 多集差计数。
        mb = FIXTURES / "multiboard-scope" / "project"
        v = _full_verify(mb, mb, {"designators": ["R1", "R2"], "match_mode": "any"})
        self.assertIn(v["verdict"], ("FAIL", "PASS_WITH_REMAINING", "PASS", "INCONCLUSIVE"))
        self.assertIsInstance(v["scope_analysis"]["before_matched"], int)
        self.assertEqual(len(v["scope_analysis"]["targets"]), 2)


if __name__ == "__main__":
    unittest.main()
