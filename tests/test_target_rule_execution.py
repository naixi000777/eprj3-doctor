"""RC2 第六轮独立校验 P0-1：目标规则未执行却验收 PASS 缺陷回归。

核心命题：必须区分目标规则「存在 / 启用 / 实际执行 / 适用 / 无违规」。
- 显式目标规则前后均 disabled → INCONCLUSIVE（target_rule_disabled），target_satisfied=false。
- 目标规则 NA（无适用对象/缺必要输入）→ INCONCLUSIVE（target_rule_na），不得当正常无违规通过。
- 修改前启用、修改后关闭 → 仍 FAIL（上下文不等）。
- 不得因无关规则未启用而阻断其他目标正常验收。
先失败回归，后修复实现。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
GOOD_BOARD = FIXTURES / "good-board" / "project"
SCH_PCB_MISMATCH = FIXTURES / "sch-pcb-mismatch" / "project"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"


def _ctx(cfg: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    cov = report.get("coverage") or {}
    return {
        "config_sha256": hashlib.sha256(json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        "enabled_rules": sorted(k for k, v in cfg.get("rules", {}).items() if isinstance(v, dict) and v.get("enabled", True)),
        "coverage_status": cov.get("coverage_status"),
    }


def _full(before: Path, after: Path, scope: dict[str, Any] | None) -> dict[str, Any]:
    bp = parse_eprj3_project(before)
    ap = parse_eprj3_project(after)
    bi, ai = bp.to_dict(), ap.to_dict()
    cb = load_rules_config(project_dir=bp.project_dir)
    ca = load_rules_config(project_dir=ap.project_dir)
    br, ar = run_rules(bi, cb), run_rules(ai, ca)
    br["coverage"] = build_coverage(bi, cb, br)
    ar["coverage"] = build_coverage(ai, ca, ar)
    return fix_contract.verify_fix(
        br, ar, scope, before_ir=bi, after_ir=ai,
        context_before=_ctx(cb, br), context_after=_ctx(ca, ar),
    )


def _disable(project: Path, rule_key: str) -> None:
    cfg_path = project / ".eprj3doctor.json"
    cfg = {}
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg.setdefault("rules", {}).setdefault(rule_key, {})["enabled"] = False
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")


class TargetRuleExecutionTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_repro_a_e005_disabled_both_sides(self) -> None:
        # 复现 A：sch-pcb-mismatch 关闭 E005，before==after，scope E005 → 不得 PASS。
        a = self.tmp / "a"
        shutil.copytree(SCH_PCB_MISMATCH, a)
        _disable(a, "sch_pcb_consistency")
        v = _full(a, a, {"rule_ids": ["E005"]})
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertEqual(v["verdict_reason"], "target_rule_disabled")
        self.assertFalse(v["scope_analysis"]["target_satisfied"])
        t = next(t for t in v["scope_analysis"]["targets"] if t["value"] == "E005")
        self.assertEqual(t["execution_before"], "disabled")
        self.assertEqual(t["execution_after"], "disabled")

    def test_repro_b_w005_default_disabled(self) -> None:
        # 复现 B：good-board 默认 W005 disabled，scope W005 → 不得 PASS。
        v = _full(GOOD_BOARD, GOOD_BOARD, {"rule_ids": ["W005"]})
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertEqual(v["verdict_reason"], "target_rule_disabled")
        self.assertFalse(v["scope_analysis"]["target_satisfied"])

    def test_before_enabled_after_disabled_fail(self) -> None:
        # 修改前启用、修改后关闭 → 上下文不等 → FAIL（不得 INCONCLUSIVE 掩盖）。
        after = self.tmp / "off-after"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        _disable(after, "sch_pcb_consistency")
        v = _full(SCH_PCB_MISMATCH, after, {"rule_ids": ["E005"]})
        self.assertEqual(v["verdict"], "FAIL")

    def test_unrelated_disabled_rule_does_not_block(self) -> None:
        # 无关规则 W002 关闭，目标 W001（执行且无违规）正常验收 → 不被阻断。
        a = self.tmp / "unrelated"
        shutil.copytree(GOOD_BOARD, a)
        _disable(a, "bom_and_lcsc_part")
        v = _full(a, a, {"rule_ids": ["W001"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verdict_reason"], "no_op_clean")
        self.assertTrue(v["scope_analysis"]["target_satisfied"])

    def test_executed_no_violation_legit_pass(self) -> None:
        # 目标规则实际执行且无违规（good-board W001 executed）→ 合法 PASS/no_op。
        v = _full(GOOD_BOARD, GOOD_BOARD, {"rule_ids": ["W001"]})
        self.assertEqual(v["verdict"], "PASS")
        t = next(t for t in v["scope_analysis"]["targets"] if t["value"] == "W001")
        self.assertEqual(t["execution_before"], "executed")
        self.assertEqual(t["status"], "no_original_violation")

    def test_multi_target_partial_disabled_any(self) -> None:
        # 多目标 any：E005 关闭 + W001 执行；含不可验证目标 → INCONCLUSIVE。
        a = self.tmp / "multi-any"
        shutil.copytree(GOOD_BOARD, a)
        _disable(a, "sch_pcb_consistency")
        v = _full(a, a, {"rule_ids": ["E005", "W001"], "match_mode": "any"})
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertEqual(v["verdict_reason"], "target_rule_disabled")

    def test_multi_target_partial_disabled_all(self) -> None:
        a = self.tmp / "multi-all"
        shutil.copytree(GOOD_BOARD, a)
        _disable(a, "sch_pcb_consistency")
        v = _full(a, a, {"rule_ids": ["E005", "W001"], "match_mode": "all"})
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertFalse(v["scope_analysis"]["target_satisfied"])

    def test_na_rule_inconclusive(self) -> None:
        # 目标规则 NA（无适用对象）→ INCONCLUSIVE/target_rule_na，不得当无违规通过。
        # 构造：good-board 报告，将 W001 覆盖状态置 na（无丝印支持对象的等价情形）。
        bp = parse_eprj3_project(GOOD_BOARD)
        bi = bp.to_dict()
        cb = load_rules_config(project_dir=bp.project_dir)
        br = run_rules(bi, cb)
        br["coverage"] = build_coverage(bi, cb, br)
        for r in br["coverage"]["rules"].values():
            if r.get("rule_id") == "W001":
                r["status"] = "na"
        v = fix_contract.verify_fix(
            br, br, {"rule_ids": ["W001"]}, before_ir=bi, after_ir=bi,
            context_before=_ctx(cb, br), context_after=_ctx(cb, br),
        )
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertEqual(v["verdict_reason"], "target_rule_na")
        self.assertFalse(v["scope_analysis"]["target_satisfied"])

    def test_single_side_disabled_before_only(self) -> None:
        # before 关闭、after 启用（反向）→ 上下文不等 → FAIL。
        before = self.tmp / "off-before"
        shutil.copytree(SCH_PCB_MISMATCH, before)
        _disable(before, "sch_pcb_consistency")
        v = _full(before, SCH_PCB_MISMATCH, {"rule_ids": ["E005"]})
        self.assertEqual(v["verdict"], "FAIL")

    def test_real_fix_still_pass_with_unrelated_disabled(self) -> None:
        # 真修复（silk→good）+ 无关规则关闭 → 目标 W001 正常 PASS，不被无关 disabled 阻断。
        after = self.tmp / "fixed-unrelated"
        shutil.copytree(GOOD_BOARD, after)
        _disable(after, "bom_and_lcsc_part")
        # before 也需同配置以免上下文不等：用同关闭配置的 silk 副本。
        before = self.tmp / "silk-unrelated"
        shutil.copytree(SILK_OVER_PAD, before)
        _disable(before, "bom_and_lcsc_part")
        v = _full(before, after, {"rule_ids": ["W001"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertTrue(v["fix_performed"])


if __name__ == "__main__":
    unittest.main()