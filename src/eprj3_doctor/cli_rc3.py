"""RC3 CLI 子命令：baseline / spec / test / regression / studio。

与 RC2 既有 parse/validate/check/apply-fix/mcp/env 命令并存，零第三方依赖。
退出码（test/regression）：0=PASS，1=FAIL（strict 下 INCONCLUSIVE/ERROR 亦 1），
2=规格/用法错误，3=无 FAIL 但存在 INCONCLUSIVE/ERROR。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__


def register_rc3_subcommands(subparsers) -> None:
    # baseline
    bl = subparsers.add_parser("baseline", help="工程基线：create 生成 / inspect 查看")
    bl_sub = bl.add_subparsers(dest="baseline_cmd", required=True)
    bl_create = bl_sub.add_parser("create", help="解析工程并生成语义基线 JSON")
    bl_create.add_argument("target")
    bl_create.add_argument("-o", "--out", required=True)
    bl_create.add_argument("--profile")
    bl_create.add_argument("-c", "--config")
    bl_inspect = bl_sub.add_parser("inspect", help="查看基线摘要（不含完整快照）")
    bl_inspect.add_argument("baseline_file")

    # spec
    sp = subparsers.add_parser("spec", help="设计测试规格：init 生成模板 / validate 校验")
    sp_sub = sp.add_subparsers(dest="spec_cmd", required=True)
    sp_init = sp_sub.add_parser("init", help="从真实工程生成基础回归测试模板")
    sp_init.add_argument("target")
    sp_init.add_argument("-o", "--out", required=True)
    sp_init.add_argument("--designator", action="append", default=None)
    sp_init.add_argument("--lock", action="append", default=None,
                         help="锁定项：position/footprint/value/no_delete（可重复，默认 position+no_delete）")
    sp_init.add_argument("--baseline", help="绑定基线文件（写入 baseline.sha256）")
    sp_val = sp_sub.add_parser("validate", help="校验测试规格格式与语义约束")
    sp_val.add_argument("spec_file")

    # test
    te = subparsers.add_parser("test", help="对工程执行声明式设计测试")
    te.add_argument("target")
    te.add_argument("--spec", required=True)
    te.add_argument("--baseline", help="基线文件（覆盖 spec.baseline.file）")
    te.add_argument("--profile")
    te.add_argument("-c", "--config")
    te.add_argument("--strict", action="store_true")
    te.add_argument("-f", "--format", choices=("text", "json"), default="text")
    te.add_argument("--html-out", help="额外导出独立单文件 HTML 验收报告（浏览器直接打开）")
    te.add_argument("--expect-sha256", help="CI 独立指定的预期基线语义摘要（覆盖 spec 绑定，防配套文件同时被换）")
    te.add_argument("--expect-full-sha256", help="CI 独立指定的预期基线完整语义摘要（覆盖 effective_identity/pcb_uuid，抗合法基线替换）")

    # regression
    rg = subparsers.add_parser("regression", help="修改前后工程回归测试")
    rg.add_argument("before")
    rg.add_argument("after")
    rg.add_argument("--spec", required=True)
    rg.add_argument("--baseline")
    rg.add_argument("--profile")
    rg.add_argument("-c", "--config")
    rg.add_argument("--strict", action="store_true")
    rg.add_argument("-f", "--format", choices=("text", "json"), default="text")
    rg.add_argument("--html-out", help="额外导出单文件 HTML 验收报告")
    rg.add_argument("--expect-sha256", help="CI 独立指定的预期基线语义摘要")
    rg.add_argument("--expect-full-sha256", help="CI 独立指定的预期基线完整语义摘要（覆盖新增身份字段）")

    # studio
    st = subparsers.add_parser("studio", help="启动本地可视化工作台（仅 127.0.0.1）")
    st.add_argument("target")
    st.add_argument("--compare", help="修改后工程（启用双画布对比）")
    st.add_argument("--spec", help="设计测试规格文件")
    st.add_argument("--baseline", help="基线文件")
    st.add_argument("--material-snapshot", help="启动时受管的可信物料快照（GET 参数不接受任意本机路径）")
    st.add_argument("--port", type=int, default=8765)
    st.add_argument("--profile")
    st.add_argument("-c", "--config")
    st.add_argument("--no-browser", action="store_true")

    # bridge
    br = subparsers.add_parser("bridge", help="启动扩展本地只读直连桥（仅 127.0.0.1）")
    br.add_argument("target", nargs="?", help="工程目录或 .eprj3 索引（使用 --demo 时可省略）")
    br.add_argument("--demo", action="store_true", help="直接启动随包声明式破坏改版演示桥")
    br.add_argument("--compare", help="修改后工程（启用对比与 Verified Fix）")
    br.add_argument("--spec", help="设计测试规格文件")
    br.add_argument("--baseline", help="基线文件")
    br.add_argument("--profile")
    br.add_argument("-c", "--config")
    br.add_argument("--port", type=int, default=8765)
    br.add_argument("--token", help="可选自定义访问令牌（默认随机生成）")


def _load_spec(path: str):
    """所有 RC3 规格文件统一走严格 JSON 加载（拒绝 NaN/Infinity 与坏 JSON）。"""
    from .design_tests import load_spec_file
    return load_spec_file(path)


def _resolve_baseline(spec: dict, override: str | None, spec_file: str) -> dict | None:
    from .baseline import load_baseline
    path = override
    if not path:
        b = spec.get("baseline") or {}
        if b.get("file"):
            cand = Path(b["file"])
            if not cand.is_absolute():
                cand = Path(spec_file).resolve().parent / cand
            path = str(cand)
    if path and Path(path).is_file():
        return load_baseline(path)
    return None


def _render_text(result: dict) -> str:
    lines = []
    counts = result.get("counts", {})
    lines.append(f"设计测试验收: {result.get('overall_status')}  (退出码 {result.get('exit_code')})")
    lines.append(f"  通过 {counts.get('pass', 0)} / 失败 {counts.get('fail', 0)} / "
                 f"未知 {counts.get('inconclusive', 0)} / 错误 {counts.get('error', 0)} / "
                 f"跳过 {counts.get('skip', 0)}  (共 {counts.get('total', 0)})")
    if result.get("baseline_warnings"):
        lines.append(f"  基线警告: {', '.join(result['baseline_warnings'])}")
    if result.get("spec_errors"):
        lines.append("  规格错误:")
        for e in result["spec_errors"]:
            lines.append(f"    - {e}")
    icon = {"PASS": "✔", "FAIL": "✘", "INCONCLUSIVE": "?", "ERROR": "!", "SKIP": "-"}
    for r in result.get("results", []):
        lines.append(f"  {icon.get(r['status'], ' ')} [{r['status']}] {r['id']} {r['assertion']} "
                     f"目标={r['target']} 原因={r['reason']}")
        if r["status"] == "FAIL" and r.get("actual"):
            lines.append(f"      实际: {json.dumps(r['actual'], ensure_ascii=False)}")
        if r.get("suggestion"):
            lines.append(f"      建议: {r['suggestion']}")
    return "\n".join(lines)


def dispatch_rc3(args) -> int | None:
    """处理 RC3 命令；非 RC3 命令返回 None。"""
    cmd = args.command
    if cmd == "baseline":
        from .baseline import create_baseline, inspect_baseline
        if args.baseline_cmd == "create":
            bl = create_baseline(args.target, profile=args.profile, config_path=args.config)
            Path(args.out).write_text(json.dumps(bl, ensure_ascii=False, indent=2), encoding="utf-8")
            sys.stdout.write(f"[baseline] 已写入 {args.out}\n")
            sys.stdout.write(f"  semantic_sha256={bl['semantic_sha256']}\n")
            sys.stdout.write(f"  器件 {len(bl['snapshot']['components'])} / 焊盘 {len(bl['snapshot']['pads'])} / "
                             f"走线 {len(bl['snapshot']['tracks'])} / 网络 {len(bl['snapshot']['nets'])}\n")
            return 0
        if args.baseline_cmd == "inspect":
            sys.stdout.write(json.dumps(inspect_baseline(args.baseline_file), ensure_ascii=False, indent=2) + "\n")
            return 0

    if cmd == "spec":
        from .design_tests import generate_candidate_tests, validate_spec
        from .project_parser import parse_eprj3_project
        if args.spec_cmd == "init":
            ir = parse_eprj3_project(args.target).to_dict()
            baseline_sha = None
            baseline_full_sha = None
            if args.baseline:
                from .baseline import load_baseline
                _b = load_baseline(args.baseline)
                baseline_sha = _b.get("semantic_sha256")
                baseline_full_sha = _b.get("full_semantic_sha256")
            spec = generate_candidate_tests(ir, designators=args.designator, locks=args.lock,
                                            baseline_sha=baseline_sha, baseline_full_sha=baseline_full_sha,
                                            baseline_file=Path(args.baseline).name if args.baseline else "baseline.json")
            Path(args.out).write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
            sys.stdout.write(f"[spec] 已生成 {args.out}（{len(spec['tests'])} 条测试）\n")
            return 0
        if args.spec_cmd == "validate":
            try:
                spec = _load_spec(args.spec_file)
            except (OSError, ValueError) as exc:
                sys.stderr.write(f"[规格错误] {exc}\n")
                return 2
            ok, errors = validate_spec(spec)
            sys.stdout.write(json.dumps({"ok": ok, "errors": errors}, ensure_ascii=False, indent=2) + "\n")
            return 0 if ok else 2

    if cmd in ("test", "regression"):
        from .design_tests import run_design_tests, resolve_spec_resources
        from .project_parser import parse_eprj3_project
        try:
            spec = _load_spec(args.spec)
        except (OSError, ValueError) as exc:
            sys.stderr.write(f"[规格错误] {exc}\n")
            return 2
        # 相对资源（material_snapshot/baseline.file）以规格文件目录为解析基准（跨机器可迁移）
        spec = resolve_spec_resources(spec, Path(args.spec).resolve().parent)
        if args.strict and isinstance(spec, dict):
            spec["strict"] = True
        baseline = _resolve_baseline(spec, args.baseline, args.spec)
        if cmd == "test":
            after_ir = parse_eprj3_project(args.target).to_dict()
            before_ir = None
            result = run_design_tests(spec, after_ir, baseline=baseline, profile=args.profile, config_path=args.config,
                                      expected_baseline_sha256=args.expect_sha256,
                                      expected_baseline_full_sha256=args.expect_full_sha256)
        else:
            before_ir = parse_eprj3_project(args.before).to_dict()
            after_ir = parse_eprj3_project(args.after).to_dict()
            result = run_design_tests(spec, after_ir, baseline=baseline, before_ir=before_ir,
                                      profile=args.profile, config_path=args.config,
                                      expected_baseline_sha256=args.expect_sha256,
                                      expected_baseline_full_sha256=args.expect_full_sha256)
        if args.html_out:
            from .html_design_report import render_design_test_html
            html_text = render_design_test_html(result, before_ir=before_ir, after_ir=after_ir, spec=spec)
            Path(args.html_out).write_text(html_text, encoding="utf-8")
            sys.stderr.write(f"[report] 单文件 HTML 验收报告已写入 {args.html_out}\n")
        if args.format == "json":
            sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        else:
            sys.stdout.write(_render_text(result) + "\n")
        return result.get("exit_code", 2)

    if cmd == "studio":
        from .studio import serve_studio
        return serve_studio(args.target, compare=args.compare, spec_path=args.spec,
                            baseline_path=args.baseline, port=args.port, profile=args.profile,
                            config_path=args.config, open_browser=not args.no_browser,
                            material_snapshot_path=args.material_snapshot)

    if cmd == "bridge":
        if not args.demo and not args.target:
            sys.stderr.write("[用法错误] 请指定工程目录或使用 --demo\n")
            return 2
        from .bridge import serve_bridge
        return serve_bridge(
            args.target,
            compare=args.compare,
            spec_path=args.spec,
            baseline_path=args.baseline,
            port=args.port,
            profile=args.profile,
            config_path=args.config,
            demo=args.demo,
            token=args.token,
        )

    return None
