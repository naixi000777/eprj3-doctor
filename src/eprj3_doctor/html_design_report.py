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
    "PASS": ("通过", "pass"),
    "FAIL": ("失败", "fail"),
    "INCONCLUSIVE": ("未知", "inconclusive"),
    "ERROR": ("错误", "error"),
    "SKIP": ("跳过", "skip"),
}

_BRAND_SVG = (
    '<svg class="brand-ic" viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9'
    'M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15" '
    'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="12" cy="12" r="2.2" fill="currentColor"/></svg>'
)


def _badge(status: str) -> str:
    label, cls = _STATUS_META.get(status, (status, "skip"))
    return f'<span class="badge st-{cls}">{_e(status)} · {_e(label)}</span>'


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
        err_html = '<div class="sugg msg-err">信任/完整性错误：' + \
            "；".join(_e(e) + (f"（{_reason_zh(e)}）" if _reason_zh(e) else "") for e in errs) + "</div>"
    mig = [t for t in result.get("results", []) if t.get("reason") in _MIGRATION_REASONS]
    mig_html = ""
    if mig:
        mig_html = ('<div class="sugg msg-warn">⚠ 迁移未决：'
                    f'{len(mig)} 项断言因旧规格/旧基线缺少完整锚或证据不足而暂无法判定采购锁定；'
                    '请绑定基线 full_sha256（或 CLI --expect-full-sha256 / CI 独立持有），或用新版重建基线 / before 工程回归。</div>')
    return ('<h2>基线绑定与信任状态</h2>'
            f'<div class="table-wrap"><table class="kv">{"".join(rows)}</table></div>{err_html}{mig_html}')


def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (dict, list)):
        return f'<pre class="cell-json">{_e(json.dumps(v, ensure_ascii=False, indent=2))}</pre>'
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

    p = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" style="background:#0c0c0e;border-radius:8px;display:block">']
    # 板框（真实多边形优先，bbox 兜底）
    for ob in pcb.get("board_outlines", []) or []:
        geom = ob.get("geometry") or {}
        pts = geom.get("points_mm")
        if pts and geom.get("kind") in ("rect", "polyline"):
            poly = " ".join(f"{sx(a):.1f},{sy(b):.1f}" for a, b in pts)
            p.append(f'<polygon points="{poly}" fill="#141418" stroke="#fbbf24" stroke-width="1.5"/>')
        else:
            x1, x2 = sx(ob.get("min_x_mm", 0)), sx(ob.get("max_x_mm", 0))
            y1, y2 = sy(ob.get("max_y_mm", 0)), sy(ob.get("min_y_mm", 0))
            p.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{max(x2-x1,0):.1f}" height="{max(y2-y1,0):.1f}" fill="#141418" stroke="#fbbf24" stroke-width="1.5"/>')
    # LINE 走线
    for t in pcb.get("tracks", []) or []:
        if t.get("type") == "LINE" and t.get("start_x_mm") is not None:
            w = max(float(t.get("width_mm") or 0.2) * scale, 0.8)
            p.append(f'<line x1="{sx(t["start_x_mm"]):.1f}" y1="{sy(t["start_y_mm"]):.1f}" x2="{sx(t["end_x_mm"]):.1f}" y2="{sy(t["end_y_mm"]):.1f}" stroke="#ff8b8b" stroke-width="{w:.1f}" stroke-linecap="round" opacity="0.85"/>')
        elif t.get("type") == "VIA":
            p.append(f'<circle cx="{sx(t["center_x_mm"]):.1f}" cy="{sy(t["center_y_mm"]):.1f}" r="{max(float(t.get("via_diameter_mm") or 0.6)*scale/2,1.5):.1f}" fill="none" stroke="#9a9aa6" stroke-width="1"/>')
    # 焊盘
    for pad in pcb.get("pads", []) or []:
        if pad.get("center_x_mm") is None:
            continue
        cx, cy = sx(pad["center_x_mm"]), sy(pad["center_y_mm"])
        w = max(float(pad.get("width_mm") or 1) * scale, 2)
        h = max(float(pad.get("height_mm") or 1) * scale, 2)
        p.append(f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#ff8b8b" opacity="0.9"/>')
    # 幽灵（基线原始位置）+ 位移箭头
    if ghost:
        gx, gy = sx(ghost["from"][0]), sy(ghost["from"][1])
        tx, ty = sx(ghost["to"][0]), sy(ghost["to"][1])
        p.append(f'<rect x="{gx-12:.1f}" y="{gy-9:.1f}" width="24" height="18" fill="none" stroke="#fbbf24" stroke-width="1.2" stroke-dasharray="4 3"/>')
        p.append(f'<line x1="{gx:.1f}" y1="{gy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#ff8b8b" stroke-width="1.6" marker-end="url(#arr)"/>')
        p.append(f'<text x="{(gx+tx)/2:.1f}" y="{(gy+ty)/2-6:.1f}" font-size="10" fill="#ff8b8b" text-anchor="middle">{ghost["mm"]:.3f}mm</text>')
    # 器件锚点 + 位号（失败目标绘制高对比双环外发光 + 暗底描边位号）
    for c in pcb.get("components", []) or []:
        if c.get("x_mm") is None:
            continue
        cx, cy = sx(c["x_mm"]), sy(c["y_mm"])
        hl = str(c.get("id")) in highlight
        if hl:
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="11" fill="rgba(255,139,139,0.16)" stroke="#ff8b8b" stroke-width="1.8"/>')
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5" fill="#ff8b8b" stroke="#fef2f2" stroke-width="1.4"/>')
        else:
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="#7dd3fc"/>')
        if c.get("designator"):
            fill = "#fca5a5" if hl else "#f4f4f5"
            fw = "700" if hl else "500"
            p.append(f'<text x="{cx+7:.1f}" y="{cy-7:.1f}" font-size="11" font-weight="{fw}" fill="{fill}" stroke="#0c0c0e" stroke-width="3" paint-order="stroke" font-family="monospace">{_e(c["designator"])}</text>')
    p.append('<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="#ff8b8b"/></marker></defs>')
    p.append("</svg>")
    return "".join(p)


def _result_card(r: dict) -> str:
    rows = []
    exp, act = r.get("expected"), r.get("actual")
    if isinstance(exp, dict) and isinstance(act, dict):
        keys = list(dict.fromkeys(list(exp.keys()) + list(act.keys())))
        for k in keys:
            rows.append(f"<tr><td>{_e(k)}</td><td class=\"mono\">{_fmt(exp.get(k))}</td><td class=\"mono\">{_fmt(act.get(k))}</td></tr>")
    table = f'<table class="kv kv-fixed"><colgroup><col style="width:24%"><col style="width:22%"><col style="width:54%"></colgroup><tr><th>项目</th><th>预期</th><th>实际</th></tr>{"".join(rows)}</table>' if rows else ""
    ev = "".join(f'<li>{_fmt(e)}</li>' for e in (r.get("evidence") or []))
    loc = r.get("location") or {}
    loc_txt = f'{_e(loc.get("file") or "")}:{_e(loc.get("line") or "")} @ ({_fmt(loc.get("x_mm"))}, {_fmt(loc.get("y_mm"))})mm' if loc else ""
    sugg = r.get("suggestion")
    cls = _STATUS_META.get(r.get("status"), ("", "skip"))[1]
    loc_html = f'<div class="loc">位置：{loc_txt}</div>' if loc_txt else ""
    ev_html = f'<ul class="ev">{ev}</ul>' if ev else ""
    sugg_html = f'<div class="sugg">建议：{_e(sugg)}</div>' if sugg else ""
    atype = r.get("assertion") or r.get("assert") or ""
    atype_txt = f' · {_e(atype)}' if atype else ""
    return (
        f'<div class="card card-{cls}">'
        f'<div class="card-head">{_badge(r.get("status",""))} <b>{_e(r.get("id",""))}</b>{atype_txt} · 目标 {_e(r.get("target",""))}</div>'
        f'<div class="reason">{_e(r.get("reason",""))}{(" · " + _reason_zh(r.get("reason",""))) if _reason_zh(r.get("reason","")) else ""}</div>'
        f'{table}'
        f'{loc_html}{ev_html}{sugg_html}'
        f'</div>'
    )


_CSS = """
:root{
  color-scheme:light;
  --bg:#fafafa;--surface:#ffffff;--raised:#f4f4f5;--line:rgba(9,9,11,.08);--line-strong:rgba(9,9,11,.14);
  --tx-0:#09090b;--tx-1:#3f3f46;--tx-2:#4b5563;
  --shadow-card:0 0 0 1px rgba(9,9,11,.075),0 1px 2px rgba(9,9,11,.04);
  --pass-fg:#047857;--pass-bg:#ecfdf5;--pass-ring:rgba(4,120,87,.24);
  --fail-fg:#dc2626;--fail-bg:#fef2f2;--fail-ring:rgba(220,38,38,.25);
  --warn-fg:#9a3412;--warn-bg:#fffbeb;--warn-ring:rgba(154,52,18,.26);
  --inc-fg:#6d28d9;--inc-bg:#f5f3ff;--inc-ring:rgba(109,40,217,.24);
  --info-fg:#0369a1;--info-bg:#f0f9ff;--info-ring:rgba(3,105,161,.24);
  --skip-fg:#52525b;--skip-bg:#f4f4f5;--skip-ring:rgba(9,9,11,.12);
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
    --skip-fg:#b4b4bd;--skip-bg:#1b1b1f;--skip-ring:rgba(255,255,255,.12);
  }
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx-0);font:13.5px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:28px 20px 60px}
.report-head{background:var(--surface);box-shadow:var(--shadow-card);border-radius:12px;padding:22px 24px;margin-bottom:16px}
.brand-row{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.brand-ic{width:22px;height:22px;color:var(--tx-0);flex:none}
h1{font-size:21px;margin:0;font-weight:650;letter-spacing:-0.025em;color:var(--tx-0)}
h2{font-size:15px;font-weight:600;letter-spacing:-0.015em;margin:28px 0 10px;padding-bottom:7px;border-bottom:1px solid var(--line);color:var(--tx-0)}
.sub{color:var(--tx-2);font-size:12.5px}
.head-verdict{margin-top:14px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.badge{display:inline-flex;align-items:center;border-radius:999px;padding:2px 10px;font-size:11.5px;font-weight:600;font-family:var(--mono);font-variant-numeric:tabular-nums;white-space:nowrap}
.st-pass{color:var(--pass-fg);background:var(--pass-bg);box-shadow:inset 0 0 0 1px var(--pass-ring)}
.st-fail,.st-error{color:var(--fail-fg);background:var(--fail-bg);box-shadow:inset 0 0 0 1px var(--fail-ring)}
.st-inconclusive{color:var(--inc-fg);background:var(--inc-bg);box-shadow:inset 0 0 0 1px var(--inc-ring)}
.st-warn{color:var(--warn-fg);background:var(--warn-bg);box-shadow:inset 0 0 0 1px var(--warn-ring)}
.st-info{color:var(--info-fg);background:var(--info-bg);box-shadow:inset 0 0 0 1px var(--info-ring)}
.st-skip{color:var(--skip-fg);background:var(--skip-bg);box-shadow:inset 0 0 0 1px var(--skip-ring)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));background:var(--surface);box-shadow:var(--shadow-card);border-radius:12px;margin:14px 0;overflow:hidden}
.stat{padding:14px 18px;border-right:1px solid var(--line)}
.stat:last-child{border-right:none}
.stat .n{font-size:24px;font-weight:650;font-family:var(--mono);font-variant-numeric:tabular-nums;letter-spacing:-0.02em;line-height:1.2;color:var(--tx-0)}
.stat .n-pass{color:var(--pass-fg)}
.stat .n-fail,.stat .n-error{color:var(--fail-fg)}
.stat .n-inconclusive{color:var(--inc-fg)}
.stat .n-warn{color:var(--warn-fg)}
.stat .n-info{color:var(--info-fg)}
.stat .n-skip,.stat .n-zero{color:var(--tx-2)}
.stat .l{color:var(--tx-2);font-size:12px;margin-top:3px}
.table-wrap{overflow-x:auto;border-radius:10px;background:var(--surface);box-shadow:var(--shadow-card);margin:8px 0}
table{border-collapse:collapse;width:100%;font-size:12.5px;margin:0}
table.kv-fixed{table-layout:fixed}
.cell-json{margin:0;padding:7px 9px;border-radius:6px;background:var(--raised);box-shadow:inset 0 0 0 1px var(--line);font-family:var(--mono);font-size:11px;line-height:1.45;white-space:pre-wrap;word-break:break-word;color:var(--tx-0)}
th,td{border-bottom:1px solid var(--line);padding:9px 12px;text-align:left;vertical-align:top}
tr:last-child td{border-bottom:none}
th{background:var(--raised);color:var(--tx-2);font-weight:600;font-size:11.5px;letter-spacing:0.01em}
td.mono,.mono{font-family:var(--mono);font-variant-numeric:tabular-nums}
td.k{color:var(--tx-2);width:210px;white-space:nowrap}
.card{background:var(--surface);box-shadow:var(--shadow-card);border-radius:10px;padding:14px 18px;margin:10px 0}
.card-fail,.card-error{box-shadow:var(--shadow-card),inset 3px 0 0 var(--fail-fg)}
.card-inconclusive{box-shadow:var(--shadow-card),inset 3px 0 0 var(--inc-fg)}
.card-pass{box-shadow:var(--shadow-card),inset 3px 0 0 var(--pass-fg)}
.card-head{margin-bottom:6px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.reason{color:var(--warn-fg);font-family:var(--mono);font-size:12px;font-weight:500;margin-bottom:8px}
.card-fail .reason,.card-error .reason{color:var(--fail-fg)}
.loc{color:var(--tx-2);font-size:12px;font-family:var(--mono);margin-top:7px}
.ev{margin:6px 0;padding-left:18px;font-family:var(--mono);font-size:12px;color:var(--info-fg)}
.sugg{margin-top:8px;color:var(--tx-1);font-size:12.5px}
.msg-err{color:var(--fail-fg)}
.msg-warn{color:var(--warn-fg)}
.svg-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
.svg-panel{background:var(--surface);box-shadow:var(--shadow-card);border-radius:12px;padding:12px}
.svg-panel h3{font-size:12.5px;font-weight:600;color:var(--tx-1);margin:0 0 8px}
.svg-legend{display:flex;flex-wrap:wrap;gap:14px;align-items:center;font-size:11.5px;color:var(--tx-2);margin-top:10px}
.svg-legend .lg{display:inline-flex;align-items:center;gap:5px}
.svg-legend .dot{width:8px;height:8px;border-radius:50%;display:inline-block}
.svg-legend .dot.fail{background:#ff8b8b;box-shadow:0 0 0 2px rgba(255,139,139,0.35)}
.svg-legend .dot.ok{background:#7dd3fc}
.svg-legend .box{width:11px;height:8px;border:1.5px dashed #fbbf24;display:inline-block}
.note{color:var(--tx-2);font-size:12px;background:var(--raised);box-shadow:inset 3px 0 0 var(--line-strong);border-radius:0 8px 8px 0;padding:9px 13px;margin-top:10px}
footer{margin-top:36px;color:var(--tx-2);font-size:12px;border-top:1px solid var(--line);padding-top:14px}
@media (max-width:640px){
  .stat{border-right:none;border-bottom:1px solid var(--line)}
  .stat:last-child{border-bottom:none}
  td.k{width:auto;white-space:normal}
}
@media print{
  :root{color-scheme:light;--bg:#ffffff;--surface:#ffffff;--raised:#f4f4f5;--line:#e4e4e7;--line-strong:#a1a1aa;--tx-0:#09090b;--tx-1:#27272a;--tx-2:#52525b;--pass-fg:#047857;--pass-bg:#ecfdf5;--fail-fg:#dc2626;--fail-bg:#fef2f2;--warn-fg:#b45309;--warn-bg:#fffbeb;--inc-fg:#6d28d9;--inc-bg:#f5f3ff;--info-fg:#0369a1;--info-bg:#f0f9ff;--skip-fg:#52525b;--skip-bg:#f4f4f5}
  body{background:#fff;color:#09090b}
  .report-head,.card,.cards,.table-wrap,.svg-panel,.note{box-shadow:none;border:1px solid #d4d4d8;break-inside:avoid}
}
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
        f'<div class="stat"><div class="n {"n-" + cls if int(counts.get(key,0) or 0) > 0 else "n-zero"}">{counts.get(key,0)}</div><div class="l">{_e(label)}</div></div>'
        for label, key, cls in (
            ("通过", "pass", "pass"),
            ("失败", "fail", "fail"),
            ("未知", "inconclusive", "inconclusive"),
            ("错误", "error", "error"),
            ("跳过", "skip", "skip"),
        )
    )

    has_assertion = any(bool(t.get("assertion") or t.get("assert")) for t in results)
    assert_th = "<th>断言</th>" if has_assertion else ""
    rows = "".join(
        f'<tr><td class="mono">{_e(t.get("id",""))}</td><td>{_e(t.get("name") or t.get("assertion") or t.get("assert") or "")}</td>'
        + (f'<td class="mono">{_e(t.get("assertion") or t.get("assert") or "—")}</td>' if has_assertion else "")
        + f'<td class="mono">{_e(t.get("target",""))}</td>'
        f'<td>{_badge(t.get("status",""))}</td><td class="mono">{_e(t.get("reason",""))}{(" · " + _reason_zh(t.get("reason",""))) if _reason_zh(t.get("reason","")) else ""}</td></tr>'
        for t in results
    )
    results_table = f'<div class="table-wrap"><table><tr><th>ID</th><th>名称</th>{assert_th}<th>目标</th><th>状态</th><th>原因</th></tr>{rows}</table></div>'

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
            '<div class="svg-legend"><span class="lg"><span class="dot fail"></span>失败目标（双环高亮）</span>'
            '<span class="lg"><span class="dot ok"></span>其余器件锚点</span>'
            '<span class="lg"><span class="box"></span>基线原始位置</span></div>'
            '<p class="note">简图声明：绘制真实板框多边形/焊盘/LINE 走线/过孔/位号锚点；器件外形为焊盘推导包围盒，'
            '未覆盖铺铜/ARC 复杂几何/装配外形。琥珀虚线=基线原始位置，红色箭头=位移向量。所有判定来自后端确定性逻辑。</p>'
        )

    payload = {"kind": "design_test", "result": r, "spec": spec}
    json_embed = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(title)}</title><style>{_CSS}</style></head>
<body><div class="wrap">
<div class="report-head">
<div class="brand-row">{_BRAND_SVG}<h1>{_e(title)}</h1></div>
<div class="sub">工程：{_e(project)} · 生成：{_e(generated)} · 工具 v{_e(__version__)} · 覆盖 {_e(r.get('coverage_status','—'))}</div>
<div class="head-verdict"><span>总体判定：</span>{_badge(overall)} <span class="sub">退出码 {_e(r.get('exit_code','—'))}</span></div>
</div>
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
    """无测试规格时的真实体检报告（rc3-win2 P0-3）。"""
    from .html_report import _findings_table

    summary = report.get("summary", {})
    findings = report.get("findings", [])
    project = (before_ir or {}).get("project", {}).get("name") or report.get("project", {}).get("name", "未知工程")
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    passed = summary.get("passed", False)
    concl_badge = _badge("PASS" if passed else "FAIL")
    cov_status = coverage.get("coverage_status", "—")

    stats = "".join(
        f'<div class="stat"><div class="n {"n-" + cls if int(summary.get(key, 0) or 0) > 0 else "n-zero"}">{summary.get(key, 0)}</div><div class="l">{label}</div></div>'
        for label, key, cls in (("错误", "error", "error"), ("警告", "warning", "warn"),
                                ("提示", "info", "info"), ("问题总数", "total_findings", "skip"))
    )

    rules = coverage.get("rules", {})
    _RSTAT = {"executed": ("已执行", "pass"), "disabled": ("禁用", "warn"),
              "na": ("不适用", "skip"), "skipped": ("跳过", "skip")}
    rule_rows = "".join(
        f'<tr><td class="mono">{_e(v.get("rule_id") or k)}</td><td>{_e(k)}</td>'
        f'<td><span class="badge st-{_RSTAT.get(v.get("status"), (v.get("status"), "skip"))[1]}">'
        f'{_e(_RSTAT.get(v.get("status"), (v.get("status") or "—", "skip"))[0])}</span></td></tr>'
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
.muted{{color:var(--tx-2)}}
</style></head>
<body><div class="wrap">
<div class="report-head">
<div class="brand-row">{_BRAND_SVG}<h1>{_e(title)}</h1></div>
<div class="sub">工程：{_e(project)} · 生成：{_e(generated)} · 工具 v{_e(__version__)} · 覆盖 {_e(cov_status)}</div>
<div class="head-verdict"><span>体检结论：</span>{concl_badge} <span class="sub">error=0 判 PASS；结论来自真实 findings，非规则执行数</span></div>
</div>
<div class="cards">{stats}</div>
<h2>问题明细（与同配置 CLI 一致）</h2>
<div class="table-wrap">{_findings_table(findings, "当前工程无体检问题（error/warning/info 均为 0）")}</div>
<h2>解析覆盖与规则执行状态</h2>
<div class="cards">
<div class="stat"><div class="n">{_e(cov_status)}</div><div class="l">覆盖状态</div></div>
<div class="stat"><div class="n">{coverage.get('documents_parsed', 0)}/{coverage.get('documents_discovered', 0)}</div><div class="l">文档解析</div></div>
<div class="stat"><div class="n">{executed}/{len(rules)}</div><div class="l">规则执行</div></div>
</div>
<p class="note">规则状态反映实际执行情况（禁用/不适用项不计为通过），体检结论以上方问题明细为准。</p>
<div class="table-wrap"><table><tr><th>规则</th><th>名称</th><th>执行状态</th></tr>{rule_rows}</table></div>
{svg_html}
<h2>设计测试</h2>
<div class="card"><div class="card-head"><span class="badge st-skip">未运行 · NOT RUN</span></div>
<div class="reason">no_spec_provided</div>
<div class="loc">未提供测试规格（--spec）。本报告仅包含工程体检结果；如需设计测试，请通过 --spec 指定规格文件后运行。</div></div>
<footer>
本报告由 EPRJ3 Doctor Studio v{_e(__version__)} 确定性引擎生成，判定结果与模型输出无关。<br>
机器可读结果见嵌入 JSON（&lt;script type="application/json" id="eprj3-result"&gt;）。#嘉立创EDA AI生态热身赛
</footer>
<script type="application/json" id="eprj3-result">{json_embed}</script>
</div></body></html>"""
