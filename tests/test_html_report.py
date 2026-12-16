"""单文件 HTML 工程差异报告测试（RC2 P1-4）。

覆盖评审要求：
① 四态 verdict 徽章各自出现（不同颜色样式类）；
② 注入转义：<script>alert(1)</script> 与 " ' & 全量 html.escape，绝不出现裸脚本；
③ 无外部 http(s) 资源引用（无 CDN）；
④ 删除器件 / 新增风险 / 网络变化区块在 FAIL 样例出现；
⑤ 中文标题 / 覆盖边界说明存在；
⑥ 单文件自包含（无 <link rel=stylesheet href=http> / <script src=http>）。
另覆盖：SVG 可选简图与未覆盖几何声明、file:line 定位、空结果稳健性、原始 JSON 转义。
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.html_report import render_diff_html
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"
GOOD_BOARD = FIXTURES / "good-board" / "project"
SCH_PCB_MISMATCH = FIXTURES / "sch-pcb-mismatch" / "project"

# sch-pcb-mismatch 中 C3（原理图侧）与 C99（PCB 侧）的 COMPONENT id。
SCH_C3_ID = "878b7700aa00b06f"
PCB_C99_ID = "28ce0dbf19655c97"

# 注入载荷：脚本 + 引号 + & + 事件属性，全部必须被转义为文本。
PAYLOAD = '<script>alert(1)</script> " \' & <img src=x onerror=alert(2)>'


def _context(cfg: dict[str, Any], report: dict[str, Any], profile: str | None = None) -> dict[str, Any]:
    cov = report.get("coverage") or {}
    return {
        "config_sha256": hashlib.sha256(
            json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
        "enabled_rules": sorted(
            k for k, v in cfg.get("rules", {}).items() if isinstance(v, dict) and v.get("enabled", True)
        ),
        "profile": profile,
        "coverage_status": cov.get("coverage_status"),
        "rules_executed": cov.get("rules_executed"),
        "documents_parsed": cov.get("documents_parsed"),
    }


def _verify_full(
    before_path: Path,
    after_path: Path,
    scope: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """复刻 MCP verify_fix 完整路径：两侧 parse + run_rules + coverage + 上下文。"""
    before_parsed = parse_eprj3_project(before_path)
    after_parsed = parse_eprj3_project(after_path)
    before_ir = before_parsed.to_dict()
    after_ir = after_parsed.to_dict()
    cfg_b = load_rules_config(project_dir=before_parsed.project_dir)
    cfg_a = load_rules_config(project_dir=after_parsed.project_dir)
    before_report = run_rules(before_ir, cfg_b)
    after_report = run_rules(after_ir, cfg_a)
    before_report["coverage"] = build_coverage(before_ir, cfg_b, before_report)
    after_report["coverage"] = build_coverage(after_ir, cfg_a, after_report)
    return fix_contract.verify_fix(
        before_report,
        after_report,
        scope,
        before_ir=before_ir,
        after_ir=after_ir,
        context_before=_context(cfg_b, before_report),
        context_after=_context(cfg_a, after_report),
    )


def _delete_component_lines(project: Path, rel: str, comp_id: str) -> None:
    """删除指定文件中某 id 的 COMPONENT 记录行（模拟删器件假修复）。"""
    p = project / rel
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [l for l in lines if not (f'"id":"{comp_id}"' in l and '"type":"COMPONENT"' in l)]
    p.write_text("".join(kept), encoding="utf-8")


def _synthetic(verdict: str) -> dict[str, Any]:
    """最小但字段齐全的合成 verify_fix 结果（隔离渲染器，不依赖 fixture）。"""
    reasons = {
        "PASS": "resolved_clean",
        "PASS_WITH_REMAINING": "remaining_findings",
        "FAIL": "unexpected_changes",
        "INCONCLUSIVE": "coverage_minimal",
    }
    finding = {
        "rule_id": "W001",
        "rule_name": "丝印压焊盘",
        "severity": "warning",
        "message": "丝印压焊盘",
        "location": {"file": "pcb/PCB1.epcb2", "line": 12, "designator": "C1", "net_name": "VCC"},
    }
    return {
        "verdict": verdict,
        "verdict_reason": reasons[verdict],
        "mode": "comparison",
        "no_op": False,
        "fix_performed": True,
        "progress": {"before_total": 2, "after_total": 1, "resolved": 1, "remaining": 1, "new": 0},
        "scope_analysis": {
            "mode": "comparison",
            "match_mode": "any",
            "requested": {"rule_ids": [], "designators": [], "match_mode": "any"},
            "targets": [],
            "all_targets_found": True,
            "missing_targets": [],
            "before_matched": 2,
            "after_matched": 1,
            "resolved_in_scope": 1,
            "remaining_in_scope": 1,
            "new_in_scope": 0,
            "target_satisfied": False,
        },
        "resolved": [copy.deepcopy(finding)],
        "remaining": [copy.deepcopy(finding)],
        "new": [],
        "before_summary": {"total_findings": 2, "error": 1, "warning": 1, "info": 0},
        "after_summary": {"total_findings": 1, "error": 0, "warning": 1, "info": 0},
        "zeroed": False,
        "scoped_zeroed": False,
        "completeness": "full",
        "verification_context_equal": True,
        "coverage_regression": False,
        "semantic_changes": [],
        "unexpected_changes": [],
        "deleted_objects": [],
        "added_objects": [],
        "net_topology_equal": True,
        "sch_electrical_changes": [],
        "unverified_electrical_changes": [],
        "informational_text_changes": [],
        "verification_scope": {"pcb_semantics": "covered", "sch_connectivity": "guarded_not_reconstructed"},
        "verification_completeness": "pcb_full_sch_guarded",
    }


def _empty_project(dest: Path) -> Path:
    """只有索引文件、无 sch/pcb 文档的空工程 → coverage MINIMAL。"""
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "empty.eprj3").write_text(
        json.dumps({"name": "empty", "format": "folder", "profile": {}}), encoding="utf-8"
    )
    return dest


class HtmlReportBadgeTest(unittest.TestCase):
    """① 四态 verdict 徽章 + ⑤ 中文标题 / 覆盖边界。"""

    def test_01_four_verdict_badges_distinct_colors(self) -> None:
        expected = {
            "PASS": ("v-pass", "通过"),
            "PASS_WITH_REMAINING": ("v-pwr", "通过（有遗留）"),
            "FAIL": ("v-fail", "未通过"),
            "INCONCLUSIVE": ("v-inconclusive", "无法判定"),
        }
        classes = set()
        for verdict, (cls, label) in expected.items():
            out = render_diff_html(_synthetic(verdict))
            self.assertIn(verdict, out)
            self.assertIn(label, out)
            self.assertIn(f'<span class="badge {cls}">', out)
            classes.add(cls)
        self.assertEqual(len(classes), 4)  # 四种判定四种不同颜色样式

    def test_05_chinese_title_and_coverage_boundary(self) -> None:
        out = render_diff_html(_synthetic("PASS"))
        self.assertIn("工程差异报告", out)  # 默认中文标题
        self.assertIn('id="coverage"', out)
        self.assertIn("验证覆盖边界", out)
        self.assertIn("原理图", out)
        self.assertIn("保守守护", out)  # sch_connectivity=guarded_not_reconstructed 的中文说明
        self.assertIn("不得当作 PASS", out)  # INCONCLUSIVE 边界警示
        custom = render_diff_html(_synthetic("PASS"), title="自定义标题<script>")
        self.assertIn("自定义标题&lt;script&gt;", custom)
        self.assertNotIn("<script>", custom)

    def test_13_empty_result_robust(self) -> None:
        out = render_diff_html({})
        self.assertIn("<!DOCTYPE html>", out)
        self.assertIn("未知判定", out)


class HtmlReportSecurityTest(unittest.TestCase):
    """② 注入转义 + ③ 无 CDN + ⑥ 单文件自包含。"""

    def _malicious_result(self) -> dict[str, Any]:
        v = _synthetic("FAIL")
        bad_finding = {
            "rule_id": "E005",
            "severity": "error",
            "message": PAYLOAD,
            "location": {
                "file": PAYLOAD,
                "line": 3,
                "designator": PAYLOAD,
                "net_name": PAYLOAD,
                "x_mm": 1.0,
                "y_mm": 2.0,
            },
        }
        v["new"] = [copy.deepcopy(bad_finding)]
        v["remaining"] = [copy.deepcopy(bad_finding)]
        v["resolved"] = [copy.deepcopy(bad_finding)]
        v["deleted_objects"] = [{"category": "components", "object_id": "x1", "designator": PAYLOAD}]
        v["added_objects"] = [{"category": "components", "object_id": "x2", "designator": PAYLOAD}]
        v["semantic_changes"] = [
            {"category": "net_topology", "object_id": "p1", "field": "net_name", "before": PAYLOAD, "after": PAYLOAD}
        ]
        v["unexpected_changes"] = copy.deepcopy(v["semantic_changes"])
        v["scope_analysis"]["targets"] = [
            {"kind": "designator", "value": PAYLOAD, "exists_in_before": False,
             "before_findings": 0, "after_findings": 0, "resolved": 0, "status": "not_found"}
        ]
        v["scope_analysis"]["missing_targets"] = [{"kind": "designator", "value": PAYLOAD}]
        return v

    def test_02_injection_fully_escaped(self) -> None:
        out = render_diff_html(self._malicious_result(), title=PAYLOAD)
        # 脚本载荷以转义文本出现……
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", out)
        # ……绝不出现裸脚本 / 裸事件属性标签。
        self.assertNotIn("<script>alert", out)
        self.assertIsNone(re.search(r"<script\b", out, re.IGNORECASE))
        self.assertNotIn("<img src=x", out)
        # 引号与 & 也被转义（html.escape quote=True）。
        self.assertIn("&quot;", out)
        self.assertIn("&#x27;", out)
        self.assertIn("&amp;", out)

    def test_03_no_external_http_resources(self) -> None:
        for result in (_synthetic("PASS"), self._malicious_result()):
            out = render_diff_html(result)
            self.assertIsNone(re.search(r"https?://", out), "输出不得引用任何外部 http(s) 资源")
            self.assertNotIn("<link", out)
            self.assertNotIn("@import", out)
            self.assertNotIn("url(", out.lower())

    def test_06_single_file_self_contained(self) -> None:
        out = render_diff_html(_synthetic("FAIL"))
        self.assertIn("<style>", out)  # 内联 CSS
        self.assertNotIn('<link rel="stylesheet"', out)
        self.assertNotIn("<script src=", out)
        self.assertNotIn('href="http', out)
        self.assertNotIn('src="http', out)

    def test_14_raw_json_section_escaped(self) -> None:
        out = render_diff_html(self._malicious_result())
        self.assertIn('id="raw-json"', out)
        # 原始 JSON 调试区同样整体转义，载荷出现多次均为文本。
        self.assertGreaterEqual(out.count("&lt;script&gt;alert(1)&lt;/script&gt;"), 2)
        self.assertIsNone(re.search(r"<script\b", out, re.IGNORECASE))


class HtmlReportFixtureTest(unittest.TestCase):
    """④ FAIL 样例区块 + 真实 fixture 四态 + file:line 定位 + SVG。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_04_fail_deleted_and_topology_sections(self) -> None:
        # 删器件假修复：sch C3 + pcb C99 → FAIL，删除/新增风险/网络区块必须出现。
        after = self.tmp / "del"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        _delete_component_lines(after, "sch/Schematic1/P2.esch2", SCH_C3_ID)
        _delete_component_lines(after, "pcb/PCB1.epcb2", PCB_C99_ID)
        v = _verify_full(SCH_PCB_MISMATCH, after)
        self.assertEqual(v["verdict"], "FAIL")
        out = render_diff_html(v)
        self.assertIn('id="deleted-objects"', out)
        self.assertIn('id="new-findings"', out)
        self.assertIn('id="net-topology"', out)
        self.assertIn("C3", out)
        self.assertIn("C99", out)
        self.assertIn("拓扑不一致", out)
        self.assertIn('<span class="badge v-fail">', out)

    def test_04b_fail_new_findings_section_highlighted(self) -> None:
        # 好板 → 坏板：新增 W001 → FAIL(new_findings)，新增风险区块红色高亮。
        v = _verify_full(GOOD_BOARD, SILK_OVER_PAD)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(v["new"])
        out = render_diff_html(v)
        self.assertIn('id="new-findings" class="alert"', out)
        self.assertIn("新增风险", out)
        self.assertIn("W001", out)

    def test_08_file_line_location(self) -> None:
        v = _verify_full(SILK_OVER_PAD, SILK_OVER_PAD)
        out = render_diff_html(v)
        self.assertRegex(out, r"PCB1\.epcb2:\d+")  # file:line 定位
        self.assertIn("定位（文件:行号）", out)

    def test_09_pass_fixture_badge_and_semantic_changes(self) -> None:
        v = _verify_full(SILK_OVER_PAD, GOOD_BOARD)
        self.assertEqual(v["verdict"], "PASS")
        out = render_diff_html(v)
        self.assertIn('<span class="badge v-pass">', out)
        self.assertIn("已消除问题", out)
        self.assertIn("语义变化对照", out)
        self.assertIn("x_mm", out)  # 丝印平移被语义 Diff 记录
        self.assertIn("丝印", out)
        self.assertIn("拓扑一致", out)

    def test_10_inconclusive_empty_project(self) -> None:
        empty = _empty_project(self.tmp / "empty")
        v = _verify_full(empty, empty)
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        out = render_diff_html(v)
        self.assertIn('<span class="badge v-inconclusive">', out)
        self.assertIn("无法判定", out)
        self.assertIn("覆盖范围不足", out)  # verdict_reason=coverage_minimal 中文解释
        self.assertIn("覆盖受限", out)  # verification_completeness=coverage_limited

    def test_11_pass_with_remaining_fixture(self) -> None:
        v = _verify_full(SILK_OVER_PAD, SILK_OVER_PAD)
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        out = render_diff_html(v)
        self.assertIn('<span class="badge v-pwr">', out)
        self.assertIn("遗留问题", out)

    def test_12_scope_target_not_found_rendered(self) -> None:
        v = _verify_full(GOOD_BOARD, GOOD_BOARD, scope={"designators": ["C33"]})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "scope_target_not_found")
        out = render_diff_html(v)
        self.assertIn("指定目标不存在", out)
        self.assertIn("C33", out)
        self.assertIn("缺失目标", out)

    def test_07_svg_optional_with_disclaimer(self) -> None:
        before_ir = parse_eprj3_project(GOOD_BOARD).to_dict()
        after_ir = parse_eprj3_project(GOOD_BOARD).to_dict()
        v = _verify_full(GOOD_BOARD, GOOD_BOARD)
        with_svg = render_diff_html(v, before_ir=before_ir, after_ir=after_ir)
        self.assertIn("<svg", with_svg)
        self.assertIn("未覆盖", with_svg)
        self.assertIn("不构成完整 PCB 渲染", with_svg)
        self.assertIn("板框包围盒", with_svg)
        without_svg = render_diff_html(v)
        self.assertNotIn("<svg", without_svg)
        # SVG 内器件位号同样转义。
        evil = copy.deepcopy(after_ir)
        evil["pcb"]["components"][0]["designator"] = PAYLOAD
        evil_out = render_diff_html(v, before_ir=before_ir, after_ir=evil)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", evil_out)
        self.assertNotIn("<script>alert", evil_out)


class HtmlReportFixBannerTest(unittest.TestCase):
    """中期复测新增：无操作健康态 vs 真实修复横幅 + scope match_mode 语义。"""

    def test_15_no_op_clean_banner_neutral_no_success_wording(self) -> None:
        # 好板自比 scope E005（目标原本无违规）→ PASS no_op_clean，fix_performed=False。
        v = _verify_full(GOOD_BOARD, GOOD_BOARD, scope={"rule_ids": ["E005"]})
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verdict_reason"], "no_op_clean")
        self.assertTrue(v["no_op"])
        self.assertFalse(v["fix_performed"])
        out = render_diff_html(v)
        self.assertIn('id="fix-banner"', out)
        self.assertIn("banner-noop", out)
        self.assertIn("无操作健康态", out)
        self.assertIn("本次未修复任何问题", out)
        self.assertNotIn("成功修复", out)  # 不得用「成功修复」措辞
        self.assertNotIn("本次实际消除", out)  # 无操作不应声称消除问题

    def test_16_resolved_clean_banner_green_with_count(self) -> None:
        # 真修复 silk-over-pad→good-board → PASS resolved_clean，fix_performed=True。
        v = _verify_full(SILK_OVER_PAD, GOOD_BOARD)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verdict_reason"], "resolved_clean")
        self.assertTrue(v["fix_performed"])
        out = render_diff_html(v)
        self.assertIn('id="fix-banner"', out)
        self.assertIn("banner-fix", out)
        self.assertIn("本次实际消除", out)
        self.assertIn("本次实际消除 1 个问题", out)
        self.assertNotIn("无操作健康态", out)

    def test_17_match_mode_all_shows_intersection(self) -> None:
        v = _synthetic("PASS")
        v["mode"] = "targeted_acceptance"
        v["scope_analysis"]["match_mode"] = "all"
        v["scope_analysis"]["requested"] = {
            "rule_ids": ["E005"], "designators": ["C1"], "match_mode": "all",
        }
        v["scope_analysis"]["targets"] = [
            {"kind": "rule_id", "value": "E005", "exists_in_before": True,
             "before_findings": 0, "after_findings": 0, "resolved": 0, "status": "no_original_violation"},
        ]
        out = render_diff_html(v)
        self.assertIn("交集", out)
        self.assertIn("须同时命中", out)
        self.assertIn("条件组合", out)
        # 默认 any → 并集说明，避免误读为交集。
        default_out = render_diff_html(_synthetic("PASS"))
        self.assertIn("并集", default_out)
        self.assertIn("命中规则或位号任一", default_out)


if __name__ == "__main__":
    unittest.main()
