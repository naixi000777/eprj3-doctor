"""Public Bilibili records: canonical URLs must stay synchronized with the repo materials."""
from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GUIDE_ID = "BV1qMUvzeEma"
EVIDENCE_ID = "BV1BMUvzeEus"
CLOSED_LOOP_ID = "BV1A2UjzdE5v"
JUDGES_CUT_ID = "BV1xNUXz8E4h"
V120_HIGHLIGHT_ID = "BV1xB2szjEbe"
GUIDE_URL = f"https://www.bilibili.com/video/{GUIDE_ID}/"
EVIDENCE_URL = f"https://www.bilibili.com/video/{EVIDENCE_ID}/"
CLOSED_LOOP_URL = f"https://www.bilibili.com/video/{CLOSED_LOOP_ID}/"
JUDGES_CUT_URL = f"https://www.bilibili.com/video/{JUDGES_CUT_ID}/"
V120_HIGHLIGHT_URL = f"https://www.bilibili.com/video/{V120_HIGHLIGHT_ID}/"
OSHWHUB_ARTICLE_URL = "https://oshwhub.com/article/article_dkmsyjuh"
TOPIC = "嘉立创EDA AI生态热身赛"


def _read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


class PublicVideoRecordTests(unittest.TestCase):
    def test_readme_exposes_both_public_videos_in_its_fourth_block(self) -> None:
        root = _read("README.md")
        above = root.split("## 为什么不是通用 Linter 或纯 Diff？", 1)[0]
        video_lines = [ln for ln in above.splitlines() if ln.startswith("**视频：**")]
        self.assertEqual(len(video_lines), 1)
        video_block = video_lines[0]
        self.assertIn(GUIDE_URL, video_block)
        self.assertIn(EVIDENCE_URL, video_block)
        self.assertIn(CLOSED_LOOP_URL, video_block)
        self.assertIn(JUDGES_CUT_URL, video_block)
        self.assertIn(V120_HIGHLIGHT_URL, video_block)
        self.assertIn(GUIDE_ID, video_block)
        self.assertIn(EVIDENCE_ID, video_block)
        self.assertIn(CLOSED_LOOP_ID, video_block)
        self.assertIn(JUDGES_CUT_ID, video_block)
        self.assertIn(V120_HIGHLIGHT_ID, video_block)
        self.assertEqual(video_block.count("](https://www.bilibili.com/video/"), 5)
        # Official submission rule: the exact contest topic stays literally in root README.md.
        self.assertEqual(root.rstrip().splitlines()[-1], "#" + TOPIC)
        # Detailed project guide moved under docs and still records the submitted event topic.
        details = _read("docs/README_DETAILS.md")
        self.assertIn(GUIDE_URL, details)
        self.assertIn(EVIDENCE_URL, details)
        self.assertIn(TOPIC, details)

    def test_publication_ledger_binds_each_bv_to_its_repo_master(self) -> None:
        record = _read("docs/media/发布记录.md")
        for phrase in (GUIDE_URL, EVIDENCE_URL, CLOSED_LOOP_URL, JUDGES_CUT_URL, V120_HIGHLIGHT_URL, GUIDE_ID, EVIDENCE_ID, CLOSED_LOOP_ID, JUDGES_CUT_ID, V120_HIGHLIGHT_ID, TOPIC, "HTTP 200"):
            self.assertIn(phrase, record)
        self.assertIn(f"[EPRJ3-Doctor-Usage-Guide.mp4](EPRJ3-Doctor-Usage-Guide.mp4)", record)
        self.assertIn(f"[EPRJ3-Doctor-Evidence-kimi-r05.mp4](EPRJ3-Doctor-Evidence-kimi-r05.mp4)", record)
        self.assertIn(f"[EPRJ3-Doctor-v0.4.2-Closed-Loop.mp4](EPRJ3-Doctor-v0.4.2-Closed-Loop.mp4)", record)
        self.assertIn(f"[EPRJ3-Doctor-v1.0.0-Judges-Cut.mp4](EPRJ3-Doctor-v1.0.0-Judges-Cut.mp4)", record)
        # Tracking parameters supplied by the mobile share sheet stay out of canonical records.
        self.assertNotIn("share_source", record)
        self.assertNotIn("vd_source", record)

    def test_intro_docs_and_production_reports_carry_the_right_link(self) -> None:
        pairs = (
            ("docs/media/视频简介.md", GUIDE_URL, GUIDE_ID),
            ("docs/media/EPRJ3-Doctor-Evidence-kimi-r05-视频简介.md", EVIDENCE_URL, EVIDENCE_ID),
            ("docs/media/制作报告.md", GUIDE_URL, GUIDE_ID),
            ("docs/media/EPRJ3-Doctor-Evidence-kimi-r05-制作报告.md", EVIDENCE_URL, EVIDENCE_ID),
            ("docs/media/EPRJ3-Doctor-v0.4.2-Closed-Loop-视频简介.md", CLOSED_LOOP_URL, CLOSED_LOOP_ID),
            ("docs/media/EPRJ3-Doctor-v0.4.2-Closed-Loop-制作报告.md", CLOSED_LOOP_URL, CLOSED_LOOP_ID),
            ("docs/media/EPRJ3-Doctor-v1.0.0-Judges-Cut-视频简介.md", JUDGES_CUT_URL, JUDGES_CUT_ID),
            ("docs/media/EPRJ3-Doctor-v1.0.0-Judges-Cut-制作报告.md", JUDGES_CUT_URL, JUDGES_CUT_ID),
        )
        for rel, url, bv in pairs:
            with self.subTest(doc=rel):
                text = _read(rel)
                self.assertIn(url, text)
                self.assertIn(bv, text)
                self.assertIn(TOPIC, text)
        # Each intro points at its own video and not at its sibling's BV.
        guide = _read("docs/media/视频简介.md")
        evidence = _read("docs/media/EPRJ3-Doctor-Evidence-kimi-r05-视频简介.md")
        self.assertNotIn(EVIDENCE_ID, guide)
        self.assertNotIn(GUIDE_ID, evidence)

    def test_community_article_and_share_copy_use_the_new_public_guides(self) -> None:
        for rel in ("docs/community/OSHWHUB_ARTICLE.md", "docs/community/share-copy.txt"):
            with self.subTest(doc=rel):
                text = _read(rel)
                self.assertIn(GUIDE_URL, text)
                self.assertIn(EVIDENCE_URL, text)
                self.assertIn(TOPIC, text)
                self.assertNotIn("BV1zvUbzQELu", text)
        community_readme = _read("docs/community/README.md")
        self.assertIn(GUIDE_URL, community_readme)
        self.assertIn(EVIDENCE_URL, community_readme)
        self.assertIn("B站视频已公开发布（2026-12-19）", community_readme)

    def test_oshwhub_article_url_and_markdown_links_are_clean(self) -> None:
        for rel in ("README.md", "docs/media/发布记录.md", "docs/community/README.md", "docs/community/share-copy.txt"):
            with self.subTest(doc=rel):
                text = _read(rel)
                self.assertIn(OSHWHUB_ARTICLE_URL, text)
                self.assertNotIn("jlc_vid", text)
        article = _read("docs/community/OSHWHUB_ARTICLE.md")
        self.assertIn(CLOSED_LOOP_URL, article)
        self.assertIn(JUDGES_CUT_URL, article)
        self.assertIn("https://github.com/naixi000777/eprj3-doctor", article)
        self.assertIn("https://naixi000777.github.io/eprj3-doctor/", article)
        self.assertNotIn("<https://", article)
        self.assertNotIn("jlc_vid", article)


if __name__ == "__main__":
    unittest.main()
