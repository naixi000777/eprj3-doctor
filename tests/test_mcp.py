"""MCP stdio 服务器会话式集成测试。

通过子进程 `python -m eprj3_doctor.cli mcp` 走真实 stdin/stdout 行协议：
input 结束即 EOF，进程退出；解析 stdout 每行 JSON 并按 id 对齐断言。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO_ROOT / "tests" / "fixtures" / "good-board" / "project"
SILK_OVER_PAD = REPO_ROOT / "tests" / "fixtures" / "silk-over-pad" / "project"

CORE_RULE_KEYS = (
    "unconnected_net_or_pin",
    "duplicate_or_missing_designator",
    "missing_footprint",
    "silkscreen_clearance",
    "track_width_current",
    "bom_and_lcsc_part",
)


def _request(msg_id: Any, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """构造带 id 的 JSON-RPC 请求。"""
    msg: dict[str, Any] = {"jsonrpc": "2.0", "id": msg_id, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def _notification(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """构造无 id 的 JSON-RPC 通知。"""
    msg: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def _call(msg_id: Any, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """构造 tools/call 请求。"""
    return _request(msg_id, "tools/call", {"name": name, "arguments": arguments})


def _initialize(msg_id: Any, protocol_version: str = "2024-11-05") -> dict[str, Any]:
    """构造 initialize 请求。"""
    return _request(
        msg_id,
        "initialize",
        {
            "protocolVersion": protocol_version,
            "capabilities": {},
            "clientInfo": {"name": "unittest", "version": "0.0.0"},
        },
    )


def _run_session(requests: list[dict[str, Any] | str]) -> list[dict[str, Any]]:
    """跑一次完整 stdio 会话，返回 stdout 解析出的全部 JSON-RPC 响应。"""
    lines = [req if isinstance(req, str) else json.dumps(req, ensure_ascii=False) for req in requests]
    # Pin the child to this working tree, not an older wheel installed in the
    # developer/CI venv.  In-process tests already insert src/ below; the real
    # MCP subprocess needs the same explicit path to exercise current code.
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT / "src") + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [sys.executable, "-m", "eprj3_doctor.cli", "mcp"],
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        cwd=REPO_ROOT,
        env=env,
    )
    if proc.returncode != 0:
        raise AssertionError(f"MCP 进程退出码 {proc.returncode}，stderr:\n{proc.stderr}")
    messages: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        # stdout 只允许出现 JSON-RPC 响应，任何杂讯都会在这里抛错。
        msg = json.loads(line)
        if msg.get("jsonrpc") != "2.0":
            raise AssertionError(f"stdout 出现非 JSON-RPC 2.0 消息: {line!r}")
        messages.append(msg)
    return messages


def _by_id(messages: list[dict[str, Any]]) -> dict[Any, dict[str, Any]]:
    """按 id 索引响应（解析失败响应的 id 为 None）。"""
    return {msg.get("id"): msg for msg in messages}


def _result_text(response: dict[str, Any]) -> str:
    """取 tools/call 成功响应的首段 text 内容。"""
    result = response["result"]
    content = result["content"]
    if not content or content[0].get("type") != "text":
        raise AssertionError(f"响应缺少 text content: {response!r}")
    return content[0]["text"]


class McpStdioSessionTest(unittest.TestCase):
    """MCP stdio 协议与 6 个工具的端到端会话测试。"""

    def test_initialize_notification_and_tools_list(self) -> None:
        messages = _run_session(
            [
                _initialize(1),
                _notification("notifications/initialized"),
                _request(2, "tools/list"),
                _request(3, "ping"),
            ]
        )
        # 通知不产生响应：3 个带 id 请求 → 恰好 3 行响应。
        self.assertEqual(len(messages), 3)
        by_id = _by_id(messages)

        init = by_id[1]["result"]
        self.assertEqual(init["serverInfo"]["name"], "eprj3-doctor")
        self.assertTrue(init["serverInfo"]["version"])
        self.assertEqual(init["protocolVersion"], "2024-11-05")
        self.assertIn("tools", init["capabilities"])

        tools = by_id[2]["result"]["tools"]
        # RC3：原六工具契约保留 + 5 个独立只读设计测试工具 = 11。
        self.assertEqual(len(tools), 13)
        names = {tool["name"] for tool in tools}
        self.assertTrue(
            {"check_project", "parse_project", "validate_project",
             "list_rules", "suggest_fixes", "verify_fix"} <= names
        )
        self.assertTrue(
            {"inspect_baseline", "validate_test_spec", "run_design_tests",
             "compare_designs", "explain_test_failure", "analyze_impact", "review_component"} <= names
        )
        for tool in tools:
            self.assertTrue(tool["description"])
            schema = tool["inputSchema"]
            self.assertEqual(schema["type"], "object")
            self.assertIs(schema["additionalProperties"], False)
            self.assertIsInstance(schema["properties"], dict)
            self.assertIsInstance(schema["required"], list)

        self.assertEqual(by_id[3]["result"], {})

    def test_initialize_protocol_version_negotiation(self) -> None:
        messages = _run_session(
            [
                _initialize(1, "2025-06-18"),
                _initialize(2, "1999-01-01"),
                _request(3, "initialize", {}),
            ]
        )
        by_id = _by_id(messages)
        self.assertEqual(by_id[1]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(by_id[2]["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(by_id[3]["result"]["protocolVersion"], "2024-11-05")

    def test_check_project_good_board(self) -> None:
        messages = _run_session([_call(10, "check_project", {"project_path": str(GOOD_BOARD)})])
        self.assertEqual(len(messages), 1)
        result = messages[0]["result"]
        self.assertFalse(result["isError"])
        report = json.loads(_result_text(messages[0]))
        self.assertEqual(report["schema_version"], "eprj3-doctor.report/v1")
        self.assertEqual(report["summary"]["error"], 0)
        self.assertTrue(report["summary"]["passed"])

    def test_check_project_silk_over_pad_strict(self) -> None:
        messages = _run_session(
            [
                _call(20, "check_project", {"project_path": str(SILK_OVER_PAD), "strict": True}),
                _call(21, "check_project", {"project_path": str(SILK_OVER_PAD)}),
            ]
        )
        by_id = _by_id(messages)

        strict_result = by_id[20]["result"]
        self.assertTrue(strict_result["isError"])
        strict_report = json.loads(_result_text(by_id[20]))
        self.assertGreaterEqual(strict_report["summary"]["warning"], 1)

        # 非 strict：isError 只由 error 决定（与并行新增规则解耦）。
        normal_result = by_id[21]["result"]
        normal_report = json.loads(_result_text(by_id[21]))
        self.assertEqual(normal_result["isError"], normal_report["summary"]["error"] > 0)

    def test_parse_project_good_board(self) -> None:
        messages = _run_session([_call(30, "parse_project", {"project_path": str(GOOD_BOARD)})])
        self.assertEqual(len(messages), 1)
        result = messages[0]["result"]
        self.assertFalse(result["isError"])
        ir = json.loads(_result_text(messages[0]))
        self.assertEqual(ir["schema_version"], "eprj3-doctor.ir/v1")

    def test_list_rules_contains_core_rules(self) -> None:
        messages = _run_session([_call(40, "list_rules", {})])
        self.assertEqual(len(messages), 1)
        result = messages[0]["result"]
        self.assertFalse(result["isError"])
        cfg = json.loads(_result_text(messages[0]))
        rules = cfg["rules"]
        # 只断言核心 6 键存在，不断言总数（规则集在并行扩充）。
        for key in CORE_RULE_KEYS:
            self.assertIn(key, rules)

    def test_validate_project(self) -> None:
        messages = _run_session([_call(50, "validate_project", {"project_path": str(GOOD_BOARD)})])
        self.assertEqual(len(messages), 1)
        result = messages[0]["result"]
        text = _result_text(messages[0])
        try:
            report = json.loads(text)
        except json.JSONDecodeError:
            # 环境缺 Node.js / 官方脚本：应转为 isError 文本提示而非 JSON-RPC error。
            self.assertTrue(result["isError"])
            self.assertIn("Node.js", text)
            self.assertIn("EPRJ3_VALIDATE_SOURCE_JS", text)
        else:
            self.assertIn("ok", report)
            self.assertEqual(result["isError"], not report["ok"])

    def test_tool_internal_exception_becomes_is_error(self) -> None:
        missing = REPO_ROOT / "tests" / "fixtures" / "no-such-project"
        messages = _run_session([_call(60, "check_project", {"project_path": str(missing)})])
        self.assertEqual(len(messages), 1)
        resp = messages[0]
        # 工具内部异常必须是 isError 结果，而不是 JSON-RPC error。
        self.assertIn("result", resp)
        self.assertNotIn("error", resp)
        self.assertTrue(resp["result"]["isError"])
        self.assertIn("执行失败", _result_text(resp))

    def test_error_paths(self) -> None:
        messages = _run_session(
            [
                _request(90, "no/such/method"),
                _call(91, "no_such_tool", {}),
                "这不是 JSON",
                _call(92, "check_project", {}),
                _call(93, "check_project", {"project_path": str(GOOD_BOARD), "strict": "yes"}),
                _notification("notifications/unknown"),
                _notification("custom/unknown-notification"),
            ]
        )
        # 5 个应回响应（含 id=null 的解析错误），2 个通知静默。
        self.assertEqual(len(messages), 5)
        by_id = _by_id(messages)
        self.assertEqual(by_id[90]["error"]["code"], -32601)
        self.assertEqual(by_id[91]["error"]["code"], -32602)
        self.assertEqual(by_id[None]["error"]["code"], -32700)
        self.assertIsNone(by_id[None]["id"])
        self.assertEqual(by_id[92]["error"]["code"], -32602)
        self.assertEqual(by_id[93]["error"]["code"], -32602)


class McpFixToolsSessionTest(unittest.TestCase):
    """suggest_fixes / verify_fix「查 → 改 → 验」工具的端到端会话测试。"""

    def test_tools_list_contains_six_tools(self) -> None:
        messages = _run_session([_initialize(1), _request(2, "tools/list")])
        by_id = _by_id(messages)
        tools = by_id[2]["result"]["tools"]
        # RC3：原六工具仍在（契约兼容），总数扩展为 11。
        self.assertEqual(len(tools), 13)
        names = {t["name"] for t in tools}
        self.assertTrue(
            {"check_project", "parse_project", "validate_project",
             "list_rules", "suggest_fixes", "verify_fix"} <= names
        )
        by_name = {t["name"]: t for t in tools}
        suggest = by_name["suggest_fixes"]
        self.assertIs(suggest["inputSchema"]["additionalProperties"], False)
        self.assertEqual(suggest["inputSchema"]["required"], ["project_path"])
        self.assertEqual(suggest["inputSchema"]["properties"]["rule_ids"]["items"]["type"], "string")
        self.assertIn("safe", suggest["description"])
        self.assertIn("manual", suggest["description"])
        verify = by_name["verify_fix"]
        self.assertIs(verify["inputSchema"]["additionalProperties"], False)
        self.assertEqual(set(verify["inputSchema"]["required"]), {"before_path", "after_path"})
        self.assertIs(verify["inputSchema"]["properties"]["scope"]["additionalProperties"], False)

    def test_suggest_fixes_silk_over_pad_session(self) -> None:
        messages = _run_session(
            [
                _call(100, "suggest_fixes", {"project_path": str(SILK_OVER_PAD)}),
                _call(101, "suggest_fixes", {"project_path": str(SILK_OVER_PAD), "rule_ids": ["E004"]}),
            ]
        )
        by_id = _by_id(messages)
        result = by_id[100]["result"]
        self.assertFalse(result["isError"])
        payload = json.loads(_result_text(by_id[100]))
        actions = payload["actions"]
        self.assertGreaterEqual(len(actions), 1)
        move = next(a for a in actions if a["action"] == "move_silkscreen")
        self.assertEqual(move["risk_level"], "safe")
        self.assertTrue(move["params"]["dx_mm"] != 0 or move["params"]["dy_mm"] != 0)
        self.assertEqual(payload["summary"]["total_actions"], len(actions))
        self.assertGreaterEqual(payload["summary"]["safe"], 1)
        # rule_ids 过滤：silk-over-pad 无 E004 → 空列表且 isError=false。
        filtered = by_id[101]["result"]
        self.assertFalse(filtered["isError"])
        self.assertEqual(json.loads(_result_text(by_id[101]))["actions"], [])

    def test_verify_fix_good_board_session(self) -> None:
        messages = _run_session(
            [_call(110, "verify_fix", {"before_path": str(GOOD_BOARD), "after_path": str(GOOD_BOARD)})]
        )
        self.assertEqual(len(messages), 1)
        result = messages[0]["result"]
        self.assertFalse(result["isError"])
        payload = json.loads(_result_text(messages[0]))
        self.assertTrue(payload["zeroed"])
        self.assertTrue(payload["scoped_zeroed"])
        self.assertEqual(payload["resolved"], [])
        self.assertEqual(payload["remaining"], [])
        self.assertEqual(payload["new"], [])

    def test_verify_fix_resolved_and_scope_session(self) -> None:
        messages = _run_session(
            [
                _call(120, "verify_fix", {"before_path": str(SILK_OVER_PAD), "after_path": str(GOOD_BOARD)}),
                _call(
                    121,
                    "verify_fix",
                    {
                        "before_path": str(SILK_OVER_PAD),
                        "after_path": str(SILK_OVER_PAD),
                        "scope": {"rule_ids": ["E004"]},
                    },
                ),
                _call(
                    122,
                    "verify_fix",
                    {
                        "before_path": str(SILK_OVER_PAD),
                        "after_path": str(SILK_OVER_PAD),
                        "scope": {"rule_ids": ["W001"]},
                    },
                ),
            ]
        )
        by_id = _by_id(messages)
        self.assertFalse(by_id[120]["result"]["isError"])
        payload = json.loads(_result_text(by_id[120]))
        self.assertTrue(any(f["rule_id"] == "W001" for f in payload["resolved"]))
        self.assertTrue(payload["zeroed"])
        # 未修复但 scope 只看 E004 → scoped_zeroed=true，isError=false。
        self.assertFalse(by_id[121]["result"]["isError"])
        self.assertTrue(json.loads(_result_text(by_id[121]))["scoped_zeroed"])
        # scope 命中 W001 且未修复 → isError=true。
        self.assertTrue(by_id[122]["result"]["isError"])
        self.assertFalse(json.loads(_result_text(by_id[122]))["scoped_zeroed"])

    def test_fix_tools_error_paths(self) -> None:
        missing = REPO_ROOT / "tests" / "fixtures" / "no-such-project"
        messages = _run_session(
            [
                _call(130, "suggest_fixes", {}),
                _call(131, "suggest_fixes", {"project_path": str(SILK_OVER_PAD), "rule_ids": "W001"}),
                _call(132, "suggest_fixes", {"project_path": str(SILK_OVER_PAD), "rule_ids": [1]}),
                _call(133, "verify_fix", {"before_path": str(GOOD_BOARD)}),
                _call(
                    134,
                    "verify_fix",
                    {
                        "before_path": str(GOOD_BOARD),
                        "after_path": str(GOOD_BOARD),
                        "scope": {"bogus": []},
                    },
                ),
                _call(135, "suggest_fixes", {"project_path": str(missing)}),
            ]
        )
        by_id = _by_id(messages)
        self.assertEqual(by_id[130]["error"]["code"], -32602)
        self.assertEqual(by_id[131]["error"]["code"], -32602)
        self.assertEqual(by_id[132]["error"]["code"], -32602)
        self.assertEqual(by_id[133]["error"]["code"], -32602)
        # scope 未知键 → 工具内部 ValueError → isError 文本（而非 JSON-RPC error）。
        self.assertIn("result", by_id[134])
        self.assertTrue(by_id[134]["result"]["isError"])
        self.assertIn("scope", _result_text(by_id[134]))
        self.assertTrue(by_id[135]["result"]["isError"])
        self.assertIn("执行失败", _result_text(by_id[135]))


if __name__ == "__main__":
    unittest.main()
