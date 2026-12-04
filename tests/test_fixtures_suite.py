"""阶段 3 测试集：批量执行 tests/fixtures 下 4 个可运行对照案例。"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
CASES = ("good-board", "floating-net", "dup-refdes", "silk-over-pad")


class FixtureSuiteTest(unittest.TestCase):
    def test_all_four_fixture_cases_match_expected(self) -> None:
        for case_name in CASES:
            with self.subTest(case=case_name):
                run_py = FIXTURES_DIR / case_name / "run.py"
                self.assertTrue(run_py.is_file(), f"缺少脚本: {run_py}")
                proc = subprocess.run(
                    [sys.executable, str(run_py)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    msg=f"{case_name} 失败:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
                )


if __name__ == "__main__":
    unittest.main()
