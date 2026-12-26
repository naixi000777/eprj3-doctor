"""单文件 HTML 工程差异报告渲染器（RC2 P1-4）。

把 fix_contract.verify_fix 的验收结果渲染为**单文件、零第三方依赖、离线可打开**的
中文 HTML 报告：

- 四态 verdict 徽章（PASS / PASS_WITH_REMAINING / FAIL / INCONCLUSIVE，不同颜色）；
- 修复前后统计 + 语义变化对照；突出新增风险 / 删除器件 / 网络拓扑变化；
- 问题定位（file:line）与验证覆盖边界（verification_scope / verification_completeness）；
- 可选 SVG 板级示意简图（板框 bbox + 器件锚点），明确声明未覆盖几何、非完整 PCB 渲染。

安全约定：所有工程内容一律经 html.escape 转义后才进入 HTML/SVG 文本；
输出不含任何 <script>、外部 <link>、CDN 引用或 CSS url()/@import，
工程数据绝不作为活动脚本执行（防注入）。本模块只读、纯标准库。
"""

from __future__ import annotations

import html
import json
from datetime import datetime
from typing import Any

# 四态 verdict → (中文标签, 徽章样式类, 一句话解释)。
_VERDICT_META: dict[str, tuple[str, str, str]] = {
    "PASS": ("通过", "v-pass", "问题已消除，且未发现非预期工程变化。"),
    "PASS_WITH_REMAINING": (
        "通过（有遗留）", "v-pwr", "范围内问题已处理，但仍有遗留问题未消除，需继续跟进。",
    ),
    "FAIL": (
        "未通过", "v-fail", "存在新增风险 / 非预期工程变化 / 验收前提不成立，不能认定修复成功。",
    ),
    "INCONCLUSIVE": (
        "无法判定", "v-inconclusive", "覆盖不足或上下文缺失，无法验证；不得把本判定当作通过。",
    ),
}

# verdict_reason 主因代码 → 中文解释。
_REASON_TEXT: dict[str, str] = {
    "scope_target_not_found": "指定目标不存在（位号非真实对象 / 规则未实现），验收前提无效",
    "scope_unmet": "声称修复的范围内仍有问题未归零",
    "unexpected_changes": "存在白名单外的非预期工程变化",
    "new_findings": "修复后出现新增问题（新增风险）",
    "context_mismatch": "两侧验证上下文不一致（配置 sha256 / 启用规则集不同）",
    "coverage_regression": "覆盖度回归（解析文档数 / 执行规则数减少）",
    "topology_changed": "网络拓扑（连通分区）发生变化且未获白名单允许",
    "coverage_minimal": "覆盖范围不足（coverage_status=MINIMAL），目标无法验证",
    "target_association_unknown": "目标位号落在板级关联不明集合，无法验证",
    "unverified_electrical_changes": "原理图电气记录变化无法归因（保守守护触发）",
    "remaining_out_of_scope": "目标范围内已归零，但范围外仍有遗留问题",
    "remaining_findings": "仍有遗留问题未消除",
    "no_op_clean": "前后工程实质未变且无问题（无操作）",
    "resolved_clean": "问题已消除且无新增风险 / 非预期变化",
    "semantic_verification_required": "缺少 IR 但声明需要语义验证，无法给出结论",
}

# 语义 Diff 类别 → 中文。
_CATEGORY_TEXT: dict[str, str] = {
    "components": "器件",
    "pads": "焊盘",
    "tracks": "走线",
    "silkscreens": "丝印",
    "outlines": "板框",
    "documents": "文档",
    "net_topology": "网络拓扑",
}

# scope 目标状态 → 中文。
_TARGET_STATUS_TEXT: dict[str, str] = {
    "resolved": "已消除",
    "unresolved": "仍未消除",
    "not_found": "目标不存在",
    "no_original_violation": "修改前无违规",
    "unknown_rule": "未知规则",
}

# verification_completeness → 中文。
_COMPLETENESS_TEXT: dict[str, str] = {
    "full": "完整（findings 多集差 + 工程语义 Diff）",
    "findings_only": "仅 findings（未提供 IR，工程语义未验证）",
    "coverage_limited": "覆盖受限（MINIMAL / 板级关联不明）",
    "partial_sch_guarded": "部分（原理图电气守护触发，结论保守）",
    "pcb_full_sch_guarded": "PCB 语义完整对比 + 原理图保守守护",
}

_BRAND_MARK = '<span class="brand-mark" aria-hidden="true"></span>'

_CSS = """
:root{
  color-scheme:light;
  --bg:#fafafa;--surface:#ffffff;--raised:#f4f4f5;--line:rgba(9,9,11,.08);--line-strong:rgba(9,9,11,.14);
  --tx-0:#09090b;--tx-1:#27272a;--tx-2:#4b5563;
  --shadow-card:0 0 0 1px rgba(9,9,11,.075),0 1px 2px rgba(9,9,11,.04);
  --pass-fg:#047857;--pass-bg:#ecfdf5;--pass-ring:rgba(4,120,87,.24);
  --fail-fg:#dc2626;--fail-bg:#fef2f2;--fail-ring:rgba(220,38,38,.25);
  --warn-fg:#b45309;--warn-bg:#fffbeb;--warn-ring:rgba(180,83,9,.26);
  --inc-fg:#6d28d9;--inc-bg:#f5f3ff;--inc-ring:rgba(109,40,217,.24);
  --info-fg:#0369a1;--info-bg:#f0f9ff;--info-ring:rgba(3,105,161,.24);
  --sans:"Segoe UI Variable Text","Segoe UI","PingFang SC","Microsoft YaHei UI","Microsoft YaHei",system-ui,sans-serif;
  --mono:"Cascadia Mono","Cascadia Code","JetBrains Mono",ui-monospace,Consolas,monospace;
}
@media (prefers-color-scheme: dark){
  :root{
    color-scheme:dark;
    --bg:#09090b;--surface:#141417;--raised:#1b1b1f;--line:rgba(255,255,255,.07);--line-strong:rgba(255,255,255,.12);
    --tx-0:#f4f4f5;--tx-1:#b4b4bd;--tx-2:#9a9aa6;
    --shadow-card:0 0 0 1px rgba(255,255,255,.075),0 1px 2px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.04);
    --pass-fg:#4ade80;--pass-bg:#11221a;--pass-ring:rgba(74,222,128,.28);
    --fail-fg:#ff8b8b;--fail-bg:#281416;--fail-ring:rgba(255,139,139,.30);
    --warn-fg:#fbbf24;--warn-bg:#261d10;--warn-ring:rgba(251,191,36,.28);
    --inc-fg:#c4b5fd;--inc-bg:#1e172c;--inc-ring:rgba(196,181,253,.30);
    --info-fg:#7dd3fc;--info-bg:#121f2e;--info-ring:rgba(125,211,252,.28);
  }
}
*{box-sizing:border-box}
body{font-family:var(--sans);margin:0;background:var(--bg);color:var(--tx-0);line-height:1.58;font-size:13.5px;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:28px 20px 52px}
.brand-row{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.brand-mark{position:relative;width:18px;height:18px;flex:none;background:
  linear-gradient(var(--tx-0),var(--tx-0)) 0 0/5px 2px no-repeat,
  linear-gradient(var(--tx-0),var(--tx-0)) 0 0/2px 5px no-repeat,
  linear-gradient(var(--tx-0),var(--tx-0)) 100% 0/5px 2px no-repeat,
  linear-gradient(var(--tx-0),var(--tx-0)) 100% 0/2px 5px no-repeat,
  linear-gradient(var(--tx-0),var(--tx-0)) 0 100%/5px 2px no-repeat,
  linear-gradient(var(--tx-0),var(--tx-0)) 0 100%/2px 5px no-repeat,
  linear-gradient(var(--tx-0),var(--tx-0)) 100% 100%/5px 2px no-repeat,
  linear-gradient(var(--tx-0),var(--tx-0)) 100% 100%/2px 5px no-repeat}
.brand-mark::after{content:"";position:absolute;inset:6.5px;border-radius:50%;background:var(--tx-0)}
h1{font-size:21px;margin:0;font-weight:650;letter-spacing:-0.025em;color:var(--tx-0)}
h2{font-size:15.5px;margin:0 0 10px;font-weight:600;letter-spacing:-0.015em;color:var(--tx-0)}
h3{font-size:13px;margin:14px 0 6px;font-weight:600;color:var(--tx-1)}
header{background:var(--surface);box-shadow:var(--shadow-card);border-radius:12px;padding:22px 24px}
section{background:var(--surface);box-shadow:var(--shadow-card);border-radius:12px;padding:18px 20px;margin:14px 0;overflow-x:auto}
section.alert{box-shadow:var(--shadow-card),inset 3px 0 0 var(--fail-fg)}
section.warn{box-shadow:var(--shadow-card),inset 3px 0 0 var(--warn-fg)}
section.ok{box-shadow:var(--shadow-card),inset 3px 0 0 var(--pass-fg)}
.badge{display:inline-flex;align-items:center;padding:2px 10px;border-radius:999px;font-size:11.5px;font-weight:600;white-space:nowrap;font-family:var(--mono);font-variant-numeric:tabular-nums}
.v-pass{background:var(--pass-bg);color:var(--pass-fg);box-shadow:inset 0 0 0 1px var(--pass-ring)}
.v-pwr{background:var(--warn-bg);color:var(--warn-fg);box-shadow:inset 0 0 0 1px var(--warn-ring)}
.v-fail{background:var(--fail-bg);color:var(--fail-fg);box-shadow:inset 0 0 0 1px var(--fail-ring)}
.v-inconclusive{background:var(--inc-bg);color:var(--inc-fg);box-shadow:inset 0 0 0 1px var(--inc-ring)}
.sev-error{background:var(--fail-bg);color:var(--fail-fg);box-shadow:inset 0 0 0 1px var(--fail-ring)}
.sev-warning{background:var(--warn-bg);color:var(--warn-fg);box-shadow:inset 0 0 0 1px var(--warn-ring)}
.sev-info{background:var(--info-bg);color:var(--info-fg);box-shadow:inset 0 0 0 1px var(--info-ring)}
.sev-unknown{background:var(--raised);color:var(--tx-1);box-shadow:inset 0 0 0 1px var(--line-strong)}
.verdict-line{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:10px 0}
.meta{color:var(--tx-2);font-size:12px;margin:6px 0 0}
.muted{color:var(--tx-2)}
table{border-collapse:collapse;width:100%;font-size:12.5px;margin:8px 0}
th,td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
tr:last-child td{border-bottom:none}
th{background:var(--raised);color:var(--tx-2);font-weight:600;font-size:11.5px}
code{background:var(--raised);box-shadow:inset 0 0 0 1px var(--line);color:var(--tx-0);padding:1px 5px;border-radius:4px;font-size:11.5px;font-family:var(--mono)}
pre{white-space:pre-wrap;word-break:break-all;background:var(--raised);box-shadow:inset 0 0 0 1px var(--line);color:var(--tx-1);padding:12px;border-radius:8px;font-size:11.5px;font-family:var(--mono)}
.stat-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));background:var(--raised);border-radius:10px;margin:12px 0;overflow:hidden;box-shadow:inset 0 0 0 1px var(--line)}
.stat{padding:11px 15px;border-right:1px solid var(--line)}
.stat:last-child{border-right:none}
.stat .num{font-size:21px;font-weight:650;font-family:var(--mono);font-variant-numeric:tabular-nums;color:var(--tx-0);letter-spacing:-0.02em}
.stat .lbl{font-size:11.5px;color:var(--tx-2)}
.stat.bad .num{color:var(--fail-fg)}
.stat.good .num{color:var(--pass-fg)}
.stat.warn .num{color:var(--warn-fg)}
.kv{display:grid;grid-template-columns:max-content 1fr;gap:5px 14px;font-size:12.5px;margin:8px 0}
.kv dt{color:var(--tx-2)}
.kv dd{margin:0;color:var(--tx-0)}
.delta-up{color:var(--fail-fg);font-weight:600}
.delta-down{color:var(--pass-fg);font-weight:600}
.delta-zero{color:var(--tx-2)}
.svg-row{display:flex;gap:14px;flex-wrap:wrap;align-items:flex-start}
.svg-panel{background:var(--raised);box-shadow:inset 0 0 0 1px var(--line);border-radius:10px;padding:12px;max-width:100%;overflow-x:auto}
.svg-panel h3{margin:0 0 8px;color:var(--tx-1)}
.legend{font-size:12px;color:var(--tx-2);margin:8px 0 0;padding-left:18px}
.note{font-size:12px;box-shadow:inset 3px 0 0 var(--line-strong);background:var(--raised);color:var(--tx-2);padding:9px 12px;margin:10px 0;border-radius:0 8px 8px 0;max-width:75ch}
.banner{border-radius:9px;padding:10px 14px;font-size:13px;font-weight:600;margin:0 0 12px}
.banner-noop{background:var(--raised);color:var(--tx-1);box-shadow:inset 0 0 0 1px var(--line-strong)}
.banner-fix{background:var(--pass-bg);color:var(--pass-fg);box-shadow:inset 0 0 0 1px var(--pass-ring)}
details{margin-top:10px}
summary{cursor:pointer;font-weight:600;font-size:12.5px;color:var(--tx-1)}
footer{color:var(--tx-2);font-size:12px;margin-top:26px;border-top:1px solid var(--line);padding-top:12px}
@media print{
  :root{color-scheme:light;--bg:#ffffff;--surface:#ffffff;--raised:#f4f4f5;--line:#e4e4e7;--line-strong:#a1a1aa;--tx-0:#09090b;--tx-1:#27272a;--tx-2:#52525b;--pass-fg:#047857;--pass-bg:#ecfdf5;--fail-fg:#dc2626;--fail-bg:#fef2f2;--warn-fg:#b45309;--warn-bg:#fffbeb;--inc-fg:#6d28d9;--inc-bg:#f5f3ff;--info-fg:#0369a1;--info-bg:#f0f9ff}
  body{background:#fff;color:#09090b}
  header,section,.stat-grid,.svg-panel{box-shadow:none;border:1px solid #d4d4d8;break-inside:avoid}
}
""".strip()


def _e(value: Any) -> str:
    """HTML/SVG 文本转义（含引号）：工程内容进入页面的唯一通道。"""
    return html.escape(str(value), quote=True)


def _dash(value: Any) -> str:
    """表格单元格：None/空串显示为 '-'，其余转义。"""
    if value is None or value == "":
        return "-"
    return _e(value)


def _fmt_val(value: Any) -> str:
    """语义 Diff 字段值的人读格式化（再经 _e 转义）。"""
    if value is None:
        return "（无）"
    if isinstance(value, float):
        text = f"{value:.4f}".rstrip("0").rstrip(".")
        return text or "0"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _verdict_meta(verdict: Any) -> tuple[str, str, str]:
    return _VERDICT_META.get(str(verdict), ("未知判定", "v-inconclusive", "verify_fix 未给出可识别的 verdict。"))


def _badge(text: str, cls: str) -> str:
    return f'<span class="badge {cls}">{_e(text)}</span>'


def _verdict_badge(verdict: Any) -> str:
    label, cls, _ = _verdict_meta(verdict)
    return _badge(f"{verdict} · {label}", cls)


def _severity_badge(severity: Any) -> str:
    sev = str(severity or "unknown").lower()
    cls = {"error": "sev-error", "warning": "sev-warning", "info": "sev-info"}.get(sev, "sev-unknown")
    return _badge(sev.upper(), cls)


def _bool_badge(value: Any, true_text: str, false_text: str, none_text: str = "未提供") -> str:
    if value is None:
        return _badge(none_text, "sev-unknown")
    return _badge(true_text, "v-pass") if value else _badge(false_text, "v-fail")


def _fix_banner(v: dict[str, Any]) -> str:
    """顶部判定横幅：区分「无操作健康态」与「真实修复」，避免把 no_op 误读成修复成功。

    - PASS + no_op + 未修复（verdict_reason=no_op_clean）→ 中性色「无操作健康态」，
      绝不使用「成功修复」措辞；
    - PASS + fix_performed（verdict_reason=resolved_clean）→ 绿色「本次实际消除 N 个问题」；
    - PASS_WITH_REMAINING / FAIL / INCONCLUSIVE 不加横幅，保留各自既有徽章。
    fix_performed 缺失时按 len(resolved)>0 兜底（兼容旧 verify_fix 输出）。
    """
    verdict = str(v.get("verdict") or "")
    fix_performed = v.get("fix_performed")
    if fix_performed is None:
        fix_performed = len(v.get("resolved") or []) > 0
    no_op = bool(v.get("no_op"))
    if verdict == "PASS" and no_op and not fix_performed:
        return (
            '<div class="banner banner-noop" id="fix-banner">'
            "无操作健康态：目标原本无违规或已修好，本次未修复任何问题"
            "</div>"
        )
    if verdict == "PASS" and fix_performed:
        n = (v.get("progress") or {}).get("resolved")
        if n is None:
            n = len(v.get("resolved") or [])
        return (
            f'<div class="banner banner-fix" id="fix-banner">'
            f"本次实际消除 {_e(n)} 个问题</div>"
        )
    return ""


def _location_html(loc: dict[str, Any]) -> str:
    """file:line 定位（可点击跳转编辑器由使用方决定，这里只给 code 文本）。"""
    file = loc.get("file")
    line = loc.get("line")
    if file and line:
        return f"<code>{_e(file)}:{_e(line)}</code>"
    if file:
        return f"<code>{_e(file)}</code>"
    return "-"


def _coord_text(loc: dict[str, Any]) -> str:
    x, y = loc.get("x_mm"), loc.get("y_mm")
    if x is None or y is None:
        return "-"
    try:
        return f"({float(x):.3f}, {float(y):.3f})"
    except (TypeError, ValueError):
        return _e(f"({x}, {y})")


def _findings_table(findings: list[dict[str, Any]], empty_text: str) -> str:
    if not findings:
        return f'<p class="muted">{_e(empty_text)}</p>'
    rows = []
    for f in findings:
        loc = f.get("location") or {}
        rule = _e(f.get("rule_id") or "-")
        rule_name = f.get("rule_name")
        if rule_name:
            rule += f'<br><span class="muted">{_e(rule_name)}</span>'
        rows.append(
            "<tr>"
            f"<td>{_severity_badge(f.get('severity'))}</td>"
            f"<td>{rule}</td>"
            f"<td>{_e(f.get('message') or '-')}</td>"
            f"<td>{_dash(loc.get('designator'))}</td>"
            f"<td>{_dash(loc.get('net_name'))}</td>"
            f"<td>{_location_html(loc)}</td>"
            f"<td>{_coord_text(loc)}</td>"
            "</tr>"
        )
    return (
        "<table><thead><tr><th>严重度</th><th>规则</th><th>问题描述</th><th>位号</th>"
        "<th>网络</th><th>定位（文件:行号）</th><th>坐标 (mm)</th></tr></thead><tbody>"
        + "".join(rows) + "</tbody></table>"
    )


def _category_text(category: Any) -> str:
    return _CATEGORY_TEXT.get(str(category), str(category or "-"))


def _change_table(changes: list[dict[str, Any]], *, mark_unexpected: set[tuple] | None = None) -> str:
    if not changes:
        return '<p class="muted">无。</p>'
    rows = []
    for ch in changes:
        key = (ch.get("category"), str(ch.get("object_id")), ch.get("field"))
        if mark_unexpected is not None:
            mark = _badge("非预期", "v-fail") if key in mark_unexpected else '<span class="muted">—</span>'
            mark_cell = f"<td>{mark}</td>"
        else:
            mark_cell = ""
        rows.append(
            "<tr>"
            f"<td>{_e(_category_text(ch.get('category')))}</td>"
            f"<td><code>{_dash(ch.get('object_id'))}</code></td>"
            f"<td><code>{_dash(ch.get('field'))}</code></td>"
            f"<td>{_e(_fmt_val(ch.get('before')))}</td>"
            f"<td>{_e(_fmt_val(ch.get('after')))}</td>"
            f"{mark_cell}"
            "</tr>"
        )
    head = "<th>类别</th><th>对象 ID</th><th>字段</th><th>修复前</th><th>修复后</th>"
    if mark_unexpected is not None:
        head += "<th>是否非预期</th>"
    return f"<table><thead><tr>{head}</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"


def _objects_table(objects: list[dict[str, Any]], empty_text: str) -> str:
    if not objects:
        return f'<p class="muted">{_e(empty_text)}</p>'
    rows = []
    for obj in objects:
        rows.append(
            "<tr>"
            f"<td>{_e(_category_text(obj.get('category')))}</td>"
            f"<td><code>{_dash(obj.get('object_id'))}</code></td>"
            f"<td>{_dash(obj.get('designator'))}</td>"
            "</tr>"
        )
    return (
        "<table><thead><tr><th>类别</th><th>对象 ID</th><th>位号 / 标签</th></tr></thead><tbody>"
        + "".join(rows) + "</tbody></table>"
    )


def _summary_stats(v: dict[str, Any]) -> str:
    """修复前后统计：progress 数字块 + error/warning/info/total 对照表。"""
    progress = v.get("progress") or {}
    stats = [
        ("修复前问题", progress.get("before_total"), ""),
        ("修复后问题", progress.get("after_total"), ""),
        ("已消除", progress.get("resolved"), "good" if progress.get("resolved") else ""),
        ("遗留", progress.get("remaining"), "warn" if progress.get("remaining") else ""),
        ("新增", progress.get("new"), "bad" if progress.get("new") else ""),
    ]
    chips = []
    for label, num, cls in stats:
        n = 0 if num is None else num
        chips.append(f'<div class="stat {cls}"><div class="num">{_e(n)}</div><div class="lbl">{_e(label)}</div></div>')
    before = v.get("before_summary") or {}
    after = v.get("after_summary") or {}
    rows = []
    for key, label in (("error", "Error"), ("warning", "Warning"), ("info", "Info"), ("total_findings", "问题总数")):
        b = int(before.get(key) or 0)
        a = int(after.get(key) or 0)
        delta = a - b
        if delta > 0:
            delta_html = f'<span class="delta-up">+{delta}</span>'
        elif delta < 0:
            delta_html = f'<span class="delta-down">{delta}</span>'
        else:
            delta_html = '<span class="delta-zero">0</span>'
        rows.append(f"<tr><td>{_e(label)}</td><td>{b}</td><td>{a}</td><td>{delta_html}</td></tr>")
    table = (
        "<table><thead><tr><th>级别</th><th>修复前</th><th>修复后</th><th>变化</th></tr></thead><tbody>"
        + "".join(rows) + "</tbody></table>"
    )
    return '<div class="stat-grid">' + "".join(chips) + "</div>" + table


def _context_kv(v: dict[str, Any]) -> str:
    mode = v.get("mode")
    mode_text = {"comparison": "普通工程比较（comparison）", "targeted_acceptance": "目标化修复验收（targeted_acceptance）"}.get(
        str(mode), str(mode or "-")
    )
    items = [
        ("验收模式", _e(mode_text)),
        ("无操作（前后实质未变）", _bool_badge(v.get("no_op"), "是（no_op）", "否")),
        ("告警归零（zeroed）", _bool_badge(v.get("zeroed"), "是", "否")),
        ("范围内归零（scoped_zeroed）", _bool_badge(v.get("scoped_zeroed"), "是", "否")),
        ("验证上下文一致", _bool_badge(v.get("verification_context_equal"), "一致", "不一致", "未提供上下文")),
        ("覆盖度回归", _bool_badge(v.get("coverage_regression"), "无回归", "存在回归", "未提供上下文")),
        ("语义验证完整性（completeness）", _badge(str(v.get("completeness") or "-"), "sev-info")),
    ]
    return '<dl class="kv">' + "".join(f"<dt>{_e(k)}</dt><dd>{val}</dd>" for k, val in items) + "</dl>"


def _scope_section(v: dict[str, Any]) -> str:
    sa = v.get("scope_analysis") or {}
    requested = sa.get("requested") or {}
    rule_ids = requested.get("rule_ids") or []
    designators = requested.get("designators") or []
    parts = []
    if rule_ids or designators:
        chips = [_badge(f"规则 {r}", "sev-info") for r in rule_ids] + [_badge(f"位号 {d}", "sev-info") for d in designators]
        parts.append("<p>验收目标：" + " ".join(chips) + "</p>")
    else:
        parts.append('<p class="muted">未指定目标（普通工程比较）。</p>')
    # 多条件组合语义：any=并集（默认），all=交集；避免误读 {rule_ids,designators} 为交集。
    match_mode = str(sa.get("match_mode") or requested.get("match_mode") or "any")
    if match_mode == "all":
        mm_text = "交集（all）：须同时命中所列规则与位号条件"
        mm_cls = "sev-warning"
    else:
        mm_text = "并集（any）：命中规则或位号任一即视为在范围内"
        mm_cls = "sev-info"
    parts.append(f"<p>条件组合：{_badge(mm_text, mm_cls)}</p>")
    parts.append(
        '<div class="verdict-line">'
        + _bool_badge(sa.get("all_targets_found"), "全部目标存在", "存在缺失目标", "未分析")
        + _bool_badge(sa.get("target_satisfied"), "目标已满足", "目标未满足", "未分析")
        + "</div>"
    )
    missing = sa.get("missing_targets") or []
    if missing:
        items = "、".join(f"{_e(m.get('kind'))}={_e(m.get('value'))}" for m in missing)
        parts.append(f'<p class="delta-up">缺失目标：{items}（指定目标不存在不得解释为修复成功）</p>')
    targets = sa.get("targets") or []
    if targets:
        rows = []
        for t in targets:
            status = str(t.get("status") or "-")
            status_text = _TARGET_STATUS_TEXT.get(status, status)
            status_cls = "v-fail" if status in ("not_found", "unknown_rule", "unresolved") else (
                "v-pass" if status == "resolved" else "sev-unknown"
            )
            rows.append(
                "<tr>"
                f"<td>{_e('规则' if t.get('kind') == 'rule_id' else '位号')}</td>"
                f"<td><code>{_dash(t.get('value'))}</code></td>"
                f"<td>{_bool_badge(t.get('exists_in_before'), '存在', '不存在')}</td>"
                f"<td>{_e(t.get('before_findings') if t.get('before_findings') is not None else '-')}</td>"
                f"<td>{_e(t.get('after_findings') if t.get('after_findings') is not None else '-')}</td>"
                f"<td>{_e(t.get('resolved') if t.get('resolved') is not None else '-')}</td>"
                f"<td>{_badge(status_text, status_cls)}</td>"
                "</tr>"
            )
        parts.append(
            "<table><thead><tr><th>类型</th><th>目标</th><th>修改前存在</th><th>修改前问题数</th>"
            "<th>修改后问题数</th><th>已消除</th><th>状态</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table>"
        )
    matched = (
        f"范围内多集差：修改前匹配 {_e(sa.get('before_matched', 0))} → 修改后匹配 {_e(sa.get('after_matched', 0))}；"
        f"已消除 {_e(sa.get('resolved_in_scope', 0))}，遗留 {_e(sa.get('remaining_in_scope', 0))}，"
        f"新增 {_e(sa.get('new_in_scope', 0))}。"
    )
    parts.append(f'<p class="muted">{matched}</p>')
    return "".join(parts)


def _net_section(v: dict[str, Any]) -> str:
    equal = v.get("net_topology_equal")
    parts = [
        '<div class="verdict-line">'
        + _bool_badge(equal, "网络拓扑一致", "网络拓扑不一致", "未提供 IR，未对比")
        + "</div>"
    ]
    if equal is False:
        parts.append(
            '<p class="delta-up">焊盘→网络的连通分区发生变化：可能删改了器件 / 焊盘 / 网络归属，'
            "属于高风险工程变化，须人工复核电气意图。</p>"
        )
    changes = [c for c in (v.get("semantic_changes") or []) if c.get("category") == "net_topology"]
    unexpected = [c for c in (v.get("unexpected_changes") or []) if c.get("category") == "net_topology"]
    if changes:
        parts.append("<h3>网络归属变化明细</h3>")
        mark = {(c.get("category"), str(c.get("object_id")), c.get("field")) for c in unexpected}
        parts.append(_change_table(changes, mark_unexpected=mark))
    else:
        parts.append('<p class="muted">无网络归属字段变化。</p>')
    if unexpected:
        parts.append(
            f'<p class="delta-up">其中 {len(unexpected)} 条网络变化未获白名单允许（非预期），已计入 FAIL 依据。</p>'
        )
    return "".join(parts)


def _sch_guard_section(v: dict[str, Any]) -> str:
    sch = v.get("sch_electrical_changes") or []
    unverified = v.get("unverified_electrical_changes") or []
    info = v.get("informational_text_changes") or []
    parts = [
        f"<p>原理图电气记录变化 {_e(len(sch))} 条；其中无法归因（保守守护）"
        f'<strong>{_e(len(unverified))}</strong> 条；非电气（图形线/图框）信息性变化 {_e(len(info))} 条。</p>'
    ]
    if unverified:
        rows = []
        for ch in unverified:
            fields = ch.get("fields")
            fields_text = "、".join(str(x) for x in fields) if isinstance(fields, list) else "-"
            rows.append(
                "<tr>"
                f"<td>{_dash(ch.get('category'))}</td>"
                f"<td><code>{_dash(ch.get('object_id'))}</code></td>"
                f"<td>{_dash(ch.get('change'))}</td>"
                f"<td>{_e(fields_text)}</td>"
                "</tr>"
            )
        parts.append(
            '<p class="delta-up">以下电气变化无法归因到已消除 finding 或白名单，触发 INCONCLUSIVE 保守保护：</p>'
        )
        parts.append(
            "<table><thead><tr><th>类别</th><th>对象 ID</th><th>变化</th><th>涉及字段</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table>"
        )
    if sch:
        detail_rows = []
        for ch in sch:
            detail_rows.append(
                "<tr>"
                f"<td>{_dash(ch.get('category'))}</td>"
                f"<td><code>{_dash(ch.get('object_id'))}</code></td>"
                f"<td>{_dash(ch.get('change'))}</td>"
                f"<td>{_e(_fmt_val(ch.get('before')))}</td>"
                f"<td>{_e(_fmt_val(ch.get('after')))}</td>"
                "</tr>"
            )
        parts.append(
            "<details><summary>原理图电气变化全量明细</summary>"
            "<table><thead><tr><th>类别</th><th>对象 ID</th><th>变化</th><th>修复前</th><th>修复后</th></tr></thead><tbody>"
            + "".join(detail_rows) + "</tbody></table></details>"
        )
    return "".join(parts)


def _coverage_section(v: dict[str, Any]) -> str:
    scope = v.get("verification_scope") or {}
    completeness = str(v.get("verification_completeness") or "-")
    pcb_sem = str(scope.get("pcb_semantics") or "not_provided")
    sch_conn = str(scope.get("sch_connectivity") or "not_provided")
    pcb_text = {
        "covered": "已覆盖：对象增删、字段级语义 Diff、网络拓扑指纹均已对比。",
        "not_provided": "未提供 IR：PCB 工程语义未验证，结论仅基于 findings。",
    }.get(pcb_sem, pcb_sem)
    sch_text = {
        "guarded_not_reconstructed": (
            "保守守护（未重建完整连通图）：未建模的原理图电气记录变化若无法归因到修复意图或白名单，"
            "判 INCONCLUSIVE，不冒充通过。"
        ),
        "not_provided": "未提供 IR：原理图电气守护未执行。",
    }.get(sch_conn, sch_conn)
    items = [
        ("验证完整性", f"{_e(completeness)} — {_e(_COMPLETENESS_TEXT.get(completeness, completeness))}"),
        ("PCB 语义", _e(pcb_text)),
        ("原理图连通性", _e(sch_text)),
    ]
    kv = '<dl class="kv">' + "".join(f"<dt>{_e(k)}</dt><dd>{val}</dd>" for k, val in items) + "</dl>"
    boundary = (
        "本报告的实际覆盖边界：验收基于规则引擎 findings 与 IR 级语义对比，"
        "不替代完整 DRC / 制造约束检查；原理图完整连通图未重建，仅做保守电气守护；"
        "几何示意简图（如有）只画板框包围盒与器件锚点，未覆盖焊盘/走线/丝印几何。"
        "INCONCLUSIVE 表示覆盖不足或无法验证，不得当作 PASS 使用。"
    )
    return kv + f'<p class="note">{_e(boundary)}</p>'


# ---------------------------------------------------------------------------
# SVG 板级示意简图（可选）：板框 bbox + 器件锚点，明确非完整 PCB 渲染。
# ---------------------------------------------------------------------------


def _svg_bounds(irs: list[dict[str, Any] | None]) -> tuple[float, float, float, float] | None:
    xs: list[float] = []
    ys: list[float] = []
    for ir in irs:
        pcb = (ir or {}).get("pcb", {})
        for ob in pcb.get("board_outlines", []) or []:
            for key in ("min_x_mm", "max_x_mm"):
                if ob.get(key) is not None:
                    xs.append(float(ob[key]))
            for key in ("min_y_mm", "max_y_mm"):
                if ob.get(key) is not None:
                    ys.append(float(ob[key]))
        for comp in pcb.get("components", []) or []:
            if comp.get("x_mm") is not None:
                xs.append(float(comp["x_mm"]))
            if comp.get("y_mm") is not None:
                ys.append(float(comp["y_mm"]))
    if not xs or not ys:
        return None
    pad = 2.0
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def _svg_panel(
    ir: dict[str, Any] | None,
    *,
    deleted_ids: set[str],
    added_ids: set[str],
    bounds: tuple[float, float, float, float],
) -> str:
    pcb = (ir or {}).get("pcb", {})
    outlines = pcb.get("board_outlines", []) or []
    comps = pcb.get("components", []) or []
    xmin, ymin, xmax, ymax = bounds
    span_x = max(xmax - xmin, 1e-6)
    span_y = max(ymax - ymin, 1e-6)
    margin = 26.0
    scale = min((440.0 - 2 * margin) / span_x, (380.0 - 2 * margin) / span_y)
    width = int(span_x * scale + 2 * margin)
    height = int(span_y * scale + 2 * margin)

    def sx(x: float) -> float:
        return margin + (x - xmin) * scale

    def sy(y: float) -> float:
        return height - margin - (y - ymin) * scale  # Y 轴向上（与 EDA 坐标一致）

    parts = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" style="background:#0c0c0e;border-radius:8px;display:block">']
    for ob in outlines:
        try:
            x1 = sx(float(ob.get("min_x_mm") or 0))
            x2 = sx(float(ob.get("max_x_mm") or 0))
            y1 = sy(float(ob.get("max_y_mm") or 0))
            y2 = sy(float(ob.get("min_y_mm") or 0))
        except (TypeError, ValueError):
            continue
        parts.append(
            f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{max(x2 - x1, 0.0):.1f}" '
            f'height="{max(y2 - y1, 0.0):.1f}" fill="#141418" stroke="#fbbf24" stroke-width="1.5"/>'
        )
    for comp in comps:
        if comp.get("x_mm") is None or comp.get("y_mm") is None:
            continue
        try:
            cx = sx(float(comp["x_mm"]))
            cy = sy(float(comp["y_mm"]))
        except (TypeError, ValueError):
            continue
        cid = str(comp.get("id"))
        color = "#ff8b8b" if cid in deleted_ids else ("#4ade80" if cid in added_ids else "#9a9aa6")
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="{color}"/>')
        des = comp.get("designator")
        if des:
            parts.append(
                f'<text x="{cx + 5:.1f}" y="{cy - 4:.1f}" font-size="9" fill="#f4f4f5" font-family="monospace">{_e(des)}</text>'
            )
    parts.append("</svg>")
    return "".join(parts)


def _svg_section(before_ir: dict[str, Any] | None, after_ir: dict[str, Any] | None) -> str:
    bounds = _svg_bounds([before_ir, after_ir])
    if bounds is None:
        return '<p class="muted">两侧 IR 均无板框 / 器件坐标，无法绘制示意简图。</p>'
    b_comps = (before_ir or {}).get("pcb", {}).get("components", []) or []
    a_comps = (after_ir or {}).get("pcb", {}).get("components", []) or []
    b_ids = {str(c.get("id")) for c in b_comps}
    a_ids = {str(c.get("id")) for c in a_comps}
    deleted_ids = b_ids - a_ids
    added_ids = a_ids - b_ids
    panels = []
    for label, ir, del_set, add_set in (
        ("修复前（before）", before_ir, deleted_ids, set()),
        ("修复后（after）", after_ir, set(), added_ids),
    ):
        n = len((ir or {}).get("pcb", {}).get("components", []) or [])
        panels.append(
            f'<div class="svg-panel"><h3>{_e(label)} · 器件 {_e(n)} 个</h3>'
            + _svg_panel(ir, deleted_ids=del_set, added_ids=add_set, bounds=bounds)
            + "</div>"
        )
    legend = (
        '<ul class="legend">'
        "<li>灰点：两侧均保留的器件锚点</li>"
        "<li>红点：修复前存在、修复后被删除的器件（仅修复前面板）</li>"
        "<li>绿点：修复后新增的器件（仅修复后面板）</li>"
        "<li>矩形：板框包围盒（bbox）；坐标单位 mm，Y 轴向上</li>"
        "</ul>"
    )
    disclaimer = (
        "示意简图声明：本图仅绘制板框包围盒（bbox）与器件锚点位置，"
        "未覆盖焊盘/走线/丝印/铜皮几何与层叠信息，不构成完整 PCB 渲染；"
        "器件位置取自 IR 锚点坐标，封装外形未绘制。请以语义差异表为准。"
    )
    return (
        '<div class="svg-row">' + "".join(panels) + "</div>" + legend
        + f'<p class="note">{_e(disclaimer)}</p>'
    )


# ---------------------------------------------------------------------------
# 主渲染入口
# ---------------------------------------------------------------------------


def render_diff_html(
    verify_result: dict[str, Any],
    *,
    before_ir: dict[str, Any] | None = None,
    after_ir: dict[str, Any] | None = None,
    title: str = "EPRJ3 Doctor 工程差异报告",
) -> str:
    """把 verify_fix 结果渲染为单文件中文 HTML 差异报告（纯标准库，离线可打开）。

    - verify_result：fix_contract.verify_fix 的返回字典（缺字段按保守默认处理）。
    - before_ir / after_ir：可选两侧 IR；同时提供时渲染 SVG 板级示意简图
      （板框 bbox + 器件锚点，含明确的未覆盖几何声明）。
    - title：报告标题（会被 HTML 转义）。

    输出不含任何 <script> / 外部资源引用；所有工程内容经 html.escape 转义，
    绝不作为活动脚本执行。
    """
    v = verify_result if isinstance(verify_result, dict) else {}
    verdict = v.get("verdict")
    label, cls, explain = _verdict_meta(verdict)
    reason = str(v.get("verdict_reason") or "-")
    reason_text = _REASON_TEXT.get(reason, reason)
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    new_findings = v.get("new") or []
    remaining = v.get("remaining") or []
    resolved = v.get("resolved") or []
    deleted_objects = v.get("deleted_objects") or []
    added_objects = v.get("added_objects") or []
    semantic_changes = v.get("semantic_changes") or []
    unexpected = v.get("unexpected_changes") or []
    unexpected_keys = {(c.get("category"), str(c.get("object_id")), c.get("field")) for c in unexpected}

    sections: list[str] = []

    # 统计 + 判定上下文。
    sections.append(
        '<section id="summary"><h2>修复前后统计</h2>'
        + _fix_banner(v)
        + '<ul class="muted" style="margin:6px 0 12px;padding-left:18px;line-height:1.65;font-size:12.5px">'
        '<li><b>fix_performed</b>：修复发生（关规则 / 换 Profile / 删器件刷零为 false；合法修复伴随无关风险仍为 true）</li>'
        '<li><b>target_satisfied</b>：目标满足（须目标真实 + 范围归零 + 上下文一致 + 非删器件；无法核验时为 false）</li>'
        '<li><b>verdict</b>：整体验收通过。resolved 等原始差异事实始终保留。</li></ul>'
        + _summary_stats(v)
        + "<h3>判定上下文</h3>"
        + _context_kv(v)
        + "</section>"
    )

    # 目标化验收分析。
    scope_alert = ""
    sa = v.get("scope_analysis") or {}
    if sa.get("all_targets_found") is False or sa.get("target_satisfied") is False:
        scope_alert = " alert" if v.get("mode") == "targeted_acceptance" else ""
    sections.append(
        f'<section id="scope-analysis" class="{scope_alert.strip()}"><h2>验收目标分析</h2>'
        + _scope_section(v) + "</section>"
    )

    # 新增风险（最高优先级红色区块）。
    sections.append(
        f'<section id="new-findings" class="{"alert" if new_findings else ""}">'
        f"<h2>新增风险（new）· {_e(len(new_findings))} 条</h2>"
        + _findings_table(new_findings, "无新增风险。")
        + "</section>"
    )

    # 删除器件 / 新增对象。
    sections.append(
        f'<section id="deleted-objects" class="{"alert" if deleted_objects else ""}">'
        f"<h2>删除器件 / 对象（deleted_objects）· {_e(len(deleted_objects))} 项</h2>"
        + _objects_table(deleted_objects, "无删除对象。")
        + "</section>"
    )
    sections.append(
        f'<section id="added-objects" class="{"warn" if added_objects else ""}">'
        f"<h2>新增对象（added_objects）· {_e(len(added_objects))} 项</h2>"
        + _objects_table(added_objects, "无新增对象。")
        + "</section>"
    )

    # 网络变化。
    net_equal = v.get("net_topology_equal")
    sections.append(
        f'<section id="net-topology" class="{"alert" if net_equal is False else ""}"><h2>网络变化</h2>'
        + _net_section(v) + "</section>"
    )

    # 非预期变化（白名单外）。
    sections.append(
        f'<section id="unexpected-changes" class="{"alert" if unexpected else ""}">'
        f"<h2>非预期工程变化（unexpected_changes）· {_e(len(unexpected))} 条</h2>"
        + _change_table(unexpected)
        + "</section>"
    )

    # 语义变化对照全量。
    sections.append(
        f'<section id="semantic-changes"><h2>语义变化对照（semantic_changes）· {_e(len(semantic_changes))} 条</h2>'
        + _change_table(semantic_changes, mark_unexpected=unexpected_keys)
        + "</section>"
    )

    # 问题明细：已消除 / 遗留。
    sections.append(
        f'<section id="resolved" class="{"ok" if resolved else ""}">'
        f"<h2>已消除问题（resolved）· {_e(len(resolved))} 条</h2>"
        + _findings_table(resolved, "无已消除问题。")
        + "</section>"
    )
    sections.append(
        f'<section id="remaining" class="{"warn" if remaining else ""}">'
        f"<h2>遗留问题（remaining）· {_e(len(remaining))} 条</h2>"
        + _findings_table(remaining, "无遗留问题。")
        + "</section>"
    )

    # 原理图电气保护。
    unverified = v.get("unverified_electrical_changes") or []
    sections.append(
        f'<section id="sch-guard" class="{"alert" if unverified else ""}"><h2>原理图电气保护</h2>'
        + _sch_guard_section(v) + "</section>"
    )

    # 覆盖边界。
    sections.append('<section id="coverage"><h2>验证覆盖边界</h2>' + _coverage_section(v) + "</section>")

    # 可选 SVG 示意简图。
    if before_ir is not None and after_ir is not None:
        sections.append('<section id="svg-board"><h2>板级示意简图（SVG）</h2>'
                        + _svg_section(before_ir, after_ir) + "</section>")

    # 原始 JSON（调试溯源，整体转义后放入 <pre>，不作为脚本执行）。
    raw_json = json.dumps(v, ensure_ascii=False, indent=2, default=str)
    sections.append(
        '<section id="raw-json"><h2>原始判定数据</h2>'
        "<details><summary>展开 verify_fix 原始 JSON（已转义，仅供调试溯源）</summary>"
        f"<pre>{_e(raw_json)}</pre></details></section>"
    )

    head = (
        "<!DOCTYPE html>\n"
        '<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_e(title)}</title>\n"
        f"<style>\n{_CSS}\n</style>\n</head>\n<body>\n<div class=\"wrap\">\n"
    )
    header = (
        "<header>"
        f'<div class="brand-row">{_BRAND_MARK}<h1>{_e(title)}</h1></div>'
        f'<div class="verdict-line">{_verdict_badge(verdict)}'
        f'<span class="muted">主因：<code>{_e(reason)}</code> {_e(reason_text)}</span></div>'
        f"<p>{_e(explain)}</p>"
        f'<p class="meta">生成时间：{_e(generated)} · 渲染器：eprj3-doctor html_report'
        "（纯 Python 标准库 · 单文件 · 无外部资源 · 离线可打开 · 不含任何脚本）</p>"
        "</header>"
    )
    footer = (
        '<footer>eprj3-doctor · Verified Fix 差异报告 · '
        "判定以 verify_fix 为准；INCONCLUSIVE 不得当作 PASS。</footer>"
    )
    return head + header + "<main>" + "".join(sections) + "</main>" + footer + "\n</div>\n</body>\n</html>\n"
