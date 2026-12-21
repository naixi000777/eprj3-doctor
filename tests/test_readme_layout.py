"""Landing-page contract: reviewer-first Chinese README, runnable cases, MCP config, and honest compliance summary."""
from __future__ import annotations

import hashlib
import json
import re
import struct
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SUBTITLE = "EPRJ3 Doctor · 改版验收与基线回归"
GUIDE_URL = "https://www.bilibili.com/video/BV1qMUvzeEma/"
EVIDENCE_URL = "https://www.bilibili.com/video/BV1BMUvzeEus/"
PAGES_URL = "https://naixi000777.github.io/eprj3-doctor/"
PNG_REL = "docs/assets/readme-pass-fail-pass.png"
PNG_SHA256 = "870d0b92edf502844bfa99d95c14a6de78ca1e3c04975d44203ca5f6bdeb49b0"


class ReadmeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = (REPO / "README.md").read_text(encoding="utf-8")
        cls.lines = cls.text.splitlines()
        cls.first_h2 = next(i for i, line in enumerate(cls.lines) if line.startswith("## "))
        cls.above = "\n".join(cls.lines[:cls.first_h2])

    def test_unique_subtitle_is_first_and_repeated_in_package_identity(self) -> None:
        self.assertEqual(self.lines[0], "# " + SUBTITLE)
        self.assertIn('description = "' + SUBTITLE + " — ", (REPO / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual((REPO / "packaging/PYPI_README.md").read_text(encoding="utf-8").splitlines()[0], "# " + SUBTITLE)
        self.assertEqual((REPO / "docs/README_DETAILS.md").read_text(encoding="utf-8").splitlines()[0], "# " + SUBTITLE + " — 详细说明")

    def test_above_fold_has_track_nav_pain_demo_image_and_videos(self) -> None:
        for phrase in (
            "工具生态赛道",
            PAGES_URL,
            "AI 说“已完成”，体检也没新增告警，连接器却已经偏了 1.27 mm。",
            "区别于通用规则打分的体检类工具",
            "EPRJ3 Doctor 聚焦“改版验收与基线回归”",
            "ACCEPTANCE.md",
            "docs/README_DETAILS.md",
            "python -m pip install https://github.com/naixi000777/eprj3-doctor/releases/download/v0.4.2/eprj3_doctor-0.4.2-py3-none-any.whl",
            "eprj3-doctor demo",
            "![EPRJ3 Doctor：改前 5/5 PASS，改坏 1 PASS/4 FAIL，修好后 5/5 PASS](" + PNG_REL + ")",
            GUIDE_URL,
            EVIDENCE_URL,
            "**视频：**",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.above)

    def test_comparison_graphic_is_present_and_pinned(self) -> None:
        data = (REPO / PNG_REL).read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (1600, 860))
        self.assertEqual(hashlib.sha256(data).hexdigest(), PNG_SHA256)

    def test_runnable_cases_and_core_sections_present(self) -> None:
        h2s = [line for line in self.lines if line.startswith("## ")]
        self.assertEqual(h2s, [
            "## 为什么不是通用 Linter 或纯 Diff？",
            "## 核心能力与可核验实证",
            "## 可运行测试案例与预期结果",
            "## MCP 启动",
            "## 适用范围与开源合规",
        ])
        cases = self.text.split("## 可运行测试案例与预期结果", 1)[1].split("## MCP 启动", 1)[0]
        for token in (
            "eprj3-doctor demo",
            "dup-refdes",
            "typec-breath-led",
            "routed-emc-good",
            "unrouted-typec-555/project",
            "net-connectivity.json",
            "exit 0",
            "exit 1",
        ):
            with self.subTest(token=token):
                self.assertIn(token, cases)

    def test_compliance_section_is_concise_and_honest(self) -> None:
        section = self.text.split("## 适用范围与开源合规", 1)[1]
        for fact in (
            "unsigned prerelease",
            "scripts/verify_provenance.py --all-tree",
            "unresolved=0 / violations=0 / PASS",
            "12 个明确 MIT 样例根 + 5 个原创根",
            "Apache-2.0 全文",
            "v0.2.0",
            "v0.2.1",
            "rc3",
            "不视作历史已清偿",
            "docs/legal/THIRD_PARTY_PROVENANCE.md",
            "docs/legal/THIRD_PARTY_LICENSES.md",
            "docs/KNOWN_LIMITATIONS.md",
            "THIRD_PARTY_NOTICES.md",
        ):
            with self.subTest(fact=fact):
                self.assertIn(fact, section)
        self.assertNotIn("许可风险已清零", self.text)
        self.assertEqual(self.lines[-1], "#嘉立创EDA AI生态热身赛")

    def test_mcp_startup_has_valid_host_json(self) -> None:
        section = self.text.split("## MCP 启动\n", 1)[1].split("\n## 适用范围与开源合规", 1)[0].strip()
        self.assertIn("`eprj3-doctor mcp`", section)
        self.assertIn("stdio", section)
        m = re.search(r"```json\n(.*?)\n```", section, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(json.loads(m.group(1)), {
            "mcpServers": {"eprj3-doctor": {"command": "eprj3-doctor", "args": ["mcp"]}},
        })
        self.assertIn("[docs/MCP.md](docs/MCP.md)", section)
        self.assertTrue((REPO / "docs/MCP.md").is_file())

    def test_remaining_material_lives_in_docs_with_working_relative_links(self) -> None:
        details = (REPO / "docs/README_DETAILS.md").read_text(encoding="utf-8")
        for heading in ("## 从“体检”到“声明式验收 + 基线回归”", "## 官方 CLI 真实闭环", "## AI 实质改版压力测试",
                        "## 与官方 DRC 的公开工程对照", "## 演示视频", "## 诚实边界与版本关系"):
            self.assertIn(heading, details)
        self.assertIn("MODEL_CORE_COMPATIBILITY.md", details)
        for target in re.findall(r"\]\(([^)]+)\)", self.text):
            if target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            with self.subTest(readme_link=target):
                self.assertTrue((REPO / target.split("#")[0]).exists(), target)
        doc = REPO / "docs/README_DETAILS.md"
        targets = re.findall(r"\]\(([^)]+)\)", details)
        self.assertGreaterEqual(len(targets), 50)
        for target in targets:
            if target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            with self.subTest(link=target):
                self.assertTrue((doc.parent / target.split("#")[0]).exists(), target)


if __name__ == "__main__":
    unittest.main()
