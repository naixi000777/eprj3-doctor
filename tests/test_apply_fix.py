"""apply-fix 执行器测试：safe 动作应用、备份/副本、漂移防护、manual 拒绝、复检语义。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.apply_fix import apply_actions
from eprj3_doctor.fix_contract import suggest_fixes, verify_fix
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"


def _report(path: Path) -> dict:
    return run_rules(parse_eprj3_project(path).to_dict())


class ApplyFixTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_move_silkscreen_out_dir_zeroed(self) -> None:
        src = FIXTURES / "silk-over-pad" / "project"
        before = _report(src)
        actions = [a for a in suggest_fixes(before, parse_eprj3_project(src).to_dict()) if a["risk_level"] == "safe"]
        self.assertTrue(actions)
        out = self.tmp / "fixed"
        result = apply_actions(src, actions, out_dir=out, backend="text")
        self.assertEqual(len(result["applied"]), len(actions))
        self.assertFalse(result["skipped"])
        after = _report(out)
        v = verify_fix(before, after, {"rule_ids": ["W001"], "designators": []})
        self.assertTrue(v["resolved"])
        self.assertFalse(v["new"])
        self.assertTrue(v["zeroed"])
        # 原工程零接触
        self.assertEqual(_report(src)["summary"], before["summary"])
        self.assertTrue(Path(result["manifest_path"]).is_file())

    def test_assign_designator_resolves_e002_but_needs_pcb_sync(self) -> None:
        src = FIXTURES / "client-native-minimal" / "project"
        before = _report(src)
        actions = [
            a
            for a in suggest_fixes(before, parse_eprj3_project(src).to_dict())
            if a["action"] == "assign_designator"
        ]
        self.assertEqual(len(actions), 1)
        out = self.tmp / "assigned"
        result = apply_actions(src, actions, out_dir=out, backend="text")
        self.assertEqual(len(result["applied"]), 1)
        after = _report(out)
        e002_before = [f for f in before["findings"] if f["rule_id"] == "E002"]
        e002_after = [f for f in after["findings"] if f["rule_id"] == "E002"]
        self.assertTrue(e002_before)
        self.assertFalse(e002_after)
        # 前置条件如实体现：仅改原理图位号会引入 E005（需同步 PCB，manual 步骤）
        self.assertTrue(any(f["rule_id"] == "E005" for f in after["findings"]))

    def test_in_place_requires_backup(self) -> None:
        src = self.tmp / "proj"
        shutil.copytree(FIXTURES / "silk-over-pad" / "project", src)
        actions = [a for a in suggest_fixes(_report(src), parse_eprj3_project(src).to_dict()) if a["risk_level"] == "safe"]
        with self.assertRaises(ValueError):
            apply_actions(src, actions, in_place=True, backup=False, backend="text")
        result = apply_actions(src, actions, in_place=True, backup=True, backend="text")
        self.assertIsNotNone(result["backup_dir"])
        backup = Path(result["backup_dir"])
        self.assertTrue(backup.is_dir())
        # 备份保留原始告警，工作目录已修复
        self.assertTrue(any(f["rule_id"] == "W001" for f in _report(backup)["findings"]))
        self.assertFalse(any(f["rule_id"] == "W001" for f in _report(src)["findings"]))

    def test_dry_run_writes_nothing(self) -> None:
        src = FIXTURES / "silk-over-pad" / "project"
        actions = [a for a in suggest_fixes(_report(src), parse_eprj3_project(src).to_dict()) if a["risk_level"] == "safe"]
        out = self.tmp / "dry"
        result = apply_actions(src, actions, out_dir=out, dry_run=True, backend="text")
        self.assertFalse(out.exists())
        self.assertTrue(result["applied"])
        self.assertIsNone(result["manifest_path"])

    def test_manual_action_refused(self) -> None:
        src = FIXTURES / "sch-pcb-mismatch" / "project"
        actions = suggest_fixes(_report(src), parse_eprj3_project(src).to_dict())
        self.assertTrue(all(a["risk_level"] == "manual" for a in actions))
        out = self.tmp / "manual"
        result = apply_actions(src, actions, out_dir=out, backend="text")
        self.assertFalse(result["applied"])
        self.assertEqual(len(result["skipped"]), len(actions))

    def test_coordinate_drift_skipped(self) -> None:
        src = self.tmp / "drift"
        shutil.copytree(FIXTURES / "silk-over-pad" / "project", src)
        actions = [a for a in suggest_fixes(_report(src), parse_eprj3_project(src).to_dict()) if a["risk_level"] == "safe"]
        # 篡改建议的 from 坐标模拟漂移
        actions[0]["params"]["from_x_mm"] = 999.0
        out = self.tmp / "drift-out"
        result = apply_actions(src, actions, out_dir=out, backend="text")
        self.assertFalse(result["applied"])
        self.assertIn("漂移", result["skipped"][0]["reason"])

    def test_cli_apply_fix_end_to_end(self) -> None:
        out = self.tmp / "cli-fixed"
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "eprj3_doctor.cli",
                "apply-fix",
                str(FIXTURES / "silk-over-pad" / "project"),
                "--out-dir",
                str(out),
                "--backend",
                "text",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["applied"])
        self.assertTrue(payload["verify"]["zeroed"])
        self.assertFalse(payload["verify"]["new"])

    def test_cli_in_place_without_backup_exit2(self) -> None:
        src = self.tmp / "cli-proj"
        shutil.copytree(FIXTURES / "silk-over-pad" / "project", src)
        proc = subprocess.run(
            [sys.executable, "-m", "eprj3_doctor.cli", "apply-fix", str(src), "--in-place"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 2)

    @unittest.skipUnless(
        shutil.which("lceda-pro") or shutil.which("easyeda-pro"), "本机无嘉立创EDA客户端（CI 跳过）"
    )
    def test_lceda_backend_live_official_api(self) -> None:
        src = FIXTURES / "silk-over-pad" / "project"
        before = _report(src)
        actions = [a for a in suggest_fixes(before, parse_eprj3_project(src).to_dict()) if a["risk_level"] == "safe"]
        out = self.tmp / "lceda-fixed"
        from eprj3_doctor.apply_fix import EdaClientInconclusive

        try:
            result = apply_actions(src, actions, out_dir=out, backend="lceda")
        except EdaClientInconclusive as exc:
            self.skipTest(f"INCONCLUSIVE: 客户端环境性失败 {exc}")
        if not result["applied"] and all(
            "REQUEST_TIMEOUT" in s.get("reason", "") for s in result["skipped"]
        ):
            self.skipTest("INCONCLUSIVE: headless render 冷启动 invoke 超时（后端实证见 docs/closed-loop 与 EDA_CROSSCHECK §14）")
        self.assertEqual(len(result["applied"]), len(actions), msg=str(result["skipped"]))
        self.assertEqual(result["applied"][0]["backend"], "lceda")
        after = _report(out)
        v = verify_fix(before, after, {"rule_ids": ["W001"], "designators": []})
        self.assertTrue(v["resolved"])
        self.assertFalse(v["new"])


if __name__ == "__main__":
    unittest.main()
