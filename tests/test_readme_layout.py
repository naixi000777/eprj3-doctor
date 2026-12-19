"""Landing-page contract: unique subtitle, four above-the-fold blocks, limits below, migrated details."""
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
PNG_REL = "docs/assets/readme-pass-fail-pass.png"
PNG_SHA256 = "870d0b92edf502844bfa99d95c14a6de78ca1e3c04975d44203ca5f6bdeb49b0"


class ReadmeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = (REPO / "README.md").read_text(encoding="utf-8")
        cls.lines = cls.text.splitlines()
        cls.first_h2 = next(i for i, line in enumerate(cls.lines) if line.startswith("## "))
        cls.above = [line for line in cls.lines[:cls.first_h2] if line.strip()]

    def test_unique_subtitle_is_first_and_repeated_in_package_identity(self) -> None:
        self.assertEqual(self.lines[0], "# " + SUBTITLE)
        self.assertIn('description = "' + SUBTITLE + " — ", (REPO / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual((REPO / "packaging/PYPI_README.md").read_text(encoding="utf-8").splitlines()[0], "# " + SUBTITLE)
        self.assertEqual((REPO / "docs/README_DETAILS.md").read_text(encoding="utf-8").splitlines()[0], "# " + SUBTITLE + " — 详细说明")

    def test_first_screen_has_only_four_content_blocks(self) -> None:
        # H1 is identity; following the heading there are exactly four blocks separated by blank lines.
        body = "\n".join(self.lines[1:self.first_h2])
        blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
        self.assertEqual(len(blocks), 4, blocks)
        pain, commands, image, videos = blocks

        # 1. One pain paragraph that also states the explicit category distinction.
        self.assertIn("AI 说“已完成”，体检也没新增告警，连接器却已经偏了 1.27 mm。", pain)
        self.assertIn("与以通用规则扫描给整板打分的同名体检类工具区分", pain)
        self.assertIn("EPRJ3 Doctor 的主线是“改版验收与基线回归”", pain)
        self.assertNotIn("\n", pain)
        self.assertNotIn("代表", pain)

        # 2. Exactly one install command and one run command, current verified release.
        self.assertRegex(commands, r"^```sh\n[^\n]+\n[^\n]+\n```$")
        command_lines = commands.splitlines()[1:-1]
        self.assertEqual(command_lines, [
            "python -m pip install https://github.com/naixi000777/eprj3-doctor/releases/download/v0.4.1/eprj3_doctor-0.4.1-py3-none-any.whl",
            "eprj3-doctor demo",
        ])

        # 3. Exactly one comparison graphic with descriptive alt text, no surrounding caption block.
        self.assertEqual(image, "![EPRJ3 Doctor：改前 5/5 PASS，改坏 1 PASS/4 FAIL，修好后 5/5 PASS](" + PNG_REL + ")")

        # 4. Video links only.
        self.assertIn(GUIDE_URL, videos)
        self.assertIn(EVIDENCE_URL, videos)
        self.assertTrue(videos.startswith("**视频：**"))
        self.assertNotIn("docs/", videos)

    def test_comparison_graphic_is_present_and_pinned(self) -> None:
        data = (REPO / PNG_REL).read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (1600, 860))
        self.assertEqual(hashlib.sha256(data).hexdigest(), PNG_SHA256)

    def test_compliance_section_is_below_fold_and_gives_recomputable_facts(self) -> None:
        h2s = [line for line in self.lines if line.startswith("## ")]
        self.assertEqual(h2s, ["## MCP 启动", "## 旧许可遗留：可核验的合规说明"])
        section = self.text.split("## 旧许可遗留：可核验的合规说明", 1)[1]
        for fact in (
            "easyeda/eprj3-format @ 211ebee8cb269a7c7b05950e4f9f1d443b293859",
            "11 个旧派生目录、265 个文件", "14 张未明确许可的旗舰 PNG", "这些历史风险至今未清偿",
            "evidence/license_fixture_audit.json", "12 个明确 MIT 的样例根、5 个项目原创根",
            "evidence/license_legacy_blocklist.json", "13 个无许可旧文件",
            "scripts/verify_provenance.py --all-tree", "unresolved=0 / violations=0 / PASS",
            "--release-zips", "wheel 49、sdist 141、源码 1630、Windows ZIP 1232、扩展 eext 16",
            "Apache-2.0 全文（10,882 B", "docs/legal/THIRD_PARTY_PROVENANCE.md",
            "docs/legal/THIRD_PARTY_LICENSES.md", "docs/KNOWN_LIMITATIONS.md",
        ):
            with self.subTest(fact=fact):
                self.assertIn(fact, section)

    def test_mcp_startup_is_short_below_fold_with_valid_host_json(self) -> None:
        section = self.text.split("## MCP 启动\n", 1)[1].split("\n## 旧许可遗留", 1)[0].strip()
        lines = section.splitlines()
        self.assertEqual(len(lines), 5, lines)  # command sentence + one fenced one-line JSON + docs link
        self.assertIn("`eprj3-doctor mcp`", lines[0])
        self.assertIn("stdio", lines[0])
        self.assertEqual(lines[1], "```json")
        self.assertEqual(lines[3], "```")
        payload = lines[2]
        self.assertEqual(json.loads(payload), {
            "mcpServers": {"eprj3-doctor": {"command": "eprj3-doctor", "args": ["mcp"]}},
        })
        self.assertIn("[docs/MCP.md](docs/MCP.md)", lines[4])
        self.assertTrue((REPO / "docs/MCP.md").is_file())

    def test_remaining_material_lives_in_docs_with_working_relative_links(self) -> None:
        details = (REPO / "docs/README_DETAILS.md").read_text(encoding="utf-8")
        for heading in ("## 从“体检”到“声明式验收 + 基线回归”", "## 官方 CLI 真实闭环", "## AI 实质改版压力测试",
                        "## 与官方 DRC 的公开工程对照", "## 演示视频", "## 诚实边界与版本关系"):
            self.assertIn(heading, details)
        self.assertIn("MODEL_CORE_COMPATIBILITY.md", details)
        for old_heading in ("## 先看一次真实失败", "## 官方 CLI 真实闭环", "## 诚实边界与版本关系", "## 演示视频"):
            self.assertNotIn(old_heading, self.text)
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
