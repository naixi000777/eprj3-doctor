"""体检报告格式化模块：终端彩色输出、JSON 报告与 Markdown 报告。"""

from __future__ import annotations

import json
from typing import Any


def _ansi(text: str, code: str, use_color: bool) -> str:
    if not use_color:
        return text
    return f"\033[{code}m{text}\033[0m"


def _fmt_location(loc: dict[str, Any]) -> str:
    parts: list[str] = []
    if loc.get("designator"):
        parts.append(f"位号={loc['designator']}")
    if loc.get("net_name"):
        parts.append(f"网络={loc['net_name']}")
    if loc.get("x_mm") is not None and loc.get("y_mm") is not None:
        parts.append(f"坐标=({loc['x_mm']:.3f}, {loc['y_mm']:.3f})mm")
    if loc.get("file"):
        line = loc.get("line")
        parts.append(f"{loc['file']}:{line}" if line else str(loc["file"]))
    return " | ".join(parts) if parts else "-"


def render_terminal_report(report: dict[str, Any], *, use_color: bool = True) -> str:
    """生成终端可读（支持 ANSI 彩色）体检报告。"""
    proj = report.get("project", {})
    summary = report.get("summary", {})
    findings = report.get("findings", [])
    bom = report.get("bom", [])

    lines: list[str] = []
    title = f"eprj3-doctor 工程体检报告 - {proj.get('name', 'unknown')}"
    lines.append(_ansi(title, "1;36", use_color))
    lines.append(
        f"总问题: {summary.get('total_findings', 0)} "
        f"({_ansi('error=' + str(summary.get('error', 0)), '31', use_color)}, "
        f"{_ansi('warning=' + str(summary.get('warning', 0)), '33', use_color)}, "
        f"info={summary.get('info', 0)})"
    )

    if not findings:
        lines.append(_ansi("✔ 所有已启用体检项均通过，未发现异常。", "32", use_color))
    else:
        lines.append("")
        for idx, item in enumerate(findings, start=1):
            sev = str(item.get("severity", "info")).upper()
            sev_color = "31" if sev == "ERROR" else ("33" if sev == "WARNING" else "36")
            badge = _ansi(f"[{sev}][{item.get('rule_id')}]", sev_color, use_color)
            lines.append(f"{idx}. {badge} {item.get('message')}")
            lines.append(f"   {_ansi('定位:', '90', use_color)} {_fmt_location(item.get('location') or {})}")

    if bom:
        lines.append("")
        lines.append(_ansi(f"BOM 汇总（{len(bom)} 种物料）:", "1", use_color))
        for b in bom:
            lcsc = b.get("lcsc_part") or _ansi("缺失", "33", use_color)
            des_str = ", ".join(b.get("designators") or [])
            lines.append(f"  - {b.get('device_title')} | 数量={b.get('quantity')} | LCSC={lcsc} | 位号={des_str}")

    ai = report.get("ai_analysis")
    if ai is not None:
        lines.append("")
        lines.append(_ansi(f"AI 诊断建议（模型：{ai.get('model') or '未知'}）:", "1;35", use_color))
        if ai.get("error"):
            lines.append(_ansi(f"AI 诊断失败：{ai['error']}", "33", use_color))
            lines.append("（静态体检结论不受影响，以上文规则引擎结果为准。）")
        else:
            content = str(ai.get("content") or "").strip()
            lines.append(content or "（模型未返回内容）")

    cov = report.get("coverage")
    if cov is not None:
        status = str(cov.get("coverage_status", "MINIMAL"))
        color = {"FULL": "32", "PARTIAL": "33", "MINIMAL": "31"}.get(status, "36")
        unknown = sum(cov.get("unknown_record_types", {}).values())
        lines.append("")
        lines.append(
            f"{_ansi('覆盖率:', '1', use_color)} {_ansi(status, color, use_color)} "
            f"(unknown={unknown}, skipped={cov.get('skipped_objects_count', 0)}, "
            f"warnings={cov.get('parse_warnings_count', 0)}; "
            f"文档 {cov.get('documents_parsed', 0)}/{cov.get('documents_discovered', 0)})"
        )

    return "\n".join(lines)


def _coverage_markdown_lines(cov: dict[str, Any]) -> list[str]:
    """把 coverage 节渲染为 Markdown 行（含有效配置与规则覆盖表）。"""
    ec = cov.get("effective_config", {})
    unknown = cov.get("unknown_record_types", {})
    skipped = cov.get("skipped_objects", [])
    lines: list[str] = [
        "",
        "## 覆盖率与有效配置",
        "",
        f"- **覆盖状态**：{cov.get('coverage_status', 'MINIMAL')}",
        f"- **文档**：解析 {cov.get('documents_parsed', 0)} / 发现 {cov.get('documents_discovered', 0)}",
        f"- **记录**：识别 {cov.get('records_recognized', 0)} / 遇到 {cov.get('records_encountered', 0)}"
        f"（head 解析错误 {cov.get('head_parse_error_records', 0)}，删除 {cov.get('deleted_records', 0)}，"
        f"覆盖 {cov.get('overridden_records', 0)}）",
        f"- **解析告警**：{cov.get('parse_warnings_count', 0)}",
        f"- **跳过/降级对象**：{cov.get('skipped_objects_count', 0)}",
    ]
    if unknown:
        detail = "、".join(f"`{t}`×{n}" for t, n in sorted(unknown.items()))
        lines.append(f"- **未知记录类型**：{detail}")
    else:
        lines.append("- **未知记录类型**：无")

    lines.extend(["", "### 有效配置", ""])
    lines.append(f"- **profile**：{ec.get('profile') or '无'}")
    lines.append(f"- **来源链**：{' → '.join(ec.get('sources', []))}")
    lines.append(f"- **sha256**：`{ec.get('sha256', '')}`")
    disabled = ec.get("disabled_rules", [])
    lines.append(f"- **关闭规则**：{'、'.join(disabled) if disabled else '无'}")

    if skipped:
        lines.extend(["", "### 跳过/降级对象", "", "| 原因 | 文件 | 行号 | 对象 ID |", "| --- | --- | --- | --- |"])
        for s in skipped:
            lines.append(
                f"| {s.get('reason', '')} | {s.get('file') or '-'} | "
                f"{s.get('line') if s.get('line') is not None else '-'} | {s.get('object_id') or '-'} |"
            )

    lines.extend(["", "### 规则覆盖", "", "| 规则 | ID | 状态 | 检查对象数 | 原因 |", "| --- | --- | --- | --- | --- |"])
    for key, r in cov.get("rules", {}).items():
        lines.append(
            f"| {key} | {r.get('rule_id', '')} | {r.get('status', '')} | "
            f"{r.get('objects_checked', 0)} | {r.get('reason', '')} |"
        )
    return lines


def render_markdown_report(report: dict[str, Any]) -> str:
    """生成 Markdown 格式体检报告。"""
    proj = report.get("project", {})
    summary = report.get("summary", {})
    findings = report.get("findings", [])
    bom = report.get("bom", [])

    status = "通过 (PASS)" if summary.get("passed") else "未通过 (FAIL)"
    lines: list[str] = [
        f"# eprj3-doctor 工程体检报告：{proj.get('name', 'unknown')}",
        "",
        f"- **结论**：{status}",
        f"- **总问题数**：{summary.get('total_findings', 0)}（Error: {summary.get('error', 0)}，Warning: {summary.get('warning', 0)}，Info: {summary.get('info', 0)}）",
        "",
        "## 问题明细",
        "",
    ]

    if not findings:
        lines.append("未发现体检问题。")
    else:
        lines.append("| 严重度 | 规则 | 问题描述 | 位号 | 网络 | 坐标 (mm) | 文件与行号 |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for item in findings:
            loc = item.get("location") or {}
            coord = (
                f"({loc['x_mm']:.3f}, {loc['y_mm']:.3f})"
                if loc.get("x_mm") is not None and loc.get("y_mm") is not None
                else "-"
            )
            file_loc = f"`{loc['file']}:{loc['line']}`" if loc.get("file") and loc.get("line") else (loc.get("file") or "-")
            lines.append(
                f"| {str(item.get('severity', '')).upper()} | `{item.get('rule_id')}` {item.get('rule_name')} | "
                f"{item.get('message')} | {loc.get('designator') or '-'} | {loc.get('net_name') or '-'} | "
                f"{coord} | {file_loc} |"
            )

    lines.extend(["", "## BOM 汇总", ""])
    if not bom:
        lines.append("无 BOM 器件记录。")
    else:
        lines.append("| 器件型号 | 规格值 | LCSC C 号 | 数量 | 位号 |")
        lines.append("| --- | --- | --- | --- | --- |")
        for b in bom:
            lines.append(
                f"| {b.get('device_title') or '-'} | {b.get('value') or '-'} | "
                f"{b.get('lcsc_part') or '缺失'} | {b.get('quantity', 0)} | "
                f"{', '.join(b.get('designators') or [])} |"
            )

    cov = report.get("coverage")
    if cov is not None:
        lines.extend(_coverage_markdown_lines(cov))

    ai = report.get("ai_analysis")
    if ai is not None:
        lines.extend(["", f"## AI 诊断建议（模型：{ai.get('model') or '未知'}）", ""])
        if ai.get("error"):
            lines.append(f"AI 诊断调用失败：{ai['error']}")
            lines.append("")
            lines.append("> 静态体检结论不受影响，以上文规则引擎结果为准。")
        else:
            lines.append(str(ai.get("content") or "（模型未返回内容）"))

    return "\n".join(lines) + "\n"


def render_json_report(report: dict[str, Any], *, indent: int = 2) -> str:
    """序列化结构化 JSON 体检报告。"""
    return json.dumps(report, ensure_ascii=False, indent=indent)


# ---------------------------------------------------------------------------
# 面向机器的紧凑 JSON（RC2 P0-2）：稳定 fid 引用 + 修复风险 + 建议下一步 + 分页
# ---------------------------------------------------------------------------

# 规则 → 建议下一步（粗粒度指引；可执行参数与 safe/manual 分级以 suggest_fixes 为准）。
_NEXT_STEP: dict[str, tuple[str, str]] = {
    "E001": ("确认电气意图后连接引脚/网络，或确认无需连接并放置 NC 标记", "manual"),
    "E002": ("分配/重命名位号，并同步原理图与 PCB（避免引入 E005）", "manual"),
    "E003": ("为器件绑定有效封装，确认引脚映射后同步到 PCB", "manual"),
    "E004": ("按载流要求加宽走线至最小线宽", "safe"),
    "E005": ("执行『设计→更新/同步到 PCB』，统一两侧位号后重新同步", "manual"),
    "E006": ("复核 LINE↔LINE 铜边间距（窄口径离线预检查，不替代完整 DRC）", "manual"),
    "W001": ("平移丝印避开焊盘并回到板框内", "safe"),
    "W002": ("绑定有效 LCSC C 号，或确认该器件不入库", "manual"),
    "W003": ("在板框层绘制闭合板框", "manual"),
    "W004": ("复核同心圆形孔环（窄口径预检查）", "manual"),
    "W005": ("统计建议：确认相关网络的测试点覆盖（info，不阻断）", "manual"),
}


def page_findings(
    report: dict[str, Any],
    *,
    limit: int | None = None,
    offset: int = 0,
    rule_id: str | None = None,
    severity: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """对 findings 做按需过滤 + 分页，返回 (本页 findings, 分页元数据)。

    summary 始终基于全量 findings（不受分页影响）；分页只裁剪明细列表。
    limit=None 表示不限（向后兼容）；给定 limit 时超出部分 truncated=True 并给出 next_offset。
    """
    findings = report.get("findings", [])
    filtered = [
        f for f in findings
        if (rule_id is None or f.get("rule_id") == rule_id)
        and (severity is None or f.get("severity") == severity)
    ]
    total = len(filtered)
    offset = max(0, int(offset))
    if limit is None:
        page = filtered[offset:]
        next_offset = None
        truncated = offset > 0
    else:
        limit = max(0, int(limit))
        page = filtered[offset:offset + limit]
        next_offset = offset + limit if offset + limit < total else None
        truncated = next_offset is not None
    meta = {
        "total": total,
        "returned": len(page),
        "offset": offset,
        "limit": limit,
        "next_offset": next_offset,
        "truncated": truncated,
        "filter": {"rule_id": rule_id, "severity": severity},
    }
    return page, meta


def render_compact_json(
    report: dict[str, Any],
    *,
    limit: int | None = None,
    offset: int = 0,
    rule_id: str | None = None,
    severity: str | None = None,
    indent: int | None = None,
) -> str:
    """面向机器的紧凑 JSON：status 区分业务状态，finding 带稳定 fid/修复风险/建议下一步，附分页元数据。

    业务发现问题（status=findings）与工具执行异常（MCP isError + error_kind=execution_error）明确区分。
    """
    from .fix_contract import finding_fid

    summary = report.get("summary", {})
    cov = report.get("coverage") or {}
    page, meta = page_findings(report, limit=limit, offset=offset, rule_id=rule_id, severity=severity)
    compact_findings: list[dict[str, Any]] = []
    for f in page:
        loc = f.get("location") or {}
        rid = f.get("rule_id")
        step, risk = _NEXT_STEP.get(rid, ("人工审阅该 finding 并决定处理方式", "manual"))
        compact_findings.append({
            "fid": finding_fid(f),
            "rule_id": rid,
            "severity": f.get("severity"),
            "designator": loc.get("designator"),
            "net_name": loc.get("net_name"),
            "file": loc.get("file"),
            "line": loc.get("line"),
            "x_mm": loc.get("x_mm"),
            "y_mm": loc.get("y_mm"),
            "message": f.get("message"),
            "fix_risk": risk,
            "next_step": step,
        })
    has_problem = summary.get("error", 0) > 0 or summary.get("warning", 0) > 0
    payload = {
        "schema_version": "eprj3-doctor.compact/v1",
        "project": {
            "name": report.get("project", {}).get("name"),
            "format": report.get("project", {}).get("format"),
        },
        "status": "findings" if has_problem else "ok",
        "summary": summary,
        "coverage_status": cov.get("coverage_status"),
        "findings": compact_findings,
        "findings_pagination": meta,
        "next_actions": [
            "suggest_fixes：获取可执行修复动作与 safe/manual 分级",
            "apply-fix：仅对独立工程副本执行 safe 动作（强制备份/副本输出）",
            "verify_fix：修复后独立验收（目标化 scope 传真实位号/规则）",
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=indent)
