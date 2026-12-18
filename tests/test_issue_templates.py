"""Public feedback forms: stdlib-only structural checks for GitHub issue templates."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / ".github" / "ISSUE_TEMPLATE"
ALLOWED_TYPES = {"markdown", "input", "textarea", "dropdown", "checkboxes"}


class IssueTemplateTests(unittest.TestCase):
    def test_three_public_feedback_entrypoints_are_present_and_valid(self) -> None:
        expected = {
            "acceptance_feedback.yml": ("acceptance-feedback", {"version", "stage", "intent", "observed", "expectation", "sharing"}),
            "rule_feedback.yml": ("rule-feedback", {"version", "kind", "rule", "expect", "actual", "consent"}),
            "compat_test.yml": ("compat-test", {"url", "type", "focus", "terms"}),
        }
        for filename, (label, required_ids) in expected.items():
            with self.subTest(template=filename):
                text = (TEMPLATES / filename).read_text(encoding="utf-8")
                self.assertNotIn("\t", text)
                for key in ("name:", "description:", "title:", "labels:", "body:"):
                    self.assertRegex(text, rf"(?m)^{re.escape(key)}")
                self.assertIn(f'labels: ["{label}"]', text)
                # Simple structural assertions keep this test stdlib-only; YAML syntax is also
                # checked in release review with a full parser. Every item here is deliberately
                # flat (type + attributes + validations), as required by GitHub issue forms.
                types = re.findall(r"(?m)^  - type: ([a-z]+)$", text)
                ids = re.findall(r"(?m)^    id: ([a-z_]+)$", text)
                self.assertTrue(types)
                self.assertTrue(set(types) <= ALLOWED_TYPES, types)
                self.assertEqual(len(ids), len(set(ids)), ids)
                self.assertTrue(required_ids <= set(ids), (filename, required_ids - set(ids)))
                self.assertIn("    attributes:", text)
                self.assertIn("      label:", text)

    def test_feedback_guidance_is_positioned_around_real_intent_and_privacy(self) -> None:
        acceptance = (TEMPLATES / "acceptance_feedback.yml").read_text(encoding="utf-8")
        for phrase in ("真实使用中的具体卡点", "设计意图", "INCONCLUSIVE", "脱敏", "公开范围"):
            self.assertIn(phrase, acceptance)
        self.assertIn("required: false", acceptance)
        rule = (TEMPLATES / "rule_feedback.yml").read_text(encoding="utf-8")
        for phrase in ("声明式断言误判", "基线/回归不一致", "官方 DRC", "脱敏", "required: false"):
            self.assertIn(phrase, rule)
        self.assertNotIn("比十条宣传更有价值", rule)  # replaced with a concrete user-feedback request
        compat = (TEMPLATES / "compat_test.yml").read_text(encoding="utf-8")
        self.assertNotIn("限额免费体检", compat)
        for phrase in ("声明式验收", "独立副本", "脱敏", "授权", "不追求笼统的“体检分数”"):
            self.assertIn(phrase, compat)


if __name__ == "__main__":
    unittest.main()
