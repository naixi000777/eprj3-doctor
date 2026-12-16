#!/usr/bin/env python3
"""渲染 Verified Fix 单文件 HTML 工程差异报告（RC2 P1-4，纯标准库）。

    python scripts/render_diff_report.py --before <工程A> --after <工程B> \
        [--scope-json scope.json] [--out report.html] [--svg] [--title 标题] [--profile 档名]

两侧各自 parse + run_rules + build_coverage，再走 fix_contract.verify_fix
（含验证上下文一致性 / 覆盖度回归），最后由 html_report.render_diff_html 输出
单文件中文 HTML（零第三方依赖、无 CDN、离线可打开、工程内容全量转义）。
--svg 时用两侧 IR 追加板级示意简图（板框 bbox + 器件锚点，含未覆盖几何声明）。
退出码：报告成功写出即 0（verdict 打印在 stdout，不作为进程退出码）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from eprj3_doctor.coverage import build_coverage  # noqa: E402
from eprj3_doctor.fix_contract import verify_fix  # noqa: E402
from eprj3_doctor.html_report import render_diff_html  # noqa: E402
from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402
from eprj3_doctor.rules_config import load_rules_config  # noqa: E402


def _verification_context(
    cfg: dict[str, Any], report: dict[str, Any], profile: str | None
) -> dict[str, Any]:
    """单侧验证上下文（与 MCP 工具同构）：配置 sha256 + enabled 集 + 覆盖度。"""
    cov = report.get("coverage")
    if not isinstance(cov, dict):
        cov = {}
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
            k for k, val in cfg.get("rules", {}).items() if isinstance(val, dict) and val.get("enabled", True)
        ),
        "profile": profile,
        "coverage_status": cov.get("coverage_status"),
        "rules_executed": rules_executed,
        "documents_parsed": cov.get("documents_parsed"),
    }


def _side(path: str, profile: str | None) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """解析一侧工程：IR + 按工程根配置跑规则 + 覆盖度披露。"""
    parsed = parse_eprj3_project(path)
    ir = parsed.to_dict()
    cfg = load_rules_config(profile=profile, project_dir=parsed.project_dir)
    report = run_rules(ir, cfg)
    report["coverage"] = build_coverage(ir, cfg, report, profile=profile)
    return ir, cfg, report


def main() -> int:
    ap = argparse.ArgumentParser(description="渲染 Verified Fix 单文件 HTML 工程差异报告（离线、无 CDN）。")
    ap.add_argument("--before", required=True, help="修复前 .eprj3 工程目录或索引文件路径")
    ap.add_argument("--after", required=True, help="修复后 .eprj3 工程目录或索引文件路径")
    ap.add_argument("--scope-json", help="目标化验收 scope JSON 文件（{rule_ids:[...], designators:[...]}）")
    ap.add_argument("--out", help="输出 HTML 路径（默认 diff-report.html）")
    ap.add_argument("--svg", action="store_true", help="附加板级 SVG 示意简图（板框 bbox + 器件锚点）")
    ap.add_argument("--title", default="eprj3-doctor 工程差异报告", help="报告标题")
    ap.add_argument("--profile", default=None, help="规则工艺配置档名（可选）")
    args = ap.parse_args()

    scope = None
    if args.scope_json:
        scope = json.loads(Path(args.scope_json).read_text(encoding="utf-8"))
        if not isinstance(scope, dict):
            ap.error("--scope-json 内容必须是 JSON 对象 {rule_ids, designators}")

    before_ir, cfg_b, report_b = _side(args.before, args.profile)
    after_ir, cfg_a, report_a = _side(args.after, args.profile)
    result = verify_fix(
        report_b,
        report_a,
        scope,
        before_ir=before_ir,
        after_ir=after_ir,
        context_before=_verification_context(cfg_b, report_b, args.profile),
        context_after=_verification_context(cfg_a, report_a, args.profile),
    )
    html_text = render_diff_html(
        result,
        before_ir=before_ir if args.svg else None,
        after_ir=after_ir if args.svg else None,
        title=args.title,
    )
    out = Path(args.out) if args.out else Path("diff-report.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_text, encoding="utf-8")

    progress = result.get("progress") or {}
    print(
        f"verdict={result.get('verdict')} reason={result.get('verdict_reason')} "
        f"mode={result.get('mode')} no_op={result.get('no_op')} "
        f"before={progress.get('before_total')} after={progress.get('after_total')} "
        f"resolved={progress.get('resolved')} remaining={progress.get('remaining')} new={progress.get('new')}"
    )
    print(f"HTML 已写入: {out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
