"""RC2 冻结前收尾一：验收辅助字段语义一致性回归。

区分三个概念：修复发生(fix_performed) / 目标满足(target_satisfied) / 整体验收通过(verdict)。
- 仅关规则/换Profile 使告警消失 → 不得声明完成修复（fix_performed=false），上下文不一致 target_satisfied=false。
- 删器件使告警消失 → 不得冒充合法修复（fix_performed=false，target_satisfied=false）。
- 合法修复同时引入无关风险 → 保留真实变化（fix_performed=true、resolved 保留），verdict=FAIL，不粗暴置「从未修改」。
- 保留 resolved 等原始差异事实。
覆盖：关规则/删器件/换Profile/正常修复/健康无操作/部分修复/修复同时引入风险。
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


def _ctx(cfg, report):
    cov = report.get("coverage") or {}
    return {
        "config_sha256": hashlib.sha256(json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        "enabled_rules": sorted(k for k, v in cfg.get("rules", {}).items() if isinstance(v, dict) and v.get("enabled", True)),
        "coverage_status": cov.get("coverage_status"),
    }


def _full(before: Path, after: Path, scope=None, pb=None, pa=None):
    bp, ap = parse_eprj3_project(before), parse_eprj3_project(after)
    bi, ai = bp.to_dict(), ap.to_dict()
    cb = load_rules_config(profile=pb, project_dir=bp.project_dir)
    ca = load_rules_config(profile=pa, project_dir=ap.project_dir)
    br, ar = run_rules(bi, cb), run_rules(ai, ca)
    br["coverage"] = build_coverage(bi, cb, br)
    ar["coverage"] = build_coverage(ai, ca, ar)
    return fix_contract.verify_fix(br, ar, scope, before_ir=bi, after_ir=ai,
                                   context_before=_ctx(cb, br), context_after=_ctx(ca, ar))


def _delete(project: Path, rel: str, cid: str) -> None:
    p = project / rel
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    p.write_text("".join(l for l in lines if not (f'"id":"{cid}"' in l and '"type":"COMPONENT"' in l)), encoding="utf-8")


def _swap_nets(project: Path) -> None:
    p = project / "pcb" / "PCB1.epcb2"
    t = p.read_text(encoding="utf-8")
    a = '"id":"[\\"PAD_NET\\",\\"1de0f43175bc7d3e\\",\\"2\\",\\"e14\\"]"}||{"partitionId":"","padNet":"GND"'
    b = '"id":"[\\"PAD_NET\\",\\"1de0f43175bc7d3e\\",\\"1\\",\\"e15\\"]"}||{"partitionId":"","padNet":"TIM_RC"'
    assert a in t and b in t, "PAD_NET 定位失败"
    t = t.replace(a, "@@T@@").replace(b, b.replace('"padNet":"TIM_RC"', '"padNet":"GND"')).replace("@@T@@", a.replace('"padNet":"GND"', '"padNet":"TIM_RC"'))
    p.write_text(t, encoding="utf-8")


def _two_bad_silk_board(dest: Path) -> dict[str, Any]:
    shutil.copytree(GOOD_BOARD, dest)
    ir = parse_eprj3_project(dest).to_dict()
    pads = {p["id"]: p for p in ir["pcb"]["pads"]}
    p1 = pads["1de0f43175bc7d3e:e15"]
    p2 = pads["699b6f3504f08517:e7"]

    def silk(sid, x, y, text):
        return ('{"type":"STRING","ticket":9990,"id":"%s"}||'
                '{"partitionId":"","groupId":0,"locked":false,"zIndex":1,"layerId":3,'
                '"x":%s,"y":%s,"text":"%s","fontFamily":"default","fontSize":45,'
                '"strokeWidth":6,"bold":0,"italic":0,"origin":"LEFT_BOTTOM","angle":0}|\n'
                % (sid, x / 0.0254, y / 0.0254, text))

    p = dest / "pcb" / "PCB1.epcb2"
    t = p.read_text(encoding="utf-8")
    if not t.endswith("\n"):
        t += "\n"
    t += silk("bad_silk_1", p1["center_x_mm"], p1["center_y_mm"], "BAD1")
    t += silk("bad_silk_2", p2["center_x_mm"], p2["center_y_mm"], "BAD2")
    p.write_text(t, encoding="utf-8")
    return parse_eprj3_project(dest).to_dict()


class FixSemanticsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_disable_rule_not_fix(self):
        # 关规则：before 原始 E005 启用，after 关闭 → FAIL/context_mismatch，但不得声明修复。
        after = self.tmp / "off"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        (after / ".eprj3doctor.json").write_text(json.dumps({"rules": {"sch_pcb_consistency": {"enabled": False}}}), encoding="utf-8")
        v = _full(SCH_PCB_MISMATCH, after, {"rule_ids": ["E005"]})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "context_mismatch")
        self.assertFalse(v["fix_performed"])           # 关规则刷零 ≠ 修复
        self.assertFalse(v["scope_analysis"]["target_satisfied"])  # 上下文不一致不得 true
        self.assertGreater(len(v["resolved"]), 0)       # 保留原始差异事实

    def test_delete_component_not_fix(self):
        after = self.tmp / "del"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        _delete(after, "sch/Schematic1/P1.esch2", SCH_C3_ID)
        _delete(after, "pcb/PCB1.epcb2", PCB_C99_ID)
        v = _full(SCH_PCB_MISMATCH, after, None)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(v["zeroed"])
        self.assertFalse(v["fix_performed"])           # 删器件刷零 ≠ 合法修复
        self.assertFalse(v["scope_analysis"]["target_satisfied"])
        self.assertGreater(len(v["resolved"]), 0)       # 保留 resolved 事实
        self.assertTrue(v["deleted_objects"])

    def test_profile_change_not_fix(self):
        # 换 Profile：配置上下文不一致 → target_satisfied 不得 true，fix_performed false。
        v = _full(SCH_PCB_MISMATCH, SCH_PCB_MISMATCH, {"rule_ids": ["E005"]}, pb="jlcpcb-standard", pa="jlcpcb-precision")
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIs(v["verification_context_equal"], False)
        self.assertIn(v["verdict_reason"], ("context_mismatch", "new_findings", "coverage_regression"))
        self.assertFalse(v["scope_analysis"]["target_satisfied"])
        self.assertFalse(v["fix_performed"])

    def test_normal_fix(self):
        ir = parse_eprj3_project(SILK_OVER_PAD).to_dict()
        rep = run_rules(ir)
        actions = [a for a in fix_contract.suggest_fixes(rep, ir) if a["risk_level"] == "safe"]
        out = self.tmp / "fixed"
        apply_actions(SILK_OVER_PAD, actions, out_dir=out, backend="text")
        v = _full(SILK_OVER_PAD, out, {"rule_ids": ["W001"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertTrue(v["fix_performed"])
        self.assertTrue(v["scope_analysis"]["target_satisfied"])
        self.assertGreater(len(v["resolved"]), 0)

    def test_healthy_no_op(self):
        v = _full(GOOD_BOARD, GOOD_BOARD, {"rule_ids": ["W001"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertTrue(v["no_op"])
        self.assertFalse(v["fix_performed"])           # 无操作 ≠ 修复
        self.assertTrue(v["scope_analysis"]["target_satisfied"])  # 目标原本无违规，健康态满足

    def test_partial_fix(self):
        src = self.tmp / "two"
        bir = _two_bad_silk_board(src)
        brep = run_rules(bir)
        actions = [a for a in fix_contract.suggest_fixes(brep, bir) if a["risk_level"] == "safe" and a["params"]["object_id"] == "bad_silk_1"]
        out = self.tmp / "fixed1"
        apply_actions(src, actions, out_dir=out, backend="text")
        v = _full(src, out, None)
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        self.assertTrue(v["fix_performed"])
        self.assertEqual(len(v["resolved"]), 1)
        self.assertEqual(len(v["remaining"]), 1)

    def test_fix_with_unrelated_risk_preserves_real_change(self):
        # 合法修复（移丝印）+ 无关风险（换网）→ fix_performed=true（真修复发生），verdict=FAIL，保留 resolved。
        ir = parse_eprj3_project(SILK_OVER_PAD).to_dict()
        rep = run_rules(ir)
        actions = [a for a in fix_contract.suggest_fixes(rep, ir) if a["risk_level"] == "safe"]
        out = self.tmp / "fix-risk"
        apply_actions(SILK_OVER_PAD, actions, out_dir=out, backend="text")
        _swap_nets(out)
        v = _full(SILK_OVER_PAD, out, {"rule_ids": ["W001"]})
        self.assertEqual(v["verdict"], "FAIL")          # 整体 FAIL（无关风险）
        self.assertTrue(v["fix_performed"])             # 但真修复确实发生，不粗暴置 false
        self.assertGreater(len(v["resolved"]), 0)       # 保留真实变化
        self.assertTrue(v["unexpected_changes"])
        self.assertFalse(v["net_topology_equal"])


if __name__ == "__main__":
    unittest.main()
