"""覆盖率披露 / 有效配置查询 / 脱敏诊断包测试（lead 规格 8 项 + parse 接线）。

①good-board FULL 且 rules 全 executed；②空工程 MINIMAL；③malformed PARTIAL 且 skipped>0；
④disabled 规则进 disabled_rules；⑤纯原理图工程 E004/W001 na；⑥--show-effective-config
退出 0 含 sha256/sources；⑦诊断包不含工程名/网络名/位号/绝对路径；⑧无 coverage 时
reporter 输出与旧版逐字节一致。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from eprj3_doctor.cli import main as cli_main
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.reporter import (
    render_json_report,
    render_markdown_report,
    render_terminal_report,
)
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
GOOD_BOARD = FIXTURES / "good-board" / "project"
MALFORMED = FIXTURES / "real-boundary-malformed-fields" / "project"

# ⑧ 黄金对照：无 coverage 时旧版 reporter 的精确输出（逐字节）。
GOLDEN_TERM = (
    "eprj3-doctor 工程体检报告 - demo\n"
    "总问题: 0 (error=0, warning=0, info=0)\n"
    "✔ 所有已启用体检项均通过，未发现异常。"
)
GOLDEN_MD = (
    "# eprj3-doctor 工程体检报告：demo\n\n"
    "- **结论**：通过 (PASS)\n"
    "- **总问题数**：0（Error: 0，Warning: 0，Info: 0）\n\n"
    "## 问题明细\n\n"
    "未发现体检问题。\n\n"
    "## BOM 汇总\n\n"
    "无 BOM 器件记录。\n"
)


def _run_cli_capture(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli_main(args)
    return rc, out.getvalue(), err.getvalue()


def _coverage(project: Path, cfg=None, *, profile=None, config_path=None):
    ir = parse_eprj3_project(project).to_dict()
    cfg = cfg if cfg is not None else load_rules_config(project_dir=project)
    rep = run_rules(ir, cfg)
    return ir, cfg, rep, build_coverage(ir, cfg, rep, profile=profile, config_path=config_path)


class GoodBoardFullTest(unittest.TestCase):
    """① good-board FULL 且可判定规则全 executed；E008 对未确认贯通层的圆孔焊盘披露不可判定。"""

    def test_good_board_full_all_rules_executed(self) -> None:
        cfg = load_rules_config(project_dir=GOOD_BOARD)
        cfg["rules"]["testpoint_coverage"]["enabled"] = True  # 默认 opt-in 关闭，开启以验证全 executed
        cfg["rules"]["net_connectivity"]["enabled"] = True  # E007 同样 opt-in；开启后诚实暴露该半布线样板的未布线网络
        cfg["rules"]["physical_connectivity"]["enabled"] = True  # E008 同样 opt-in；该合成夹具的圆孔焊盘只有 Top 层记录，贯通范围不猜测
        ir, cfg, rep, cov = _coverage(GOOD_BOARD, cfg)
        self.assertEqual(cov["coverage_status"], "FULL")
        self.assertEqual(cov["skipped_objects_count"], 0)
        self.assertEqual(cov["unknown_record_types"], {})
        self.assertEqual(cov["parse_warnings_count"], 0)
        self.assertEqual(cov["documents_parsed"], cov["documents_discovered"])
        self.assertTrue(cov["rules"], "rules 表不应为空")
        for key, r in cov["rules"].items():
            if key == "physical_connectivity":
                continue
            self.assertEqual(r["status"], "executed", msg=f"{key} 应为 executed: {r}")
            self.assertGreater(r["objects_checked"], 0, msg=f"{key} 检查对象数应 > 0")
        e008 = cov["rules"]["physical_connectivity"]
        self.assertEqual(e008["status"], "na")
        self.assertEqual(e008["objects_checked"], 0)
        self.assertEqual(e008["indeterminate_count"], 1)
        self.assertFalse(e008["scope_complete"])
        self.assertTrue(any(x.get("reason") == "unsupported_pad_layer"
                            for x in e008["indeterminate_objects"]))
        # 好板只接了两条 GND 走线，仍是半布线夹具；全规则开启后 E007 应如实报出 7 个未布线多焊盘网络（GND 已有布线对象，已跳过）。
        self.assertEqual(cov["rules"]["net_connectivity"]["objects_checked"], 8)
        self.assertEqual(rep["summary"]["error"], 7)
        self.assertEqual(rep["summary"]["by_rule"].get("clearance", 0), 0)

    def test_good_board_default_has_no_na(self) -> None:
        # 默认配置下 W005 disabled，其余全 executed（无 na：好板各类对象齐全）。
        _, _, _, cov = _coverage(GOOD_BOARD)
        self.assertEqual(cov["coverage_status"], "FULL")
        statuses = {r["status"] for r in cov["rules"].values()}
        self.assertNotIn("na", statuses)
        self.assertEqual(cov["rules"]["testpoint_coverage"]["status"], "disabled")


class EmptyProjectMinimalTest(unittest.TestCase):
    """② 空目录工程（只有索引无源文件）即使 0 findings 也必须 MINIMAL。"""

    def test_empty_project_minimal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "empty-proj"
            proj.mkdir()
            (proj / "empty-proj.eprj3").write_text(
                json.dumps({"name": "empty-proj", "format": "folder"}), encoding="utf-8"
            )
            ir, cfg, rep, cov = _coverage(proj)
            self.assertEqual(rep["summary"]["total_findings"], 0)
            self.assertTrue(rep["summary"]["passed"])
            self.assertEqual(cov["coverage_status"], "MINIMAL")
            self.assertEqual(cov["documents_parsed"], 0)
            self.assertEqual(cov["records_recognized"], 0)


class MalformedPartialTest(unittest.TestCase):
    """③ real-boundary-malformed-fields PARTIAL 且 skipped>0。"""

    def test_malformed_partial_with_skips(self) -> None:
        _, _, _, cov = _coverage(MALFORMED)
        self.assertEqual(cov["coverage_status"], "PARTIAL")
        self.assertGreater(cov["skipped_objects_count"], 0)
        self.assertGreater(cov["parse_warnings_count"], 0)
        reasons = {s["reason"] for s in cov["skipped_objects"]}
        self.assertIn("invalid_outline_path", reasons)
        self.assertIn("payload_parse_error", reasons)
        self.assertNotIn("malformed_numeric_field_degraded", reasons)
        self.assertGreater(cov["payload_parse_error_records"], 0)
        errors = [s for s in cov["skipped_objects"] if s.get("reason") == "payload_parse_error"]
        self.assertTrue(any("payload_schema_error" in str(s.get("parse_error") or s.get("detail") or "") for s in errors))


class DisabledRuleTest(unittest.TestCase):
    """④ disabled 规则 status=disabled 且进 effective_config.disabled_rules。"""

    def test_relaxed_disables_w001_w002(self) -> None:
        cfg = load_rules_config(profile="prototype-relaxed")
        _, _, _, cov = _coverage(GOOD_BOARD, cfg, profile="prototype-relaxed")
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["status"], "disabled")
        self.assertEqual(cov["rules"]["bom_and_lcsc_part"]["status"], "disabled")
        disabled = cov["effective_config"]["disabled_rules"]
        self.assertIn("silkscreen_clearance", disabled)
        self.assertIn("bom_and_lcsc_part", disabled)
        self.assertIn("profile:prototype-relaxed", cov["effective_config"]["sources"])


class NaRulesSchOnlyTest(unittest.TestCase):
    """⑤ 纯原理图工程（无 PCB）→ E004/W001 na 且 reason 写明缺对象。"""

    def test_sch_only_na_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "sch-only"
            (proj / "sch" / "S1").mkdir(parents=True)
            (proj / "sch-only.eprj3").write_text(
                json.dumps({"name": "sch-only", "format": "folder"}), encoding="utf-8"
            )
            (proj / "sch" / "S1" / "P1.esch2").write_text(
                "\n".join(
                    [
                        '{"type":"DOCHEAD"}||{"docType":"SCH_PAGE","uuid":"eeeeeeeeeeeeeeee","client":"c1"}|',
                        '{"type":"META","id":"META","ticket":1}||{"title":"P1"}|',
                        '{"type":"COMPONENT","id":"sc1","ticket":2}||{"x":0,"y":0,"rotation":0}|',
                        '{"type":"ATTR","id":"a1","ticket":3}||{"parentId":"sc1","key":"Designator","value":"R1"}|',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            _, _, _, cov = _coverage(proj)
            e004 = cov["rules"]["track_width_current"]
            w001 = cov["rules"]["silkscreen_clearance"]
            self.assertEqual(e004["status"], "na")
            self.assertTrue(e004["reason"])
            self.assertEqual(w001["status"], "na")
            self.assertTrue(w001["reason"])
            # 无 PCB 文档：一致性 / 板框规则也 na
            self.assertEqual(cov["rules"]["sch_pcb_consistency"]["status"], "na")
            self.assertEqual(cov["rules"]["board_outline_missing"]["status"], "na")


class ShowEffectiveConfigCliTest(unittest.TestCase):
    """⑥ --show-effective-config 退出 0 且含 sha256/sources，不跑体检。"""

    def test_show_effective_config(self) -> None:
        rc, out, err = _run_cli_capture(
            ["check", str(GOOD_BOARD), "--show-effective-config", "--profile", "jlcpcb-precision"]
        )
        self.assertEqual(rc, 0, msg=err)
        payload = json.loads(out)
        self.assertIn("effective_config", payload)
        self.assertIn("rules", payload)
        self.assertNotIn("findings", payload)  # 未跑体检
        ec = payload["effective_config"]
        self.assertEqual(len(ec["sha256"]), 64)
        self.assertIn("default", ec["sources"])
        self.assertIn("profile:jlcpcb-precision", ec["sources"])
        self.assertEqual(ec["profile"], "jlcpcb-precision")


class DiagnosticBundlePrivacyTest(unittest.TestCase):
    """⑦ 诊断包内所有文本不含工程名/网络名 GND/VCC/位号 R1/绝对路径 D:\\。"""

    def test_bundle_privacy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "diag.zip"
            rc, out, err = _run_cli_capture(
                ["check", str(MALFORMED), "--diagnostic-bundle", str(zip_path)]
            )
            self.assertTrue(zip_path.is_file(), msg=err)
            self.assertIn("包内清单", out)
            with zipfile.ZipFile(zip_path) as zf:
                names = zf.namelist()
                self.assertIn("README.txt", names)
                self.assertIn("findings.json", names)
                all_text = "\n".join(zf.read(n).decode("utf-8") for n in names)
                findings = json.loads(zf.read("findings.json").decode("utf-8"))
            for token in (
                "malformed-fields",
                "real-boundary-malformed-fields",
                "GND",
                "VCC",
                "R1",
                "D:\\",
                "D:/",
            ):
                self.assertNotIn(token, all_text, msg=f"诊断包泄露敏感串: {token!r}")
            # 匿名对象 id 为 12 位十六进制
            self.assertTrue(findings, "malformed 工程应产生 findings")
            for f in findings:
                self.assertRegex(f["object_id"], r"^[0-9a-f]{12}$")
                self.assertIn(f["severity"], ("error", "warning", "info"))
                self.assertNotIn("net_name", f)
                self.assertNotIn("designator", f)


class NoCoverageByteIdenticalTest(unittest.TestCase):
    """⑧ 无 coverage 时 reporter 三种格式输出与旧版逐字节一致。"""

    def setUp(self) -> None:
        self.report = {
            "project": {"name": "demo"},
            "summary": {"total_findings": 0, "error": 0, "warning": 0, "info": 0, "passed": True},
            "findings": [],
            "bom": [],
        }

    def test_terminal_identical(self) -> None:
        self.assertEqual(render_terminal_report(self.report, use_color=False), GOLDEN_TERM)

    def test_markdown_identical(self) -> None:
        self.assertEqual(render_markdown_report(self.report), GOLDEN_MD)

    def test_json_identical(self) -> None:
        self.assertEqual(
            render_json_report(self.report),
            json.dumps(self.report, ensure_ascii=False, indent=2),
        )

    def test_no_coverage_keyword_leak(self) -> None:
        self.assertNotIn("覆盖率", render_terminal_report(self.report, use_color=False))
        self.assertNotIn("覆盖率", render_markdown_report(self.report))

    def test_with_coverage_renders_section(self) -> None:
        _, _, _, cov = _coverage(GOOD_BOARD)
        rep = dict(self.report)
        rep["coverage"] = cov
        self.assertIn("覆盖率", render_terminal_report(rep, use_color=False))
        md = render_markdown_report(rep)
        self.assertIn("## 覆盖率与有效配置", md)
        self.assertIn(cov["effective_config"]["sha256"], md)


class ParseIncludesCoverageTest(unittest.TestCase):
    """附加：parse 子命令输出含 coverage 节。"""

    def test_parse_output_has_coverage(self) -> None:
        rc, out, err = _run_cli_capture(["parse", str(GOOD_BOARD)])
        self.assertEqual(rc, 0, msg=err)
        payload = json.loads(out)
        self.assertIn("parse_stats", payload)
        self.assertIn("coverage", payload)
        self.assertEqual(payload["coverage"]["coverage_status"], "FULL")


if __name__ == "__main__":
    unittest.main()
