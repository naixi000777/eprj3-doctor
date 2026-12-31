"""ACCEPTANCE is the current reviewer-facing target table, not the old release ledger."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ARCHIVE_REL = "docs/history/ACCEPTANCE_v0.4.1_release_ledger.md"


def _read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def _cells(line: str) -> list[str]:
    values = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return values


class AcceptanceReviewTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = _read("ACCEPTANCE.md")
        cls.lines = cls.text.splitlines()
        cls.goal_rows = {}
        for line in cls.lines:
            if line.startswith("| G0"):
                cells = _cells(line)
                cls.goal_rows[cells[0]] = cells

    def test_title_and_exact_review_column_order(self) -> None:
        self.assertEqual(self.lines[0], "# EPRJ3 Doctor · 改版验收与基线回归 — 目标验收表")
        self.assertIn("当前受验版本：v1.2.0", self.text)
        self.assertIn("立项目标", self.text)
        header = "| # | 立项目标（完成情况） | 对应证据文件链接 | 复现命令（仓库根目录） | 预期输出 |"
        self.assertIn(header, self.lines)
        self.assertIn("AI 评审", self.text)
        self.assertIn("统一核验", self.text)

    def test_each_project_goal_has_evidence_command_and_expected_output(self) -> None:
        self.assertEqual(list(self.goal_rows), [f"G{i:02d}" for i in range(1, 10)])
        for gid, cells in self.goal_rows.items():
            with self.subTest(goal=gid):
                self.assertEqual(len(cells), 5, cells)  # goal, evidence, command, expected (ID stripped count)
                # _cells strips outer pipes: [#, 目标, 证据, 命令, 输出]
                _, goal, evidence, command, expected = cells
                self.assertIn("[x]", goal)
                self.assertRegex(evidence, r"\[[^\]]+\]\([^)]+\)")
                self.assertIn("`", command)
                self.assertGreaterEqual(len(expected), 30)

    def test_goal_rows_bind_the_claimed_reproducible_outputs(self) -> None:
        requirements = {
            "G01": ("python scripts/demo_declarative.py", "PASS 5/5 exit0", "1 PASS / 4 FAIL"),
            "G02": ("dup-refdes", "typec-breath-led", "gate-main.json", "exit1", "exit0"),
            "G03": ("tests.test_physical_connectivity", "test_physical_connectivity_polygon_slot", "29/29", "3 轮 3 断路", "3 轮 9 断路", "oracle 9/9"),
            "G04": ("tests.test_official_cli_loop_evidence", "Ran 6 tests", "20,559 B", "7,013 B", "7,805 B"),
            "G05": ("tests.test_ai_redesign_benchmark", "Ran 13 tests", "4/6", "8/10", "0/20"),
            "G06": ("run_compat.py evaluate", "core_pass=True", "core_compatibility_pass=10", "5/5 PASS"),
            "G07": ("eprj3-doctor mcp", "tests.test_mcp tests.test_mcp_design", "Ran 24 tests", "13 个工具"),
            "G08": ("eprj3_doctor-1.2.0-py3-none-any.whl", "eprj3-doctor 1.2.0", "verify.py --offline", "failed=0"),
            "G09": ("verify_provenance.py --all-tree", "violations=0", "11 个旧派生目录、265 个文件", "未清偿"),
        }
        for gid, phrases in requirements.items():
            row = " | ".join(self.goal_rows[gid])
            for phrase in phrases:
                with self.subTest(goal=gid, phrase=phrase):
                    self.assertIn(phrase, row)

    def test_hard_submission_checks_cover_official_requirements(self) -> None:
        hard = [line for line in self.lines if line.startswith("| ") and line.count("|") == 5]
        rows = "\n".join(hard)
        for requirement in (
            "GitHub 公开仓库", "真实连续开发记录", "中文 README + 目标验收表",
            "≥3 个可运行测试案例", "项目演示视频", "使用场景", "异常处理", "统一参赛话题",
            "模型接入与兼容性", "同一作品版本", "只计实测通过", "10/10", "原创、真实、不虚构",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, rows)
        self.assertTrue(hard)
        for line in hard:
            self.assertEqual(len(_cells(line)), 4, line)

    def test_all_relative_evidence_links_resolve_and_old_ledger_is_preserved(self) -> None:
        targets = re.findall(r"\]\(([^)]+)\)", self.text)
        self.assertGreaterEqual(len(targets), 35)
        for target in targets:
            if target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            with self.subTest(link=target):
                self.assertTrue((REPO / target.split("#")[0]).exists(), target)
        self.assertIn(f"[ACCEPTANCE_v0.4.1_release_ledger.md]({ARCHIVE_REL})", self.text)
        archive = _read(ARCHIVE_REL)
        self.assertTrue(archive.startswith("# EPRJ3 Doctor Studio v0.3.1 验收台账"))
        for historical in ("488314676", "195c3e71d78beb4da6fa97fec1ca13faeb3469a1", "487905954"):
            self.assertIn(historical, archive)
        # Root ACCEPTANCE is the concise target table now, not a pile of prior release narratives.
        self.assertNotIn("## A. v0.3.1 最终验收台账", self.text)
        self.assertLess(len(self.text), len(archive))


if __name__ == "__main__":
    unittest.main()
