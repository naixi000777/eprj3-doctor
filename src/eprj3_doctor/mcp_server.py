"""MCP（Model Context Protocol）stdio 服务器。

以逐行 JSON-RPC 2.0 协议把 eprj3-doctor 的体检 / 解析 / 校验 / 规则查询能力
以及「查 → 改 → 验」修复建议 / 修复复检能力暴露给 AI Agent 宿主
（Claude Desktop、Claude Code、DSH、嘉立创 Agent 等）：

- stdin 每行一个请求，stdout 每行一个响应（单行 JSON + 换行，立即 flush）；
- stdout 只输出 JSON-RPC 响应，任何日志 / 诊断一律走 stderr；
- 全部工具只读工程文件，绝不写盘；修复写操作只发生在 Agent 侧 EDA CLI；
- 仅依赖 Python 标准库，零第三方依赖。
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import __version__
from . import fix_contract
from .coverage import build_coverage
from .project_parser import parse_eprj3_project
from .rules import run_rules
from .rules_config import DEFAULT_RULES_CONFIG, PROFILES, load_rules_config
from .validator import validate_project_sources

# 支持的 MCP 协议版本；客户端请求版本不在其中时回落到默认版本。
_SUPPORTED_PROTOCOL_VERSIONS = frozenset({"2024-11-05", "2025-03-26", "2025-06-18"})
_DEFAULT_PROTOCOL_VERSION = "2024-11-05"

# JSON-RPC 2.0 标准错误码。
_PARSE_ERROR = -32700
_INVALID_REQUEST = -32600
_METHOD_NOT_FOUND = -32601
_INVALID_PARAMS = -32602

# 只读安全护栏：单文件上限 64MB；可选允许根列表环境变量（os.pathsep 分隔）。
_MAX_FILE_BYTES = 64 * 1024 * 1024
_ALLOWED_ROOTS_ENV = "EPRJ3_MCP_ALLOWED_ROOTS"


def _allowed_roots() -> list[Path]:
    """解析 EPRJ3_MCP_ALLOWED_ROOTS（os.pathsep 分隔）为绝对根列表；未设置返回空（不限）。"""
    roots: list[Path] = []
    for part in os.environ.get(_ALLOWED_ROOTS_ENV, "").split(os.pathsep):
        part = part.strip()
        if part:
            roots.append(Path(part).resolve())
    return roots


def _is_within(target: Path, root: Path) -> bool:
    try:
        target.relative_to(root)
        return True
    except ValueError:
        return False


def _guard_project_path(path_str: Any) -> Path:
    """全工具统一入口只读护栏：符号链接解析后越界拒绝、单文件 >64MB 拒绝。

    工程文本一律按数据解析，绝不作为指令执行。返回解析后的绝对路径供后续只读解析。
    """
    if not isinstance(path_str, str) or not path_str.strip():
        raise ValueError("工程路径必须是非空字符串")
    target = Path(path_str).resolve()  # 解析符号链接，防止借链接越界
    roots = _allowed_roots()
    if roots and not any(_is_within(target, r) for r in roots):
        raise ValueError(f"工程路径越界：{target} 不在 {_ALLOWED_ROOTS_ENV} 允许根内")
    if target.is_file():
        if target.stat().st_size > _MAX_FILE_BYTES:
            raise ValueError(f"文件超过 64MB 上限：{target}")
    elif target.is_dir():
        for dirpath, _dirnames, filenames in os.walk(target, followlinks=False):
            for name in filenames:
                fp = Path(dirpath) / name
                try:
                    if fp.stat().st_size > _MAX_FILE_BYTES:
                        raise ValueError(f"文件超过 64MB 上限：{fp}")
                except OSError:
                    continue
    return target


def _text_result(text: str, is_error: bool, structured: dict[str, Any] | None = None) -> dict[str, Any]:
    """构造 MCP tools/call result：text 内容（向后兼容）+ 可选 structuredContent（RC2 P0-2）。

    业务结果带 structuredContent（与 outputSchema 对应）；工具执行异常仅 text+isError、
    不带 structuredContent，据此与业务发现问题明确区分。
    """
    result: dict[str, Any] = {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }
    if structured is not None:
        result["structuredContent"] = structured
    return result


def _tool_check_project(arguments: dict[str, Any]) -> dict[str, Any]:
    """体检工具：解析工程 → 加载规则配置 → 运行规则，返回 JSON 报告文本。"""
    project_path = _guard_project_path(arguments["project_path"])
    config_path = arguments.get("config_path")
    if config_path is not None:
        config_path = str(_guard_project_path(config_path))
    parsed = parse_eprj3_project(project_path)
    cfg = load_rules_config(
        config_path,
        profile=arguments.get("profile"),
        project_dir=parsed.project_dir,
    )
    ir = parsed.to_dict()
    report = run_rules(ir, cfg)
    report["coverage"] = build_coverage(
        ir, cfg, report, profile=arguments.get("profile"), config_path=config_path
    )
    summary = report["summary"]
    strict = bool(arguments.get("strict", False))
    is_error = summary["error"] > 0 or (strict and summary["warning"] > 0)
    limit = arguments.get("limit")
    offset = arguments.get("offset", 0)
    rule_id = arguments.get("rule_id")
    severity = arguments.get("severity")
    if arguments.get("compact"):
        from .reporter import render_compact_json

        text = render_compact_json(
            report, limit=limit, offset=offset, rule_id=rule_id, severity=severity
        )
        return _text_result(text, is_error, json.loads(text))
    if limit is not None or offset or rule_id or severity:
        from .reporter import page_findings

        page, meta = page_findings(report, limit=limit, offset=offset, rule_id=rule_id, severity=severity)
        report["findings"] = page
        report["findings_pagination"] = meta
    return _text_result(json.dumps(report, ensure_ascii=False), is_error, report)


def _tool_parse_project(arguments: dict[str, Any]) -> dict[str, Any]:
    """解析工具：返回工程结构化中间 JSON（IR）文本。"""
    parsed = parse_eprj3_project(_guard_project_path(arguments["project_path"]))
    ir = parsed.to_dict()
    sections = arguments.get("sections")
    if sections:
        ir = {k: v for k, v in ir.items() if k in set(sections) or k in ("schema_version", "project")}
    return _text_result(json.dumps(ir, ensure_ascii=False), False, ir)


def _tool_validate_project(arguments: dict[str, Any]) -> dict[str, Any]:
    """官方校验工具：调用 validate-source.js 批量校验工程源码文件。"""
    target = _guard_project_path(arguments["project_path"])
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
    return _text_result(json.dumps(report, ensure_ascii=False), not report["ok"], report)


def _tool_list_rules(arguments: dict[str, Any]) -> dict[str, Any]:
    """规则查询工具：返回规则配置 JSON 文本（可选 profile 解析后的生效配置）。"""
    cfg = load_rules_config(profile=arguments.get("profile"))
    return _text_result(json.dumps(cfg, ensure_ascii=False), False, cfg)


def _tool_suggest_fixes(arguments: dict[str, Any]) -> dict[str, Any]:
    """修复建议工具：parse + run_rules（默认配置）→ 确定性修复动作列表（只读）。"""
    parsed = parse_eprj3_project(_guard_project_path(arguments["project_path"]))
    ir = parsed.to_dict()
    report = run_rules(
        ir,
        load_rules_config(
            profile=arguments.get("profile"), project_dir=parsed.project_dir
        ),
    )
    actions = fix_contract.suggest_fixes(report, ir)
    rule_ids = arguments.get("rule_ids")
    if rule_ids is not None:
        allowed = set(rule_ids)
        actions = [a for a in actions if a["rule_id"] in allowed]
    summary = {
        "total_actions": len(actions),
        "safe": sum(1 for a in actions if a["risk_level"] == "safe"),
        "manual": sum(1 for a in actions if a["risk_level"] == "manual"),
        "report": report["summary"],
    }
    payload = {"actions": actions, "summary": summary}
    return _text_result(json.dumps(payload, ensure_ascii=False), False, payload)


def _verification_context(
    cfg: dict[str, Any], report: dict[str, Any], profile: str | None
) -> dict[str, Any]:
    """构造单侧验证上下文：有效配置 sha256 + enabled 规则集 + profile + 覆盖度（缺失容忍 None）。"""
    cov = report.get("coverage")
    if not isinstance(cov, dict):
        cov = {}
    # rules_executed：优先取覆盖度披露的计数；否则从逐规则状态（status==executed）推导；缺则 None。
    rules_executed = cov.get("rules_executed")
    if rules_executed is None and isinstance(cov.get("rules"), dict):
        rules_executed = sum(
            1 for r in cov["rules"].values() if isinstance(r, dict) and r.get("status") == "executed"
        )
    return {
        "config_sha256": hashlib.sha256(
            json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
        "enabled_rules": sorted(
            k for k, v in cfg.get("rules", {}).items() if isinstance(v, dict) and v.get("enabled", True)
        ),
        "profile": profile,
        "coverage_status": cov.get("coverage_status"),
        "rules_executed": rules_executed,
        "documents_parsed": cov.get("documents_parsed"),
    }


def _tool_verify_fix(arguments: dict[str, Any]) -> dict[str, Any]:
    """修复验收工具：两侧各自 parse + run_rules + 语义 Diff + 上下文一致性 → 四态 verdict（只读）。"""
    before_path = _guard_project_path(arguments["before_path"])
    after_path = _guard_project_path(arguments["after_path"])
    before_parsed = parse_eprj3_project(before_path)
    after_parsed = parse_eprj3_project(after_path)
    before_ir = before_parsed.to_dict()
    after_ir = after_parsed.to_dict()
    profile = arguments.get("profile")
    cfg_before = load_rules_config(profile=profile, project_dir=before_parsed.project_dir)
    cfg_after = load_rules_config(profile=profile, project_dir=after_parsed.project_dir)
    before_report = run_rules(before_ir, cfg_before)
    after_report = run_rules(after_ir, cfg_after)
    before_report["coverage"] = build_coverage(before_ir, cfg_before, before_report, profile=profile)
    after_report["coverage"] = build_coverage(after_ir, cfg_after, after_report, profile=profile)
    scope = arguments.get("scope")
    if scope is not None:
        unknown = set(scope) - {"rule_ids", "designators", "match_mode"}
        if unknown:
            raise ValueError(f"scope 不接受未知键: {', '.join(sorted(unknown))}")
    allowed_changes = arguments.get("allowed_changes")
    if allowed_changes is not None:
        if not isinstance(allowed_changes, list):
            raise ValueError("allowed_changes 必须是对象数组")
        for entry in allowed_changes:
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("object_id"), str)
                or not isinstance(entry.get("fields"), list)
                or not all(isinstance(f, str) for f in entry["fields"])
            ):
                raise ValueError("allowed_changes 每项须为 {object_id:string, fields:[string]}")
    result = fix_contract.verify_fix(
        before_report,
        after_report,
        scope,
        before_ir=before_ir,
        after_ir=after_ir,
        allowed_changes=allowed_changes,
        context_before=_verification_context(cfg_before, before_report, profile),
        context_after=_verification_context(cfg_after, after_report, profile),
    )
    return _text_result(json.dumps(result, ensure_ascii=False), result["verdict"] == "FAIL", result)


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
                "profile": {
                    "type": "string",
                    "enum": sorted(PROFILES),
                    "description": "工艺配置档（jlcpcb-standard/precision/prototype-relaxed），与工程根 .eprj3doctor.json、config_path 按优先级叠加",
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
            "profile 可选：返回该工艺档解析后的生效配置。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "profile": {
                    "type": "string",
                    "enum": sorted(PROFILES),
                    "description": "可选工艺配置档，返回解析后的生效规则配置",
                },
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "suggest_fixes",
        "description": (
            "对 .eprj3 工程执行体检并生成确定性结构化修复建议（纯几何/集合运算，不调用 AI）。"
            "只读安全声明：本工具只读取工程文件，绝不修改任何文件；修复写操作只发生在 Agent 侧"
            "嘉立创 EDA CLI。返回 JSON {actions:[...], summary}，每个动作含 action_id/rule_id/"
            "severity/risk_level/action/target/params/expected_effect/precondition/verify_hint。"
            "risk_level 语义：safe=参数齐全、可由 Agent 自动执行（仍建议先备份工程）；"
            "manual=必须人工决策（弹窗询问用户），不得自动执行。"
            "project_path 必填：.eprj3 工程目录或索引文件路径；"
            "rule_ids 可选：字符串数组，仅返回这些规则 id（如 [\"W001\",\"E004\"]）的建议。"
            "无问题时 actions 为空列表且 isError=false。执行修复后请用 verify_fix 复检归零。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string",
                    "description": ".eprj3 工程目录或 .eprj3 索引文件路径",
                },
                "rule_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "可选过滤：仅返回这些规则 id（E001-E005/W001-W003）的修复建议",
                },
                "profile": {
                    "type": "string",
                    "enum": sorted(PROFILES),
                    "description": "工艺配置档，与工程根 .eprj3doctor.json 按优先级叠加",
                },
            },
            "required": ["project_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "verify_fix",
        "description": (
            "工程语义 Diff 与修复验收（Verified Fix）：对比修复前后两个 .eprj3 工程快照，"
            "两侧各自重新解析、按各自工程根配置运行规则，并做工程语义 Diff 与验证上下文一致性检查，"
            "独立判断工程是否真被修好，拦截『告警归零但设计改坏』的假修复。"
            "只读安全声明：本工具只读取工程文件，绝不修改任何文件；工程文本一律按数据解析、不作为指令执行；"
            "符号链接解析后越界拒绝，单文件 >64MB 拒绝，可用环境变量 EPRJ3_MCP_ALLOWED_ROOTS 限定允许根。"
            "返回 JSON 含旧字段 {resolved, remaining, new, before_summary, after_summary, zeroed, scoped_zeroed}"
            "（身份键升级为稳定 fid，不含行号/中文 message）与新字段 {verdict, completeness, "
            "verification_context_equal, coverage_regression, semantic_changes, unexpected_changes, "
            "deleted_objects, added_objects, net_topology_equal}；RC2 增 {mode, verdict_reason, no_op, "
            "progress, scope_analysis} 结构化验收信息。"
            "mode=comparison（scope 省略/空，普通工程比较）或 targeted_acceptance（scope 含真实目标）。"
            "指定目标不存在（位号非真实对象/规则未实现）→ FAIL（verdict_reason=scope_target_not_found），"
            "绝不把空命中解释为目标修复成功；scope_analysis 逐目标给出存在性/修改前匹配/进展，"
            "no_op 标识前后实质未变，progress 给出 resolved/remaining/new 计数。"
            "verdict 四态：PASS（归零且无问题）/ PASS_WITH_REMAINING（仍有 remaining 但无硬伤）/ "
            "FAIL（unexpected_changes 非空、new 非空、上下文不等、覆盖度回归、网络拓扑不等、目标不存在或声称修复范围内未归零）/ "
            "INCONCLUSIVE（覆盖范围不足致目标无法验证：coverage_status=MINIMAL 或目标位号板级关联不明；"
            "或目标规则前后均 disabled/na 未实际执行/不适用 verdict_reason=target_rule_disabled/target_rule_na；"
            "或未建模原理图电气变化无法归因）。scope_analysis.targets 含 execution_before/execution_after（executed/na/disabled）。"
            "before_path/after_path 必填：修复前/后工程目录或索引文件路径（可为同一工程的不同备份副本）。"
            "scope 可选对象 {rule_ids:[...], designators:[...], match_mode:any|all}：声称的修复目标；省略/空=普通比较，"
            "含目标=目标化验收（目标不存在或范围内未归零判 FAIL）。默认 match_mode=any 为并集（命中规则或位号任一），"
            "match_mode=all 为交集。区分三概念：fix_performed（修复发生：仅关规则/换Profile/删器件使告警消失=false，"
            "合法修复即使伴随无关风险仍=true，保留 resolved 真实变化）、scope_analysis.target_satisfied（目标满足："
            "须目标真实存在+范围归零+上下文一致+非删器件刷零，配置不一致/无法核验时=false）、verdict（整体验收）。"
            "no_op=true 且 fix_performed=false 为无操作健康态/重复验收，不得表述为『本次修复了问题』。"
            "allowed_changes 可选数组 [{object_id, fields:[...]}]：语义 Diff 白名单，fields 内字段变化不算 "
            "unexpected；fields 含 add/delete 才允许该对象增删，* 通配字段但不含增删。"
            "isError = (verdict == FAIL)。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "before_path": {
                    "type": "string",
                    "description": "修复前 .eprj3 工程目录或索引文件路径",
                },
                "after_path": {
                    "type": "string",
                    "description": "修复后 .eprj3 工程目录或索引文件路径",
                },
                "scope": {
                    "type": "object",
                    "description": "可选复检范围。默认 match_mode=any（并集）：命中 rule_ids 或 designators 任一即在范围内；match_mode=all（交集）：须同时满足已给出的两类条件。注意 {rule_ids:[E005],designators:[R1]} 默认匹配所有 E005 或 R1，而非仅 R1 的 E005。",
                    "properties": {
                        "rule_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "规则 id 列表（如 [\"W001\"]）",
                        },
                        "designators": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "位号列表（如 [\"C1\"]）",
                        },
                        "match_mode": {
                            "type": "string",
                            "enum": ["any", "all"],
                            "description": "any=并集（默认，旧兼容）；all=交集（仅同时命中 rule_ids 与 designators 的问题）",
                        },
                    },
                    "additionalProperties": False,
                },
                "allowed_changes": {
                    "type": "array",
                    "description": "可选语义 Diff 白名单：[{object_id, fields:[...]}]，fields 内字段变化不算 unexpected",
                    "items": {
                        "type": "object",
                        "properties": {
                            "object_id": {
                                "type": "string",
                                "description": "允许变化的对象 id（component/pad/track/silkscreen 等）",
                            },
                            "fields": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "允许的字段名；add/delete 显式允许增删，* 通配字段（不含增删）",
                            },
                        },
                        "required": ["object_id", "fields"],
                        "additionalProperties": False,
                    },
                },
                "profile": {
                    "type": "string",
                    "enum": sorted(PROFILES),
                    "description": "工艺配置档：两侧工程按同一档复检（各自工程根 .eprj3doctor.json 参与叠加）",
                },
            },
            "required": ["before_path", "after_path"],
            "additionalProperties": False,
        },
    },
]

# ---------------------------------------------------------------------------
# RC2 P0-2：outputSchema（structuredContent 形状声明）+ 按需查询/分页输入参数。
# 以注入方式附加，保持工具字面量定义稳定；outputSchema 为成功业务结果形状，
# 工具执行异常仅 text+isError（无 structuredContent），据此区分业务问题与执行异常。
# ---------------------------------------------------------------------------

_OUTPUT_SCHEMAS: dict[str, dict[str, Any]] = {
    "check_project": {
        "type": "object",
        "description": "体检报告（compact=false）或紧凑报告（compact=true，schema_version=eprj3-doctor.compact/v1）。",
        "properties": {
            "schema_version": {"type": "string"},
            "summary": {"type": "object"},
            "findings": {"type": "array", "items": {"type": "object"}},
            "status": {"type": "string", "enum": ["ok", "findings"]},
            "coverage_status": {"type": "string"},
            "findings_pagination": {"type": "object"},
        },
        "required": ["schema_version", "summary", "findings"],
        "additionalProperties": True,
    },
    "parse_project": {
        "type": "object",
        "properties": {"schema_version": {"type": "string"}},
        "required": ["schema_version"],
        "additionalProperties": True,
    },
    "validate_project": {
        "type": "object",
        "properties": {"ok": {"type": "boolean"}},
        "required": ["ok"],
        "additionalProperties": True,
    },
    "list_rules": {
        "type": "object",
        "properties": {"rules": {"type": "object"}},
        "required": ["rules"],
        "additionalProperties": True,
    },
    "suggest_fixes": {
        "type": "object",
        "properties": {
            "actions": {"type": "array", "items": {"type": "object"}},
            "summary": {"type": "object"},
        },
        "required": ["actions", "summary"],
        "additionalProperties": True,
    },
    "verify_fix": {
        "type": "object",
        "properties": {
            "verdict": {"type": "string", "enum": ["PASS", "PASS_WITH_REMAINING", "FAIL", "INCONCLUSIVE"]},
            "verdict_reason": {"type": "string"},
            "mode": {"type": "string", "enum": ["comparison", "targeted_acceptance"]},
            "resolved": {"type": "array"},
            "remaining": {"type": "array"},
            "new": {"type": "array"},
            "scope_analysis": {"type": "object"},
            "no_op": {"type": "boolean"},
            "progress": {"type": "object"},
        },
        "required": ["verdict", "resolved", "remaining", "new"],
        "additionalProperties": True,
    },
}

_EXTRA_INPUT_PROPERTIES: dict[str, dict[str, Any]] = {
    "check_project": {
        "compact": {"type": "boolean", "description": "true=面向机器的紧凑 JSON（fid/修复风险/建议下一步/分页元数据）"},
        "limit": {"type": "integer", "description": "findings 明细每页上限（省略不限；summary 始终全量）"},
        "offset": {"type": "integer", "description": "findings 明细起始偏移（分页）"},
        "rule_id": {"type": "string", "description": "按规则 id 过滤 findings 明细（如 W001）"},
        "severity": {"type": "string", "enum": ["error", "warning", "info"], "description": "按严重度过滤 findings 明细"},
    },
    "parse_project": {
        "sections": {
            "type": "array",
            "items": {"type": "string"},
            "description": "按需返回 IR 顶层节（如 [\"pcb\",\"schematics\"]）；省略返回全量。schema_version/project 恒保留。",
        },
    },
}

for _tool in _TOOLS:
    _name = _tool["name"]
    if _name in _OUTPUT_SCHEMAS:
        _tool["outputSchema"] = _OUTPUT_SCHEMAS[_name]
    for _prop, _schema in _EXTRA_INPUT_PROPERTIES.get(_name, {}).items():
        _tool["inputSchema"]["properties"][_prop] = _schema


_TOOL_HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "check_project": _tool_check_project,
    "parse_project": _tool_parse_project,
    "validate_project": _tool_validate_project,
    "list_rules": _tool_list_rules,
    "suggest_fixes": _tool_suggest_fixes,
    "verify_fix": _tool_verify_fix,
}

_TOOLS_BY_NAME: dict[str, dict[str, Any]] = {tool["name"]: tool for tool in _TOOLS}

# RC3：附加 5 个独立只读设计测试工具（原六工具契约与字面量保持不变）。
from . import mcp_design as _mcp_design

_TOOLS.extend(_mcp_design.DESIGN_TOOLS)
_TOOL_HANDLERS.update(_mcp_design.DESIGN_HANDLERS)
_TOOLS_BY_NAME.update({tool["name"]: tool for tool in _mcp_design.DESIGN_TOOLS})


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
        items = prop.get("items")
        if expected == "array" and isinstance(items, dict) and items.get("type"):
            for idx, item in enumerate(value):
                if not _matches_json_type(item, items["type"]):
                    return f"工具 {name} 参数 {key}[{idx}] 类型应为 {items['type']}"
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
