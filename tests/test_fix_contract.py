"""fix_contract「查 → 改 → 验」契约测试：确定性建议、真实应用偏移、复检归零与新错误检测。"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"
GOOD_BOARD = FIXTURES / "good-board" / "project"
SCH_PCB_MISMATCH = FIXTURES / "sch-pcb-mismatch" / "project"
CLIENT_NATIVE = FIXTURES / "client-native-minimal" / "project"

# 与 test_rules.py thin_vcc_line 模板一致：5mil=0.127mm < VCC 要求 0.30mm → E004。
THIN_VCC_LINE = (
    '{"type":"LINE","ticket":9998,"id":"bad_thin_vcc"}||'
    '{"partitionId":"","groupId":0,"netName":"VCC","layerId":1,'
    '"startX":300,"startY":300,"endX":500,"endY":300,"width":5,'
    '"locked":false,"zIndex":-1}|\n'
)


def _ir_and_report(project: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    ir = parse_eprj3_project(project).to_dict()
    return ir, run_rules(ir)


def _apply_silk_move(project: Path, ir: dict[str, Any], action: dict[str, Any]) -> None:
    """把 move_silkscreen 建议真正应用到工程副本：改 STRING/ATTR 的 x/y（mil=mm/0.0254）。"""
    params = action["params"]
    silk = next(s for s in ir["pcb"]["silkscreens"] if s["id"] == params["object_id"])
    target_file = project / silk["file"]
    lines = target_file.read_text(encoding="utf-8").splitlines(keepends=True)
    idx = silk["line"] - 1
    assert f'"id":"{silk["id"]}"' in lines[idx], "丝印定位行与 IR 不符"
    new_x = round(silk["x_mil"] + params["dx_mm"] / 0.0254, 4)
    new_y = round(silk["y_mil"] + params["dy_mm"] / 0.0254, 4)
    lines[idx] = re.sub(
        r'"x":-?\d+(?:\.\d+)?,"y":-?\d+(?:\.\d+)?',
        f'"x":{new_x},"y":{new_y}',
        lines[idx],
        count=1,
    )
    target_file.write_text("".join(lines), encoding="utf-8")


def _append_line_record(project: Path, rel: str, record: str) -> None:
    """向源码文件追加一条完整 LINE 记录；先补齐末尾换行，避免与悬空尾记录粘连。"""
    target = project / rel
    text = target.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    target.write_text(text + record, encoding="utf-8")


class FixContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_01_silk_over_pad_suggests_safe_move(self) -> None:
        ir, report = _ir_and_report(SILK_OVER_PAD)
        actions = fix_contract.suggest_fixes(report, ir)
        moves = [a for a in actions if a["action"] == "move_silkscreen"]
        self.assertEqual(len(moves), 1)
        move = moves[0]
        self.assertEqual(move["rule_id"], "W001")
        self.assertEqual(move["risk_level"], "safe")
        self.assertEqual(move["target"]["file"], "pcb/PCB1.epcb2")
        self.assertEqual(move["target"]["designator"], "C1")
        params = move["params"]
        self.assertEqual(params["object_id"], "1de0f43175bc7d3ee18")
        self.assertIsInstance(params["dx_mm"], (int, float))
        self.assertIsInstance(params["dy_mm"], (int, float))
        # MIT 派生板的 C1 丝印位于焊盘正下方，安全动作只沿 Y 方向平移。
        self.assertTrue(params["dx_mm"] != 0 or params["dy_mm"] != 0)
        self.assertEqual(move["verify_hint"], {"rule_id": "W001", "designator": "C1"})
        # 纯确定性：同样输入两次调用结果完全一致。
        again = fix_contract.suggest_fixes(report, ir)
        self.assertEqual(json.dumps(actions, sort_keys=True), json.dumps(again, sort_keys=True))

    def test_02_apply_move_then_verify_resolved(self) -> None:
        ir, before = _ir_and_report(SILK_OVER_PAD)
        action = next(a for a in fix_contract.suggest_fixes(before, ir) if a["action"] == "move_silkscreen")
        fixed = self.tmp_dir / "silk-fixed"
        shutil.copytree(SILK_OVER_PAD, fixed)
        _apply_silk_move(fixed, ir, action)
        _, after = _ir_and_report(fixed)
        result = fix_contract.verify_fix(before, after, None)
        self.assertTrue(any(f["rule_id"] == "W001" for f in result["resolved"]))
        self.assertEqual(result["remaining"], [])
        self.assertEqual(result["new"], [])
        self.assertTrue(result["zeroed"])
        self.assertTrue(result["scoped_zeroed"])
        self.assertEqual(result["after_summary"]["warning"], 0)
        # 新字段：缺 IR 直调 → findings_only，归零且无 remaining → PASS。
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["completeness"], "findings_only")
        self.assertIsNone(result["net_topology_equal"])
        self.assertEqual(result["unexpected_changes"], [])

    def test_03_sch_pcb_mismatch_e005_all_manual(self) -> None:
        ir, report = _ir_and_report(SCH_PCB_MISMATCH)
        actions = fix_contract.suggest_fixes(report, ir)
        e005 = [a for a in actions if a["rule_id"] == "E005"]
        self.assertEqual(len(e005), 2)
        for action in e005:
            self.assertEqual(action["risk_level"], "manual")
            self.assertEqual(action["action"], "sync_sch_pcb")
            self.assertTrue(action["params"]["guidance"])
            self.assertIn(action["params"]["scope"], ("missing_in_pcb", "extra_in_pcb"))
            # manual 动作不臆造具体数值参数。
            self.assertNotIn("dx_mm", action["params"])
            self.assertNotIn("width_mm", action["params"])
            self.assertNotIn("suggested_designator", action["params"])

    def test_04_client_native_e002_assign_designator_no_conflict(self) -> None:
        ir, report = _ir_and_report(CLIENT_NATIVE)
        actions = fix_contract.suggest_fixes(report, ir)
        e002 = [a for a in actions if a["rule_id"] == "E002"]
        self.assertEqual(len(e002), 1)
        action = e002[0]
        self.assertEqual(action["action"], "assign_designator")
        self.assertEqual(action["risk_level"], "safe")
        suggested = action["params"]["suggested_designator"]
        self.assertRegex(suggested, r"^[A-Z]+\d+$")
        self.assertEqual(action["params"]["component_id"], "1f43909cc2d0e6f7")
        existing = {
            c["designator"].strip()
            for c in ir["schematics"]["components"] + ir["pcb"]["components"]
            if isinstance(c.get("designator"), str) and c["designator"].strip()
        }
        self.assertNotIn(suggested, existing)
        self.assertIn("同步 PCB", action["precondition"])
        # 其余 finding（E001×4、W003）全部 manual。
        others = [a for a in actions if a["rule_id"] != "E002"]
        self.assertEqual(len(others), 5)
        self.assertTrue(all(a["risk_level"] == "manual" for a in others))

    def test_05_verify_detects_new_e004(self) -> None:
        _, before = _ir_and_report(GOOD_BOARD)
        bad = self.tmp_dir / "thin-vcc"
        shutil.copytree(GOOD_BOARD, bad)
        _append_line_record(bad, "pcb/PCB1.epcb2", THIN_VCC_LINE)
        _, after = _ir_and_report(bad)
        result = fix_contract.verify_fix(before, after, None)
        self.assertEqual(result["resolved"], [])
        self.assertEqual(result["remaining"], [])
        self.assertTrue(any(f["rule_id"] == "E004" for f in result["new"]))
        new_e004 = next(f for f in result["new"] if f["rule_id"] == "E004")
        self.assertEqual(new_e004["location"]["net_name"], "VCC")
        self.assertFalse(result["zeroed"])
        self.assertFalse(result["scoped_zeroed"])
        # 新引入 finding → verdict FAIL（即便缺 IR 也基于 findings 判 FAIL）。
        self.assertEqual(result["verdict"], "FAIL")

    def test_06_good_board_suggests_nothing(self) -> None:
        ir, report = _ir_and_report(GOOD_BOARD)
        self.assertEqual(fix_contract.suggest_fixes(report, ir), [])

    def test_07_verify_remaining_and_scope_semantics(self) -> None:
        _, report = _ir_and_report(SILK_OVER_PAD)
        # 未修复：remaining 保留，resolved/new 为空。
        result = fix_contract.verify_fix(report, report, None)
        self.assertEqual(len(result["remaining"]), 1)
        self.assertEqual(result["resolved"], [])
        self.assertEqual(result["new"], [])
        self.assertFalse(result["zeroed"])
        self.assertEqual(result["verdict"], "PASS_WITH_REMAINING")
        # scope 命中 W001 / C1：未归零；scope 只看 E004：视为归零。
        self.assertFalse(fix_contract.verify_fix(report, report, {"rule_ids": ["W001"]})["scoped_zeroed"])
        self.assertFalse(fix_contract.verify_fix(report, report, {"designators": ["C1"]})["scoped_zeroed"])
        self.assertTrue(fix_contract.verify_fix(report, report, {"rule_ids": ["E004"]})["scoped_zeroed"])
        # 空 scope 等价于全局判定。
        self.assertFalse(fix_contract.verify_fix(report, report, {})["scoped_zeroed"])
        # 声称修复范围（W001）内未归零 → FAIL；范围外（E004）归零 → 非 FAIL。
        self.assertEqual(fix_contract.verify_fix(report, report, {"rule_ids": ["W001"]})["verdict"], "FAIL")
        self.assertNotEqual(fix_contract.verify_fix(report, report, {"rule_ids": ["E004"]})["verdict"], "FAIL")

    def test_08_e004_suggest_set_track_width(self) -> None:
        bad = self.tmp_dir / "thin-vcc-suggest"
        shutil.copytree(GOOD_BOARD, bad)
        _append_line_record(bad, "pcb/PCB1.epcb2", THIN_VCC_LINE)
        ir, report = _ir_and_report(bad)
        actions = fix_contract.suggest_fixes(report, ir)
        e004 = [a for a in actions if a["rule_id"] == "E004"]
        self.assertEqual(len(e004), 1)
        action = e004[0]
        self.assertEqual(action["action"], "set_track_width")
        self.assertEqual(action["risk_level"], "safe")
        self.assertEqual(action["params"]["track_id"], "bad_thin_vcc")
        self.assertAlmostEqual(action["params"]["width_mm"], 0.30, places=6)

    def test_09_unknown_rule_fallback_review_finding(self) -> None:
        # 构造含假 rule_id（模拟并行新增的 E006/W004 等）的 report：必须兜底为 manual 通用动作。
        ir, _ = _ir_and_report(GOOD_BOARD)
        fake_finding = {
            "rule_id": "E006",
            "rule_key": "min_electrical_clearance",
            "rule_name": "最小电气间距",
            "severity": "error",
            "message": "假想规则：走线间距 0.09mm 小于要求 0.15mm",
            "location": {
                "designator": None,
                "net_name": "VCC",
                "x_mm": 7.62,
                "y_mm": 7.62,
                "file": "pcb/PCB1.epcb2",
                "line": 42,
            },
            "extra": {"object_id": "fake_track_1"},
        }
        report = {
            "summary": {"total_findings": 1, "error": 1, "warning": 0, "info": 0, "by_rule": {}, "passed": False},
            "findings": [fake_finding],
        }
        actions = fix_contract.suggest_fixes(report, ir)
        self.assertEqual(len(actions), 1)
        action = actions[0]
        self.assertEqual(action["action"], "review_finding")
        self.assertEqual(action["risk_level"], "manual")
        self.assertEqual(action["rule_id"], "E006")
        self.assertEqual(action["target"]["object_id"], "fake_track_1")
        self.assertTrue(action["params"]["guidance"])
        self.assertEqual(action["params"]["message"], fake_finding["message"])
        self.assertEqual(action["params"]["location"]["file"], "pcb/PCB1.epcb2")
        self.assertEqual(action["verify_hint"], {"rule_id": "E006", "designator": None})
        # verify_fix 身份键对新规则同样适用：假 finding 在 after 侧消失 → resolved。
        _, good = _ir_and_report(GOOD_BOARD)
        result = fix_contract.verify_fix(report, good, None)
        self.assertEqual([f["rule_id"] for f in result["resolved"]], ["E006"])
        self.assertEqual(result["new"], [])
        self.assertTrue(result["zeroed"])
        self.assertEqual(result["verdict"], "PASS")

    def test_10_finding_fid_stable_across_line_drift(self) -> None:
        # fid 不含行号与中文 message：仅行号不同的同身份 finding 必须同 fid。
        ir, report = _ir_and_report(SILK_OVER_PAD)
        finding = report["findings"][0]
        drifted = json.loads(json.dumps(finding))
        drifted["location"]["line"] = finding["location"]["line"] + 100
        drifted["message"] = "完全不同的中文描述文本"
        self.assertEqual(fix_contract.finding_fid(finding), fix_contract.finding_fid(drifted))
        # fid 结构：rule_id:subtype:object_identity，subtype 取 extra.issue。
        fid = fix_contract.finding_fid(finding)
        self.assertTrue(fid.startswith("W001:silk_on_pad:"))
        self.assertNotIn(str(finding["location"]["line"]), fid)
        # 行号漂移后 remaining 判定不变（before=after 仅行号漂移）。
        drifted_report = json.loads(json.dumps(report))
        drifted_report["findings"][0]["location"]["line"] += 100
        result = fix_contract.verify_fix(report, drifted_report, None)
        self.assertEqual(len(result["remaining"]), 1)
        self.assertEqual(result["resolved"], [])
        self.assertEqual(result["new"], [])


if __name__ == "__main__":
    unittest.main()
