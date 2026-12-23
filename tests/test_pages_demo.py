"""GitHub Pages 零安装在线展台（site/）产物完整性与脱敏校验。"""
from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SITE = REPO / "site"
DATA = SITE / "data"


class PagesShowcaseTests(unittest.TestCase):
    def test_required_assets_and_canvas_sync(self) -> None:
        for rel in (
            "index.html",
            "showcase.css",
            "showcase.js",
            "canvas.js",
            "data/manifest.json",
            "data/case1-declarative.json",
            "data/case2-emc-e008.json",
            "data/case3-esp32-e008.json",
        ):
            self.assertTrue((SITE / rel).is_file(), rel)

        src_canvas = REPO / "src" / "eprj3_doctor" / "studio_static" / "canvas.js"
        dst_canvas = SITE / "canvas.js"
        self.assertEqual(
            hashlib.sha256(src_canvas.read_bytes()).hexdigest(),
            hashlib.sha256(dst_canvas.read_bytes()).hexdigest(),
            "site/canvas.js 必须与 studio_static/canvas.js 逐字节同步",
        )
        manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["canvas_sha256"], hashlib.sha256(dst_canvas.read_bytes()).hexdigest())
        self.assertEqual(len(manifest["cases"]), 3)

    def test_generated_case_metrics_match_real_engine(self) -> None:
        c1 = json.loads((DATA / "case1-declarative.json").read_text(encoding="utf-8"))
        stages1 = {s["id"]: s["report"]["counts"] for s in c1["stages"]}
        self.assertEqual(stages1["initial"]["pass"], 5)
        self.assertEqual(stages1["benign"]["pass"], 5)
        self.assertEqual((stages1["damaged"]["pass"], stages1["damaged"]["fail"]), (1, 4))
        self.assertEqual(stages1["restored"]["pass"], 5)

        c2 = json.loads((DATA / "case2-emc-e008.json").read_text(encoding="utf-8"))
        stages2 = {s["id"]: s for s in c2["stages"]}
        self.assertEqual(len(stages2["good"]["findings"]), 0)
        self.assertEqual(len(stages2["cut"]["findings"]), 1)
        self.assertEqual(stages2["cut"]["findings"][0]["rule_id"], "E008")
        self.assertEqual(stages2["cut"]["findings"][0]["extra"]["net_name"], "MCU_ADC0")
        self.assertEqual(stages2["cut"]["findings"][0]["extra"]["connectivity_components"], 2)

        c3 = json.loads((DATA / "case3-esp32-e008.json").read_text(encoding="utf-8"))
        self.assertEqual(c3["e008"]["evaluated_count"], 26)
        self.assertEqual(c3["e008"]["indeterminate_count"], 9)
        self.assertEqual(c3["e008"]["findings_count"], 0)

    def test_no_raw_project_files_or_local_user_paths(self) -> None:
        forbidden_suffixes = {".eprj3", ".epcb2", ".esch2", ".epan2"}
        path_re = re.compile(r"[A-Za-z]:\\+(?:Users|new|dshwork)\\+")
        for p in SITE.rglob("*"):
            if not p.is_file():
                continue
            self.assertNotIn(p.suffix.lower(), forbidden_suffixes, str(p))
            text = p.read_text(encoding="utf-8")
            self.assertIsNone(path_re.search(text), f"发现未脱敏本地路径: {p}")

    def test_mobile_responsive_layout_guards(self) -> None:
        html = (SITE / "index.html").read_text(encoding="utf-8")
        css = (SITE / "showcase.css").read_text(encoding="utf-8")
        self.assertIn("width=device-width", html)
        for token in ("[hidden]", "@media (max-width: 900px)", "aspect-ratio", "touch-action: none"):
            self.assertIn(token, css, f"site/showcase.css 缺少移动端响应式规则: {token}")


if __name__ == "__main__":
    unittest.main()
