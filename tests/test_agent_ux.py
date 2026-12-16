"""RC2 P0-2：AI Agent 原生使用体验契约测试。

覆盖：面向机器的紧凑 JSON（稳定 fid/修复风险/建议下一步）、分页/按需查询、
MCP structuredContent + outputSchema、业务发现问题与工具执行异常区分、
parse 按需节、env 环境自检、MCP 只读契约保持。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract, mcp_server
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.reporter import page_findings, render_compact_json
from eprj3_doctor.rules import run_rules

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
GOOD_BOARD = FIXTURES / "good-board" / "project"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"
SCH_PCB_MISMATCH = FIXTURES / "sch-pcb-mismatch" / "project"


def _report(project: Path) -> dict[str, Any]:
    return run_rules(parse_eprj3_project(project).to_dict())


def _cli_env() -> dict[str, str]:
    env = dict(os.environ)
    src = str(REPO_ROOT / "src")
    env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
    return env


def _run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "eprj3_doctor.cli", *args],
        capture_output=True, text=True, encoding="utf-8",
        cwd=REPO_ROOT, env=_cli_env(), timeout=120,
    )


def _mcp_call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    return mcp_server._handle_message(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
         "params": {"name": name, "arguments": arguments}}
    )


class CompactJsonTest(unittest.TestCase):
    def test_compact_fid_next_step_risk(self) -> None:
        rep = _report(SCH_PCB_MISMATCH)
        payload = json.loads(render_compact_json(rep))
        self.assertEqual(payload["schema_version"], "eprj3-doctor.compact/v1")
        self.assertEqual(payload["status"], "findings")
        self.assertEqual(payload["summary"]["error"], 2)  # summary 全量
        self.assertEqual(len(payload["findings"]), 2)
        for f, orig in zip(payload["findings"], rep["findings"]):
            self.assertEqual(f["fid"], fix_contract.finding_fid(orig))
            self.assertTrue(f["next_step"])
            self.assertIn(f["fix_risk"], ("safe", "manual"))
            self.assertIn("rule_id", f)
        self.assertTrue(payload["next_actions"])

    def test_compact_good_board_ok(self) -> None:
        payload = json.loads(render_compact_json(_report(GOOD_BOARD)))
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["findings"], [])

    def test_page_findings_pagination(self) -> None:
        rep = _report(SCH_PCB_MISMATCH)
        page, meta = page_findings(rep, limit=1, offset=0)
        self.assertEqual(len(page), 1)
        self.assertEqual(meta["total"], 2)
        self.assertEqual(meta["returned"], 1)
        self.assertEqual(meta["next_offset"], 1)
        self.assertTrue(meta["truncated"])
        page2, meta2 = page_findings(rep, limit=1, offset=1)
        self.assertEqual(len(page2), 1)
        self.assertIsNone(meta2["next_offset"])
        self.assertFalse(meta2["truncated"])

    def test_page_findings_filter(self) -> None:
        rep = _report(SCH_PCB_MISMATCH)
        page, meta = page_findings(rep, rule_id="E005")
        self.assertEqual(meta["total"], 2)
        page0, meta0 = page_findings(rep, rule_id="W001")
        self.assertEqual(meta0["total"], 0)
        self.assertEqual(page0, [])

    def test_cli_json_compact(self) -> None:
        proc = _run_cli(["check", str(SCH_PCB_MISMATCH), "--format", "json-compact"])
        self.assertEqual(proc.returncode, 1)  # 有 error
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["schema_version"], "eprj3-doctor.compact/v1")
        self.assertTrue(all("fid" in f for f in payload["findings"]))

    def test_cli_json_pagination_summary_full(self) -> None:
        proc = _run_cli(["check", str(SCH_PCB_MISMATCH), "--format", "json", "--limit", "1"])
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["summary"]["error"], 2)  # summary 不受分页影响
        self.assertEqual(len(payload["findings"]), 1)
        self.assertEqual(payload["findings_pagination"]["total"], 2)
        self.assertTrue(payload["findings_pagination"]["truncated"])


class McpStructuredContentTest(unittest.TestCase):
    def test_tools_list_output_schema(self) -> None:
        resp = mcp_server._handle_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = resp["result"]["tools"]
        # RC3：原六工具契约保留 + 5 个独立只读设计测试工具 = 11，均带 outputSchema。
        self.assertEqual(len(tools), 13)
        names = {t["name"] for t in tools}
        self.assertTrue({"check_project", "parse_project", "validate_project",
                         "list_rules", "suggest_fixes", "verify_fix"} <= names)
        for t in tools:
            self.assertIn("outputSchema", t)
            self.assertEqual(t["outputSchema"]["type"], "object")
            self.assertIs(t["inputSchema"]["additionalProperties"], False)

    def test_check_structured_content_matches_text(self) -> None:
        resp = _mcp_call("check_project", {"project_path": str(GOOD_BOARD)})
        result = resp["result"]
        self.assertFalse(result["isError"])
        self.assertIn("structuredContent", result)
        self.assertEqual(result["structuredContent"], json.loads(result["content"][0]["text"]))
        self.assertIn("summary", result["structuredContent"])

    def test_verify_structured_content(self) -> None:
        resp = _mcp_call("verify_fix", {"before_path": str(SILK_OVER_PAD), "after_path": str(GOOD_BOARD),
                                        "scope": {"rule_ids": ["W001"]}})
        sc = resp["result"]["structuredContent"]
        self.assertEqual(sc["verdict"], "PASS")
        self.assertEqual(sc["mode"], "targeted_acceptance")
        self.assertIn("scope_analysis", sc)
        self.assertIn("progress", sc)

    def test_check_compact_arg(self) -> None:
        resp = _mcp_call("check_project", {"project_path": str(SCH_PCB_MISMATCH), "compact": True})
        sc = resp["result"]["structuredContent"]
        self.assertEqual(sc["schema_version"], "eprj3-doctor.compact/v1")
        self.assertTrue(all("fid" in f for f in sc["findings"]))
        self.assertTrue(resp["result"]["isError"])  # 业务发现问题

    def test_check_pagination_arg(self) -> None:
        resp = _mcp_call("check_project", {"project_path": str(SCH_PCB_MISMATCH), "limit": 1})
        sc = resp["result"]["structuredContent"]
        self.assertEqual(len(sc["findings"]), 1)
        self.assertEqual(sc["findings_pagination"]["total"], 2)
        self.assertEqual(sc["summary"]["error"], 2)

    def test_parse_sections_on_demand(self) -> None:
        resp = _mcp_call("parse_project", {"project_path": str(GOOD_BOARD), "sections": ["pcb"]})
        sc = resp["result"]["structuredContent"]
        self.assertIn("pcb", sc)
        self.assertIn("schema_version", sc)
        self.assertIn("project", sc)
        self.assertNotIn("schematics", sc)

    def test_execution_error_no_structured_content(self) -> None:
        # 工具执行异常：isError + text，无 structuredContent（区别于业务发现问题）。
        missing = FIXTURES / "no-such-project"
        resp = _mcp_call("check_project", {"project_path": str(missing)})
        result = resp["result"]
        self.assertTrue(result["isError"])
        self.assertNotIn("structuredContent", result)
        self.assertIn("执行失败", result["content"][0]["text"])

    def test_business_findings_is_error_with_structured(self) -> None:
        # 业务发现问题：isError=true 但带 structuredContent（业务结果）。
        resp = _mcp_call("check_project", {"project_path": str(SCH_PCB_MISMATCH)})
        result = resp["result"]
        self.assertTrue(result["isError"])
        self.assertIn("structuredContent", result)
        self.assertEqual(result["structuredContent"]["summary"]["error"], 2)

    def test_invalid_params_jsonrpc_error(self) -> None:
        # 非法参数：JSON-RPC 协议错误（-32602），区别于业务/执行异常。
        resp = _mcp_call("check_project", {})
        self.assertIn("error", resp)
        self.assertEqual(resp["error"]["code"], -32602)

    def test_suggest_structured_content(self) -> None:
        resp = _mcp_call("suggest_fixes", {"project_path": str(SILK_OVER_PAD)})
        sc = resp["result"]["structuredContent"]
        self.assertIn("actions", sc)
        self.assertIn("summary", sc)


class EnvCommandTest(unittest.TestCase):
    def test_env_json(self) -> None:
        proc = _run_cli(["env"])
        self.assertEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["schema_version"], "eprj3-doctor.env/v1")
        self.assertTrue(payload["python"])
        self.assertIn("call_order", payload)
        self.assertIsInstance(payload["ai"]["api_key_set"], bool)
        # 密钥脱敏：不输出完整 key。
        self.assertNotIn("api_key", payload["ai"])


if __name__ == "__main__":
    unittest.main()
