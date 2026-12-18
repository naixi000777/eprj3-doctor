"""README opening contract: one real failure, two commands, limits collected at the end."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class ReadmeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = (REPO / "README.md").read_text(encoding="utf-8")
        cls.h2 = re.findall(r"^## (.+)$", cls.text, flags=re.MULTILINE)

    def _section(self, heading: str, next_heading: str | None = None) -> str:
        start = self.text.index("## " + heading)
        if next_heading is not None:
            end = self.text.index("## " + next_heading, start + 1)
            return self.text[start:end]
        return self.text[start:]

    def test_one_real_failure_is_the_first_section(self) -> None:
        self.assertEqual(self.h2[:2], ["先看一次真实失败", "安装并运行"])
        opening = self._section("先看一次真实失败", "安装并运行")
        for phrase in ("kimi-r05", "claim=complete", "未发现未解决风险，但实际落盘结果仍由后续检查确认。",
                       "Doctor exit 1", "MCU_ADC0", "3 个物理连通分量", "EPRJ3-Doctor-Evidence-kimi-r05.mp4"):
            self.assertIn(phrase, opening)
        # The opening tells one concrete story; the remaining rounds stay in the evidence report.
        for other_case in ("kimi-r03", "kimi-r06", "另两轮", "两块公开板", "第二个任务"):
            self.assertNotIn(other_case, opening)

    def test_install_and_run_commands_follow_immediately(self) -> None:
        section = self._section("安装并运行", "从“体检”到“声明式验收 + 基线回归”")
        self.assertEqual(section.count("```"), 2, "安装并运行节只放一个两行命令块")
        blocks = re.findall(r"```(?:sh|bash)\n(.*?)\n```", section, flags=re.DOTALL)
        self.assertEqual(len(blocks), 1)
        commands = [line.strip() for line in blocks[0].splitlines() if line.strip()]
        self.assertEqual(commands, [
            "python -m pip install https://github.com/naixi000777/eprj3-doctor/releases/download/v0.4.1/eprj3_doctor-0.4.1-py3-none-any.whl",
            "eprj3-doctor demo",
        ])
        self.assertEqual(sum(line.lstrip().startswith(("pip ", "python -m pip ", "eprj3-doctor ")) for line in commands), 2)
        self.assertLess(section.index(blocks[0]), section.index("`demo`"))

    def test_limits_are_collected_in_the_last_dedicated_section(self) -> None:
        self.assertEqual(self.h2[-1], "诚实边界与版本关系")
        boundary_at = self.text.rindex("## 诚实边界与版本关系")
        main_text, boundary = self.text[:boundary_at], self.text[boundary_at:]
        for clause in (
            "unsigned prerelease",
            "样例改版由脚本直接编辑隔离副本，不是 AI 生成",
            "`FULL` 只表示输入被完整识别",
            "完整官方 DRC/DFM、电气正确性、仿真与制造签核",
            "不宣称“零漏报”或“完全一致”",
            "有限覆盖不外推通用连通召回",
            "不合成总体准确率",
            "冷启动未验证",
            "未返回推理正文的组不补造隐藏过程",
            "模型质量备注须一并阅读",
            "旧 tag、Release 与附件保持原字节",
        ):
            with self.subTest(clause=clause):
                self.assertIn(clause, boundary)
                self.assertNotIn(clause, main_text)

        for heading in ("先看一次真实失败", "安装并运行", "从“体检”到“声明式验收 + 基线回归”",
                        "演示视频", "真实试用与反馈", "赛事、社区与许可"):
            self.assertLess(self.text.index("## " + heading), boundary_at)


if __name__ == "__main__":
    unittest.main()
