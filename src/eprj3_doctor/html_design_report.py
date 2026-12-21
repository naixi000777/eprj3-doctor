"""RC3 设计测试单文件 HTML 报告：评委无需安装工具即可离线查看真实验收结果。

纯标准库，输出不含任何活动 <script> / 外部资源；工程内容经 html.escape 转义。
机器可读结果以 <script type="application/json"> 嵌入（非执行）。
PCB 简图绘制真实板框多边形/焊盘/LINE 走线/位号，并高亮失败目标 + 位移箭头；
明确声明器件外形为焊盘推导包围盒，未覆盖铺铜/复杂几何。
"""

from __future__ import annotations

import html
import json
from datetime import datetime
from typing import Any

from . import __version__
from .html_report import _e

_STATUS_META = {
    "PASS": ("通过", "#2dd4bf"),
    "FAIL": ("失败", "#f85149"),
    "INCONCLUSIVE": ("未知", "#d2a8ff"),
    "ERROR": ("错误", "#f0883e"),
    "SKIP": ("跳过", "#8b949e"),
}


def _badge(status: str) -> str:
    label, color = _STATUS_META.get(status, (status, "#8b949e"))
    return f'<span class="badge" style="color:{color};border-color:{color}">{_e(status)} · {_e(label)}</span>'


# 设计测试 reason 的准确中文展示（含 v2 基线信任/迁移语义）；原始 reason 仍保留供机器核对。
_REASON_ZH = {
    "baseline_full_anchor_required": "迁移未决：规格未独立绑定基线完整摘要（full_sha256），新增采购身份无法抗替换",
    "baseline_migration_required": "迁移未决：旧基线证据不足，需按新版重建基线后再锁定采购身份",
    "full_binding_sha256_mismatch": "阻断：外部完整锚（full_sha256）与基线完整摘要不匹配",
    "baseline_integrity_blocked": "阻断：基线完整性/绑定校验失败",
    "device_binding_residue": "器件库绑定仍残留旧采购身份（需重链接器件库或同步绑定）",
    "board_association_unknown": "板级关联不明对象未参与比较",
    "procurement_identity_inconsistent": "采购身份跨文档不一致",
    "procurement_identity_missing": "采购身份缺失，需补充核实",
    "sch_pcb_value_inconsistent": "原理图与 PCB 标称值不一致",
    "sch_pcb_value_unverified": "标称值无法核实（缺失/身份歧义）",
}
_MIGRATION_REASONS = {"baseline_full_anchor_required", "baseline_migration_required"}


def _reason_zh(reason: str) -> str:
    return _REASON_ZH.get(reason, "")


def _baseline_binding_html(spec: dict | None, result: dict) -> str:
    """基线绑定与信任状态（v2 schema / full_semantic_sha256 可见；准确反映绑定状态）。"""
    binding = (spec or {}).get("baseline") or {}
    legacy = binding.get("sha256")
    full = binding.get("full_sha256")
    rows = [
        f'<tr><td class="k">基线文件</td><td class="mono">{_e(binding.get("file") or "未绑定")}</td></tr>',
        f'<tr><td class="k">legacy 语义锚 sha256</td><td class="mono">{_e(legacy or "未绑定")}</td></tr>',
        f'<tr><td class="k">完整锚 full_sha256（v2）</td><td class="mono">{_e(full or "未绑定")}</td></tr>',
    ]
    state = "完整锚已绑定（覆盖有效采购身份/pcb_uuid，抗合法基线替换）" if full else \
        "仅 legacy 锚：新增采购身份须独立完整锚或 before 工程回归，否则相关锁定迁移未决"
    rows.append(f'<tr><td class="k">绑定状态</td><td>{_e(state)}</td></tr>')
    integ = result.get("baseline_integrity") or {}
    if integ:
        rows.append(f'<tr><td class="k">登记完整摘要</td><td class="mono">{_e(integ.get("registered_full_sha256") or "—")}</td></tr>')
        rows.append(f'<tr><td class="k">重算完整摘要</td><td class="mono">{_e(integ.get("recomputed_full_sha256") or "—")}</td></tr>')
        rows.append(f'<tr><td class="k">新增身份外部绑定</td><td>{_e(str(integ.get("new_identity_externally_bound", False)))}</td></tr>')
    errs = result.get("baseline_trust_errors") or result.get("baseline_warnings") or []
    err_html = ""
    if errs:
        err_html = '<div class="sugg" style="color:#f85149">信任/完整性错误：' + \
            "；".join(_e(e) + (f"（{_reason_zh(e)}）" if _reason_zh(e) else "") for e in errs) + "</div>"
    mig = [t for t in result.get("results", []) if t.get("reason") in _MIGRATION_REASONS]
    mig_html = ""
    if mig:
        mig_html = ('<div class="sugg" style="color:#d29922">⚠ 迁移未决：'
                    f'{len(mig)} 项断言因旧规格/旧基线缺少完整锚或证据不足而暂无法判定采购锁定；'
                    '请绑定基线 full_sha256（或 CLI --expect-full-sha256 / CI 独立持有），或用新版重建基线 / before 工程回归。</div>')
    return ('<h2>基线绑定与信任状态</h2>'
            f'<table class="kv">{"".join(rows)}</table>{err_html}{mig_html}')


def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, (dict, list)):
        return _e(json.dumps(v, ensure_ascii=False))
    return _e(str(v))


def _bounds(irs: list[dict | None]) -> tuple[float, float, float, float] | None:
    xs, ys = [], []
    for ir in irs:
        pcb = (ir or {}).get("pcb", {})
        for ob in pcb.get("board_outlines", []) or []:
            for k in ("min_x_mm", "max_x_mm"):
                if ob.get(k) is not None:
                    xs.append(float(ob[k]))
            for k in ("min_y_mm", "max_y_mm"):
                if ob.get(k) is not None:
                    ys.append(float(ob[k]))
        for c in pcb.get("components", []) or []:
            if c.get("x_mm") is not None:
                xs.append(float(c["x_mm"]))
            if c.get("y_mm") is not None:
                ys.append(float(c["y_mm"]))
    if not xs or not ys:
        return None
    return min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2


def _pcb_svg(ir: dict | None, bounds, *, highlight: set[str], ghost: dict | None = None,
             width: int = 560, height: int = 420) -> str:
    pcb = (ir or {}).get("pcb", {})
    xmin, ymin, xmax, ymax = bounds
    sx_span = max(xmax - xmin, 1e-6)
    sy_span = max(ymax - ymin, 1e-6)
    margin = 30
    scale = min((width - 2 * margin) / sx_span, (height - 2 * margin) / sy_span)

    def sx(x):
        return margin + (x - xmin) * scale

    def sy(y):
        return height - margin - (y - ymin) * scale

    p = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" style="background:#0d1117;border:1px solid #21262d;border-radius:6px">']
    # 板框（真实多边形优先，bbox 兜底）
    for ob in pcb.get("board_outlines", []) or []:
        geom = ob.get("geometry") or {}
        pts = geom.get("points_mm")
        if pts and geom.get("kind") in ("rect", "polyline"):
            poly = " ".join(f"{sx(a):.1f},{sy(b):.1f}" for a, b in pts)
            p.append(f'<polygon points="{poly}" fill="#101820" stroke="#d29922" stroke-width="1.5"/>')
        else:
            x1, x2 = sx(ob.get("min_x_mm", 0)), sx(ob.get("max_x_mm", 0))
            y1, y2 = sy(ob.get("max_y_mm", 0)), sy(ob.get("min_y_mm", 0))
            p.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{max(x2-x1,0):.1f}" height="{max(y2-y1,0):.1f}" fill="#101820" stroke="#d29922" stroke-width="1.5"/>')
    # LINE 走线
    for t in pcb.get("tracks", []) or []:
        if t.get("type") == "LINE" and t.get("start_x_mm") is not None:
            w = max(float(t.get("width_mm") or 0.2) * scale, 0.8)
            p.append(f'<line x1="{sx(t["start_x_mm"]):.1f}" y1="{sy(t["start_y_mm"]):.1f}" x2="{sx(t["end_x_mm"]):.1f}" y2="{sy(t["end_y_mm"]):.1f}" stroke="#f85149" stroke-width="{w:.1f}" stroke-linecap="round" opacity="0.85"/>')
        elif t.get("type") == "VIA":
            p.append(f'<circle cx="{sx(t["center_x_mm"]):.1f}" cy="{sy(t["center_y_mm"]):.1f}" r="{max(float(t.get("via_diameter_mm") or 0.6)*scale/2,1.5):.1f}" fill="none" stroke="#8b949e" stroke-width="1"/>')
    # 焊盘
    for pad in pcb.get("pads", []) or []:
        if pad.get("center_x_mm") is None:
            continue
        cx, cy = sx(pad["center_x_mm"]), sy(pad["center_y_mm"])
        w = max(float(pad.get("width_mm") or 1) * scale, 2)
        h = max(float(pad.get("height_mm") or 1) * scale, 2)
        p.append(f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#f85149" opacity="0.9"/>')
    # 幽灵（基线原始位置）+ 位移箭头
    if ghost:
        gx, gy = sx(ghost["from"][0]), sy(ghost["from"][1])
        tx, ty = sx(ghost["to"][0]), sy(ghost["to"][1])
        p.append(f'<rect x="{gx-12:.1f}" y="{gy-9:.1f}" width="24" height="18" fill="none" stroke="#d29922" stroke-width="1.2" stroke-dasharray="4 3"/>')
        p.append(f'<line x1="{gx:.1f}" y1="{gy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#f85149" stroke-width="1.6" marker-end="url(#arr)"/>')
        p.append(f'<text x="{(gx+tx)/2:.1f}" y="{(gy+ty)/2-6:.1f}" font-size="10" fill="#f85149" text-anchor="middle">{ghost["mm"]:.3f}mm</text>')
    # 器件锚点 + 位号
    for c in pcb.get("components", []) or []:
        if c.get("x_mm") is None:
            continue
        cx, cy = sx(c["x_mm"]), sy(c["y_mm"])
        hl = str(c.get("id")) in highlight
        color = "#f85149" if hl else "#58a6ff"
        p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{4.5 if hl else 3}" fill="{color}"/>')
        if c.get("designator"):
            p.append(f'<text x="{cx+5:.1f}" y="{cy-5:.1f}" font-size="10" fill="#e6edf3" font-family="monospace">{_e(c["designator"])}</text>')
    p.append('<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="#f85149"/></marker></defs>')
    p.append("</svg>")
    return "".join(p)


def _result_card(r: dict) -> str:
    rows = []
    exp, act = r.get("expected"), r.get("actual")
    if isinstance(exp, dict) and isinstance(act, dict):
        keys = list(dict.fromkeys(list(exp.keys()) + list(act.keys())))
        for k in keys:
            rows.append(f"<tr><td>{_e(k)}</td><td>{_fmt(exp.get(k))}</td><td>{_fmt(act.get(k))}</td></tr>")
    table = f'<table class="kv"><tr><th>项目</th><th>预期</th><th>实际</th></tr>{"".join(rows)}</table>' if rows else ""
    ev = "".join(f'<li>{_fmt(e)}</li>' for e in (r.get("evidence") or []))
    loc = r.get("location") or {}
    loc_txt = f'{_e(loc.get("file") or "")}:{_e(loc.get("line") or "")} @ ({_fmt(loc.get("x_mm"))}, {_fmt(loc.get("y_mm"))})mm' if loc else ""
    sugg = r.get("suggestion")
    color = _STATUS_META.get(r.get("status"), ("", "#8b949e"))[1]
    loc_html = f'<div class="loc">位置：{loc_txt}</div>' if loc_txt else ""
    ev_html = f'<ul class="ev">{ev}</ul>' if ev else ""
    sugg_html = f'<div class="sugg">建议：{_e(sugg)}</div>' if sugg else ""
    return (
        f'<div class="card" style="border-left:3px solid {color}">'
        f'<div class="card-head">{_badge(r.get("status",""))} <b>{_e(r.get("id",""))}</b> · {_e(r.get("assertion",""))} · 目标 {_e(r.get("target",""))}</div>'
        f'<div class="reason">{_e(r.get("reason",""))}{(" · " + _reason_zh(r.get("reason",""))) if _reason_zh(r.get("reason","")) else ""}</div>'
        f'{table}'
        f'{loc_html}{ev_html}{sugg_html}'
        f'</div>'
    )


_CSS = """
:root{color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:#0d1117;color:#e6edf3;font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:28px 22px 60px}
h1{font-size:22px;margin:0 0 4px}
h2{font-size:16px;margin:30px 0 12px;border-bottom:1px solid #21262d;padding-bottom:6px}
.sub{color:#8b949e;font-size:13px}
.badge{display:inline-block;border:1px solid;border-radius:20px;padding:1px 10px;font-size:12px;font-weight:600}
.cards{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}
.stat{background:#161b22;border:1px solid #21262d;border-radius:8px;padding:12px 18px;min-width:90px}
.stat .n{font-size:24px;font-weight:700;font-family:monospace}
.stat .l{color:#8b949e;font-size:12px}
table{border-collapse:collapse;width:100%;margin:8px 0;font-size:13px}
th,td{border:1px solid #21262d;padding:6px 10px;text-align:left;vertical-align:top}
th{background:#161b22;color:#8b949e}
td.mono,.mono{font-family:Consolas,monospace}
.card{background:#161b22;border:1px solid #21262d;border-radius:8px;padding:14px 16px;margin:12px 0}
.card-head{margin-bottom:6px}
.reason{color:#f0883e;font-family:monospace;font-size:13px;margin-bottom:8px}
.loc{color:#8b949e;font-size:12px;font-family:monospace;margin-top:6px}
.ev{margin:6px 0;padding-left:18px;font-family:monospace;font-size:12px;color:#58a6ff}
.sugg{margin-top:8px;color:#2dd4bf;font-size:13px}
.svg-row{display:flex;gap:16px;flex-wrap:wrap}
.svg-panel{flex:1;min-width:320px}
.svg-panel h3{font-size:13px;color:#8b949e;margin:0 0 6px}
.note{color:#8b949e;font-size:12px;background:#161b22;border:1px solid #21262d;border-radius:6px;padding:10px 12px;margin-top:12px}
footer{margin-top:40px;color:#8b949e;font-size:12px;border-top:1px solid #21262d;padding-top:16px}
"""


def render_design_test_html(
    result: dict[str, Any],
    *,
    before_ir: dict | None = None,
    after_ir: dict | None = None,
    spec: dict | None = None,
    title: str = "EPRJ3 Doctor 设计测试验收报告",
) -> str:
    """把设计测试结果渲染为单文件中文 HTML 报告（离线可打开，零外部资源）。"""
    r = result if isinstance(result, dict) else {}
    counts = r.get("counts", {})
    overall = r.get("overall_status", "ERROR")
    project = (after_ir or before_ir or {}).get("project", {}).get("name", "未知工程")
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results = r.get("results", [])

    stats = "".join(
        f'<div class="stat"><div class="n" style="color:{_STATUS_META.get(k,("","#8b949e"))[1]}">{counts.get(key,0)}</div><div class="l">{_e(k)}</div></div>'
        for k, key in (("通过", "pass"), ("失败", "fail"), ("未知", "inconclusive"), ("错误", "error"), ("跳过", "skip"))
    )

    rows = "".join(
        f'<tr><td class="mono">{_e(t.get("id",""))}</td><td>{_e(t.get("name") or t.get("assertion",""))}</td>'
        f'<td class="mono">{_e(t.get("assertion",""))}</td><td class="mono">{_e(t.get("target",""))}</td>'
        f'<td>{_badge(t.get("status",""))}</td><td class="mono">{_e(t.get("reason",""))}{(" · " + _reason_zh(t.get("reason",""))) if _reason_zh(t.get("reason","")) else ""}</td></tr>'
        for t in results
    )
    results_table = f'<table><tr><th>ID</th><th>名称</th><th>断言</th><th>目标</th><th>状态</th><th>原因</th></tr>{rows}</table>'

    detail_cards = "".join(_result_card(t) for t in results if t.get("status") in ("FAIL", "INCONCLUSIVE", "ERROR"))

    # PCB 简图（失败目标高亮 + 位移箭头）
    highlight = set()
    ghost = None
    for t in results:
        if t.get("status") == "FAIL":
            loc = t.get("location") or {}
            if loc.get("object_id"):
                highlight.add(str(loc["object_id"]))
            for e in t.get("evidence") or []:
                if e.get("kind") == "displacement_vector" and ghost is None:
                    ghost = e
    svg_html = ""
    bounds = _bounds([before_ir, after_ir])
    if bounds:
        panels = []
        if before_ir:
            panels.append(f'<div class="svg-panel"><h3>before · 基线版本</h3>{_pcb_svg(before_ir, bounds, highlight=set())}</div>')
        if after_ir:
            panels.append(f'<div class="svg-panel"><h3>after · 修改版本（红点=失败目标）</h3>{_pcb_svg(after_ir, bounds, highlight=highlight, ghost=ghost)}</div>')
        elif before_ir:
            panels.append(f'<div class="svg-panel"><h3>当前工程（红点=失败目标）</h3>{_pcb_svg(before_ir, bounds, highlight=highlight, ghost=ghost)}</div>')
        svg_html = (
            '<div class="svg-row">' + "".join(panels) + '</div>'
            '<p class="note">简图声明：绘制真实板框多边形/焊盘/LINE 走线/过孔/位号锚点；器件外形为焊盘推导包围盒，'
            '未覆盖铺铜/ARC 复杂几何/装配外形。橙色虚线=基线原始位置，红色箭头=位移向量。所有判定来自后端确定性逻辑。</p>'
        )

    payload = {"kind": "design_test", "result": r, "spec": spec}
    json_embed = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(title)}</title><style>{_CSS}</style></head>
<body><div class="wrap">
<h1>{_e(title)}</h1>
<div class="sub">工程：{_e(project)} · 生成：{_e(generated)} · 工具 v{_e(__version__)} · 覆盖 {_e(r.get('coverage_status','—'))}</div>
<div style="margin:14px 0">总体判定：{_badge(overall)} <span class="sub">退出码 {_e(r.get('exit_code','—'))}</span></div>
<div class="cards">{stats}</div>
{_baseline_binding_html(spec, r)}
<h2>设计测试结果</h2>
{results_table}
{f'<h2>失败 / 未知详情</h2>{detail_cards}' if detail_cards else ''}
{f'<h2>PCB 简图与失败定位</h2>{svg_html}' if svg_html else ''}
<footer>
本报告由 EPRJ3 Doctor Studio v{_e(__version__)} 确定性引擎生成，判定结果与模型输出无关。<br>
机器可读结果见嵌入 JSON（&lt;script type="application/json"&gt;）。#嘉立创EDA AI生态热身赛
</footer>
<script type="application/json" id="eprj3-result">{json_embed}</script>
</div></body></html>"""


def render_inspection_html(
    report: dict[str, Any],
    coverage: dict[str, Any],
    *,
    before_ir: dict | None = None,
    title: str = "EPRJ3 Doctor 工程体检报告",
) -> str:
    """无测试规格时的真实体检报告（rc3-win2 P0-3）。

    含工程信息、问题明细（严重度/规则/位号/网络/文件行号/坐标）、规则覆盖与执行状态、
    PCB 简图定位；设计测试单列「未运行（未提供规格）」，不伪造设计 PASS/ERROR。
    机器可读 payload 以 <script type="application/json" id="eprj3-result"> 嵌入。
    """
    from .html_report import _findings_table

    summary = report.get("summary", {})
    findings = report.get("findings", [])
    project = (before_ir or {}).get("project", {}).get("name") or report.get("project", {}).get("name", "未知工程")
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    passed = summary.get("passed", False)
    concl_badge = _badge("PASS" if passed else "FAIL")
    cov_status = coverage.get("coverage_status", "—")

    stats = "".join(
        f'<div class="stat"><div class="n" style="color:{color}">{summary.get(key, 0)}</div><div class="l">{label}</div></div>'
        for label, key, color in (("错误", "error", "#f85149"), ("警告", "warning", "#d2a8ff"),
                                  ("提示", "info", "#8b949e"), ("问题总数", "total_findings", "#e6edf3"))
    )

    rules = coverage.get("rules", {})
    _RSTAT = {"executed": ("已执行", "#8b949e"), "disabled": ("禁用", "#f0883e"),
              "na": ("不适用", "#8b949e"), "skipped": ("跳过", "#8b949e")}
    rule_rows = "".join(
        f'<tr><td class="mono">{_e(v.get("rule_id") or k)}</td><td>{_e(k)}</td>'
        f'<td><span class="badge" style="color:{_RSTAT.get(v.get("status"), (v.get("status"), "#8b949e"))[1]};'
        f'border-color:{_RSTAT.get(v.get("status"), (v.get("status"), "#8b949e"))[1]}">'
        f'{_e(_RSTAT.get(v.get("status"), (v.get("status") or "—", "#8b949e"))[0])}</span></td></tr>'
        for k, v in rules.items()
    )
    executed = sum(1 for v in rules.values() if v.get("status") == "executed")

    bounds = _bounds([before_ir])
    svg_html = ""
    if bounds and before_ir:
        hl = {str((f.get("location") or {}).get("object_id")) for f in findings
              if (f.get("location") or {}).get("object_id")}
        svg_html = (f'<h2>PCB 简图与问题定位</h2><div class="svg-row"><div class="svg-panel">'
                    f'<h3>当前工程（红点=问题对象）</h3>{_pcb_svg(before_ir, bounds, highlight=hl)}</div></div>'
                    f'<p class="note">简图声明：绘制真实板框/焊盘/LINE 走线/过孔/位号锚点；器件外形为焊盘推导包围盒，'
                    f'未覆盖铺铜/ARC 复杂几何。所有判定来自后端确定性规则引擎。</p>')

    payload = {"kind": "inspection", "inspection": report, "coverage": coverage,
               "design_tests": {"status": "not_run", "reason": "no_spec_provided"}}
    json_embed = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(title)}</title><style>{_CSS}
.muted{{color:#8b949e}}
</style></head>
<body><div class="wrap">
<h1>{_e(title)}</h1>
<div class="sub">工程：{_e(project)} · 生成：{_e(generated)} · 工具 v{_e(__version__)} · 覆盖 {_e(cov_status)}</div>
<div style="margin:14px 0">体检结论：{concl_badge} <span class="sub">error=0 判 PASS；结论来自真实 findings，非规则执行数</span></div>
<div class="cards">{stats}</div>
<h2>问题明细（与同配置 CLI 一致）</h2>
{_findings_table(findings, "当前工程无体检问题（error/warning/info 均为 0）")}
<h2>解析覆盖与规则执行状态</h2>
<div class="cards">
<div class="stat"><div class="n">{_e(cov_status)}</div><div class="l">覆盖状态</div></div>
<div class="stat"><div class="n">{coverage.get('documents_parsed', 0)}/{coverage.get('documents_discovered', 0)}</div><div class="l">文档解析</div></div>
<div class="stat"><div class="n">{executed}/{len(rules)}</div><div class="l">规则执行</div></div>
</div>
<p class="note">规则状态反映实际执行情况（禁用/不适用项不计为通过），体检结论以上方问题明细为准。</p>
<table><tr><th>规则</th><th>名称</th><th>执行状态</th></tr>{rule_rows}</table>
{svg_html}
<h2>设计测试</h2>
<div class="card"><div class="card-head"><span class="badge" style="color:#8b949e;border-color:#8b949e">未运行 · NOT RUN</span></div>
<div class="reason">no_spec_provided</div>
<div class="loc">未提供测试规格（--spec）。本报告仅包含工程体检结果；如需设计测试，请通过 --spec 指定规格文件后运行。</div></div>
<footer>
本报告由 EPRJ3 Doctor Studio v{_e(__version__)} 确定性引擎生成，判定结果与模型输出无关。<br>
机器可读结果见嵌入 JSON（&lt;script type="application/json" id="eprj3-result"&gt;）。#嘉立创EDA AI生态热身赛
</footer>
<script type="application/json" id="eprj3-result">{json_embed}</script>
</div></body></html>"""
