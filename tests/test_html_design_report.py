"""RC3 设计测试单文件 HTML 报告测试。"""
from __future__ import annotations

import unittest
from pathlib import Path

from eprj3_doctor.html_design_report import render_design_test_html
from eprj3_doctor.project_parser import parse_eprj3_project

FIXTURE = Path(__file__).parent / "fixtures" / "good-board" / "project"


def _result(status="FAIL"):
    return {
        "overall_status": status, "exit_code": 1 if status == "FAIL" else 0,
        "coverage_status": "FULL",
        "counts": {"total": 2, "pass": 1, "fail": 1 if status == "FAIL" else 0, "inconclusive": 0, "error": 0, "skip": 0},
        "results": [
            {"id": "T001", "name": "J1 位置", "status": "FAIL" if status == "FAIL" else "PASS",
             "assertion": "position_unchanged", "target": "J1", "reason": "position_out_of_tolerance",
             "expected": {"max_displacement_mm": 0.05, "x_mm": 5.0}, "actual": {"displacement_mm": 1.2, "x_mm": 6.2},
             "location": {"file": "pcb/PCB1.epcb2", "line": 488, "x_mm": 6.2, "y_mm": 6.0, "object_id": "c1"},
             "evidence": [{"kind": "displacement_vector", "from": [5.0, 6.0], "to": [6.2, 6.0], "mm": 1.2}],
             "suggestion": "恢复连接器原始位置"},
            {"id": "T002", "name": "封装", "status": "PASS", "assertion": "footprint_unchanged",
             "target": "U1", "reason": "footprint_unchanged"},
        ],
    }


class HtmlDesignReportTest(unittest.TestCase):
    def setUp(self):
        self.ir = parse_eprj3_project(FIXTURE).to_dict()

    def test_fail_report_structure(self):
        html = render_design_test_html(_result("FAIL"), before_ir=self.ir, after_ir=self.ir)
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("FAIL", html)
        self.assertIn("position_out_of_tolerance", html)
        self.assertIn("<svg", html)
        self.assertIn('type="application/json"', html)
        self.assertIn("恢复连接器原始位置", html)
        self.assertIn("1.2", html)

    def test_no_active_script(self):
        html = render_design_test_html(_result(), before_ir=self.ir)
        # 仅允许 application/json 嵌入，不允许活动脚本
        self.assertNotIn("<script>", html)
        self.assertNotIn("src=", html)
        self.assertNotIn("http://", html.replace("http://www.w3.org", ""))

    def test_pass_report(self):
        html = render_design_test_html(_result("PASS"), before_ir=self.ir)
        self.assertIn("PASS", html)

    def test_escaping(self):
        ir = dict(self.ir)
        ir["project"] = {**self.ir.get("project", {}), "name": "<script>alert(1)</script>"}
        html = render_design_test_html(_result(), before_ir=ir)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_json_embed_parseable(self):
        import json
        import re
        html = render_design_test_html(_result(), before_ir=self.ir, spec={"schema_version": "1.0"})
        m = re.search(r'<script type="application/json" id="eprj3-result">(.*?)</script>', html, re.S)
        self.assertIsNotNone(m)
        payload = json.loads(m.group(1).replace("<\\/", "</"))
        self.assertEqual(payload["result"]["overall_status"], "FAIL")


if __name__ == "__main__":
    unittest.main()