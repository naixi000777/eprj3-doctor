"""MCP（Model Context Protocol）stdio 服务器。

以逐行 JSON-RPC 2.0 协议把 eprj3-doctor 的体检 / 解析 / 校验 / 规则查询能力
暴露给 AI Agent 宿主（Claude Desktop、Claude Code、DSH 等）：

- stdin 每行一个请求，stdout 每行一个响应（单行 JSON + 换行，立即 flush）；
- stdout 只输出 JSON-RPC 响应，任何日志 / 诊断一律走 stderr；
- 仅依赖 Python 标准库，零第三方依赖。
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import __version__
from .project_parser import parse_eprj3_project
from .rules import run_rules
from .rules_config import DEFAULT_RULES_CONFIG, load_rules_config
from .validator import validate_project_sources

# 支持的 MCP 协议版本；客户端请求版本不在其中时回落到默认版本。
_SUPPORTED_PROTOCOL_VERSIONS = frozenset({"2024-11-05", "2025-03-26", "2025-06-18"})
_DEFAULT_PROTOCOL_VERSION = "2024-11-05"

# JSON-RPC 2.0 标准错误码。
_PARSE_ERROR = -32700
_INVALID_REQUEST = -32600
_METHOD_NOT_FOUND = -32601
_INVALID_PARAMS = -32602


def _text_result(text: str, is_error: bool) -> dict[str, Any]:
    """构造 MCP tools/call 的文本型 result。"""
    return {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }


def _tool_check_project(arguments: dict[str, Any]) -> dict[str, Any]:
    """体检工具：解析工程 → 加载规则配置 → 运行规则，返回 JSON 报告文本。"""
    parsed = parse_eprj3_project(arguments["project_path"])
    cfg = load_rules_config(arguments.get("config_path"))
    report = run_rules(parsed.to_dict(), cfg)
    summary = report["summary"]
    strict = bool(arguments.get("strict", False))
    is_error = summary["error"] > 0 or (strict and summary["warning"] > 0)
    return _text_result(json.dumps(report, ensure_ascii=False), is_error)


def _tool_parse_project(arguments: dict[str, Any]) -> dict[str, Any]:
    """解析工具：返回工程结构化中间 JSON（IR）文本。"""
    parsed = parse_eprj3_project(arguments["project_path"])
    return _text_result(json.dumps(parsed.to_dict(), ensure_ascii=False), False)


def _tool_validate_project(arguments: dict[str, Any]) -> dict[str, Any]:
    """官方校验工具：调用 validate-source.js 批量校验工程源码文件。"""
    target = Path(arguments["project_path"])
    project_dir = target.parent if target.is_file() else target
    lenient = bool(arguments.get("lenient", True))
    try:
        report = validate_project_sources(project_dir, lenient=lenient)
    except (FileNotFoundError, RuntimeError) as exc:
        hint = (
            "validate_project 依赖 Node.js 与官方 validate-source.js 校验脚本："
            "请安装 Node.js 并确保 node 在 PATH 中，再通过环境变量 EPRJ3_VALIDATE_SOURCE_JS "
            "指定脚本路径，或将 easyeda-format-skill 仓库放在本仓库同级目录。"
        )
        return _text_result(f"validate_project 执行失败：{exc}\n{hint}", True)
    return _text_result(json.dumps(report, ensure_ascii=False), not report["ok"])


def _tool_list_rules(arguments: dict[str, Any]) -> dict[str, Any]:
    """规则查询工具：返回默认规则配置 JSON 文本。"""
    return _text_result(json.dumps(DEFAULT_RULES_CONFIG, ensure_ascii=False), False)


# 工具定义（tools/list 返回）与处理器映射。inputSchema 均为
# type=object + additionalProperties:false 的 JSON Schema。
_TOOLS: list[dict[str, Any]] = [
    {
        "name": "check_project",
        "description": (
            "对嘉立创 EDA 专业版 .eprj3 工程执行 8 项离线体检（悬空网络/引脚、位号重复缺失、"
            "封装缺失、丝印压焊盘、走线宽度与电流、BOM 与 LCSC C 号、原理图↔PCB 位号一致性、"
            "板框缺失），"
            "返回完整 JSON 体检报告（summary/findings/bom）。"
            "project_path 必填：.eprj3 工程目录或 .eprj3 索引文件路径；"
            "config_path 可选：自定义规则配置 JSON 文件路径，省略用默认规则；"
            "strict 可选：为 true 时存在 warning 也判定 isError。"
            "存在 error（或 strict 下存在 warning）时 isError 为 true。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string",
                    "description": ".eprj3 工程目录或 .eprj3 索引文件路径",
                },
                "config_path": {
                    "type": "string",
                    "description": "自定义规则配置文件路径（JSON），省略使用默认规则",
                },
                "strict": {
                    "type": "boolean",
                    "description": "严格模式：存在 warning 也标记 isError（默认 false）",
                },
            },
            "required": ["project_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "parse_project",
        "description": (
            "离线解析 .eprj3 工程，返回结构化中间 JSON（IR，schema_version 为 "
            "eprj3-doctor.ir/v1），含原理图页、器件、引脚、网络、PCB 焊盘/走线/丝印等，"
            "供后续分析或自定义规则使用。project_path 必填：.eprj3 工程目录或索引文件路径。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string",
                    "description": ".eprj3 工程目录或 .eprj3 索引文件路径",
                },
            },
            "required": ["project_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "validate_project",
        "description": (
            "使用嘉立创官方 format-skill 的 validate-source.js 对工程内全部 "
            ".esch2/.epcb2/.epan2 源码文件做整文件格式校验，返回 JSON 校验报告。"
            "需要 Node.js 与官方校验脚本（环境变量 EPRJ3_VALIDATE_SOURCE_JS 或同级 "
            "easyeda-format-skill 仓库），缺失时返回 isError 与安装提示。"
            "project_path 必填：工程目录或索引文件路径；"
            "lenient 可选：为 true（默认）时缺失必填字段降级为 warning。"
            "报告 ok 为 false 时 isError 为 true。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string",
                    "description": ".eprj3 工程目录或 .eprj3 索引文件路径",
                },
                "lenient": {
                    "type": "boolean",
                    "description": "将缺失必填字段降级为 warning（默认 true）",
                },
            },
            "required": ["project_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_rules",
        "description": (
            "返回当前默认体检规则配置 JSON（rules 键下按规则名组织，含 id/name/enabled/"
            "severity 及各规则阈值参数），可用于了解规则含义或作为自定义 config_path 的基底。"
            "无参数。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
]

_TOOL_HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "check_project": _tool_check_project,
    "parse_project": _tool_parse_project,
    "validate_project": _tool_validate_project,
    "list_rules": _tool_list_rules,
}

_TOOLS_BY_NAME: dict[str, dict[str, Any]] = {tool["name"]: tool for tool in _TOOLS}


def _success_response(msg_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    """构造 JSON-RPC 成功响应。"""
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _error_response(msg_id: Any, code: int, message: str) -> dict[str, Any]:
    """构造 JSON-RPC 错误响应。"""
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def _matches_json_type(value: Any, expected: str) -> bool:
    """按 inputSchema 的 type 字段做轻量参数类型检查。"""
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    return True


def _validate_tool_arguments(name: str, arguments: dict[str, Any]) -> str | None:
    """校验工具参数；合法返回 None，否则返回错误说明（-32602）。"""
    schema = _TOOLS_BY_NAME[name]["inputSchema"]
    missing = [key for key in schema.get("required", []) if key not in arguments]
    if missing:
        return f"工具 {name} 缺少必填参数: {', '.join(missing)}"
    properties = schema.get("properties", {})
    for key, value in arguments.items():
        prop = properties.get(key)
        if prop is None:
            return f"工具 {name} 不接受未知参数: {key}"
        expected = prop.get("type")
        if expected and not _matches_json_type(value, expected):
            return f"工具 {name} 参数 {key} 类型应为 {expected}"
    return None


def _handle_initialize(params: dict[str, Any]) -> dict[str, Any]:
    """处理 initialize：协商协议版本并声明服务器能力。"""
    requested = params.get("protocolVersion")
    if isinstance(requested, str) and requested in _SUPPORTED_PROTOCOL_VERSIONS:
        version = requested
    else:
        version = _DEFAULT_PROTOCOL_VERSION
    return {
        "protocolVersion": version,
        "capabilities": {"tools": {}},
        "serverInfo": {"name": "eprj3-doctor", "version": __version__},
    }


def _handle_tools_call(msg_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    """处理 tools/call：参数问题返回 JSON-RPC 错误，工具内部异常转为 isError 结果。"""
    name = params.get("name")
    if not isinstance(name, str) or name not in _TOOL_HANDLERS:
        return _error_response(msg_id, _INVALID_PARAMS, f"未知工具: {name!r}")
    arguments = params.get("arguments", {})
    if not isinstance(arguments, dict):
        return _error_response(msg_id, _INVALID_PARAMS, "arguments 必须是 JSON 对象")
    problem = _validate_tool_arguments(name, arguments)
    if problem is not None:
        return _error_response(msg_id, _INVALID_PARAMS, problem)
    try:
        result = _TOOL_HANDLERS[name](arguments)
    except Exception as exc:  # noqa: BLE001 - 工具异常按 MCP 约定转为 isError 文本
        result = _text_result(f"工具 {name} 执行失败：{type(exc).__name__}: {exc}", True)
    return _success_response(msg_id, result)


def _handle_message(message: Any) -> dict[str, Any] | None:
    """处理单条 JSON-RPC 消息；返回响应 dict，通知类消息返回 None。"""
    if not isinstance(message, dict):
        return _error_response(None, _INVALID_REQUEST, "请求必须是 JSON 对象")

    msg_id = message.get("id")
    has_id = "id" in message
    method = message.get("method")
    if not isinstance(method, str):
        if has_id:
            return _error_response(msg_id, _INVALID_REQUEST, "缺少 method 字段")
        return None

    # 通知（notifications/*）一律不回响应。
    if method.startswith("notifications/"):
        return None

    params = message.get("params", {})
    if not isinstance(params, dict):
        if has_id:
            return _error_response(msg_id, _INVALID_PARAMS, "params 必须是 JSON 对象")
        return None

    if method == "initialize":
        response = _success_response(msg_id, _handle_initialize(params))
    elif method == "ping":
        response = _success_response(msg_id, {})
    elif method == "tools/list":
        response = _success_response(msg_id, {"tools": _TOOLS})
    elif method == "tools/call":
        response = _handle_tools_call(msg_id, params)
    else:
        if has_id:
            return _error_response(msg_id, _METHOD_NOT_FOUND, f"未知方法: {method}")
        return None

    # 无 id 的请求按通知处理：执行但不回响应。
    return response if has_id else None


def _reconfigure_stdio() -> None:
    """将 stdin/stdout/stderr 统一为 UTF-8，避免 Windows 控制台 GBK 乱码。"""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def _write_response(response: dict[str, Any]) -> None:
    """把响应写成单行 JSON + 换行并立即 flush；stdout 只允许 JSON-RPC 响应。"""
    sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def serve_stdio() -> int:
    """MCP stdio 主循环：逐行读 stdin，逐行写 stdout，EOF 时返回 0。"""
    _reconfigure_stdio()
    print(
        f"eprj3-doctor MCP stdio 服务器已启动（version {__version__}，协议 {_DEFAULT_PROTOCOL_VERSION}）",
        file=sys.stderr,
        flush=True,
    )
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            _write_response(_error_response(None, _PARSE_ERROR, f"JSON 解析失败: {exc.msg}"))
            continue
        response = _handle_message(message)
        if response is not None:
            _write_response(response)
    return 0
