"""跨平台编码回归：Windows GBK 控制台下 CLI 输出必须强制 UTF-8 不崩溃。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO_ROOT / "tests" / "fixtures" / "good-board" / "project"


class CliUtf8OutputTest(unittest.TestCase):
    def _run_cli(self, extra_args: list[str]) -> subprocess.CompletedProcess[str]:
        # 模拟中文 Windows 默认环境：GBK stdio + 关闭 UTF-8 模式
        env = {**os.environ, "PYTHONIOENCODING": "gbk", "PYTHONUTF8": "0"}
        return subprocess.run(
            [sys.executable, "-m", "eprj3_doctor.cli", *extra_args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
            timeout=120,
        )

    def test_text_report_survives_gbk_console(self) -> None:
        proc = self._run_cli(["check", str(GOOD_BOARD), "--no-color"])
        self.assertEqual(proc.returncode, 0, msg=f"STDERR:\n{proc.stderr}")
        self.assertIn("通过", proc.stdout)

    def test_json_report_is_valid_utf8_under_gbk(self) -> None:
        proc = self._run_cli(["check", str(GOOD_BOARD), "--format", "json"])
        self.assertEqual(proc.returncode, 0, msg=f"STDERR:\n{proc.stderr}")
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["error"], 0)
        self.assertEqual(report["summary"]["warning"], 0)


if __name__ == "__main__":
    unittest.main()