"""eprj3-doctor 命令行入口（parse / validate / check）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .coverage import build_coverage, write_diagnostic_bundle
from .project_parser import parse_eprj3_project
from .reporter import (
    page_findings,
    render_compact_json,
    render_json_report,
    render_markdown_report,
    render_terminal_report,
)
from .rules import run_rules
from .rules_config import PROFILES, load_rules_config
from .validator import validate_project_sources


def _force_utf8_stdio() -> None:
    """强制 stdout/stderr 使用 UTF-8。

    Windows 中文控制台默认 GBK（cp936），报告中的 ✔ 等符号与中文会触发
    UnicodeEncodeError / 子管道乱码；统一 UTF-8 后跨平台输出一致。
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eprj3-doctor",
        description="面向嘉立创 EDA 专业版 .eprj3 工程的声明式验收、语义基线回归与离线检查。",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    parse_cmd = subparsers.add_parser("parse", help="解析 .eprj3 工程目录或索引文件")
    parse_cmd.add_argument("target", help=".eprj3 工程目录或 .eprj3 索引文件路径")
    parse_cmd.add_argument("-o", "--out", help="输出中间 JSON 文件路径（省略则打印到标准输出）")
    parse_cmd.add_argument("--validate", action="store_true", help="同时运行 validate-source.js 整文件校验")
    parse_cmd.add_argument("--validator-script", help="显式指定 validate-source.js 路径")
    parse_cmd.add_argument("--lenient", action="store_true", help="将缺失必填字段降级为 warning")

    val_cmd = subparsers.add_parser("validate", help="使用官方 validate-source.js 校验 .eprj3 工程源码文件")
    val_cmd.add_argument("target", help=".eprj3 工程目录或 .eprj3 索引文件路径")
    val_cmd.add_argument("--validator-script", help="显式指定 validate-source.js 路径")
    val_cmd.add_argument("--lenient", action="store_true", help="将缺失必填字段降级为 warning")
    val_cmd.add_argument("--no-schema", action="store_true", help="跳过 JSON Schema 字段检查")
    val_cmd.add_argument("--quiet", action="store_true", help="忽略 info 级信息")

    chk_cmd = subparsers.add_parser("check", help="对 .eprj3 工程执行 8 项离线体检并输出报告")
    chk_cmd.add_argument("target", help=".eprj3 工程目录或 .eprj3 索引文件路径")
    chk_cmd.add_argument(
        "-f",
        "--format",
        choices=("text", "json", "json-compact", "markdown"),
        default="text",
        help="标准输出报告格式：text（默认彩色终端）/ json / json-compact（面向机器紧凑 JSON）/ markdown",
    )
    chk_cmd.add_argument("--limit", type=int, default=None, help="findings 明细每页上限（省略不限；summary 始终全量）")
    chk_cmd.add_argument("--offset", type=int, default=0, help="findings 明细起始偏移（分页）")
    chk_cmd.add_argument("--rule-id", help="按规则 id 过滤 findings 明细（如 W001）")
    chk_cmd.add_argument("--severity", choices=("error", "warning", "info"), help="按严重度过滤 findings 明细")
    chk_cmd.add_argument("-c", "--config", help="自定义规则配置文件路径（JSON）")
    chk_cmd.add_argument(
        "--profile",
        choices=sorted(PROFILES),
        default=None,
        help="工艺配置档预设（jlcpcb-standard / jlcpcb-precision / prototype-relaxed）；"
        "与工程根目录 .eprj3doctor.json 及 --config 按优先级叠加",
    )
    chk_cmd.add_argument("--json-out", help="额外输出 JSON 体检报告文件路径")
    chk_cmd.add_argument("--md-out", help="额外输出 Markdown 体检报告文件路径")
    chk_cmd.add_argument("--strict", action="store_true", help="严格模式：存在 warning 也返回非零退出码")
    chk_cmd.add_argument("--no-color", action="store_true", help="禁用终端 ANSI 彩色输出")
    chk_cmd.add_argument(
        "--ai-report",
        action="store_true",
        help="静态体检后追加可选 AI 诊断解读（OpenAI 兼容接口，需 EPRJ3_AI_API_KEY / EPRJ3_AI_MODEL）",
    )
    chk_cmd.add_argument("--ai-model", help="AI 模型版本（覆盖 EPRJ3_AI_MODEL，如 deepseek-chat）")
    chk_cmd.add_argument("--ai-api-base", help="OpenAI 兼容 API base url（覆盖 EPRJ3_AI_API_BASE）")
    chk_cmd.add_argument("--ai-timeout", type=float, default=60, help="AI 请求超时秒数（默认 60）")
    chk_cmd.add_argument(
        "--ai-log",
        help="把 AI 请求/响应归档为 UTF-8 JSON 文件（赛事复现用，不含 API key）",
    )
    chk_cmd.add_argument(
        "--show-effective-config",
        action="store_true",
        help="只打印有效配置（profile/sources/sha256/disabled）与规则状态 JSON 后退出 0，不跑体检",
    )
    chk_cmd.add_argument(
        "--diagnostic-bundle",
        metavar="PATH.zip",
        help="输出脱敏诊断包（zip）：环境/覆盖率计数/告警类型+行号/匿名化 findings；写包后打印包内清单",
    )

    fix_cmd = subparsers.add_parser(
        "apply-fix",
        help="执行 safe 修复动作（强制备份或输出副本），修复后自动复检 resolved/remaining/new",
    )
    fix_cmd.add_argument("target", help=".eprj3 工程目录或索引文件路径")
    fix_cmd.add_argument(
        "--action-id",
        action="append",
        default=None,
        help="只执行指定 action_id（可重复，来自 suggest_fixes / MCP suggest_fixes）；省略则执行全部 safe",
    )
    fix_cmd.add_argument("--out-dir", help="把修复副本输出到该目录（原工程零接触）")
    fix_cmd.add_argument("--in-place", action="store_true", help="就地修改（必须配合 --backup）")
    fix_cmd.add_argument("--backup", action="store_true", help="就地修改前整树备份到 <工程名>.backup-<UTC时间戳>")
    fix_cmd.add_argument("--dry-run", action="store_true", help="只校验动作可行性，不写任何文件")
    fix_cmd.add_argument(
        "--backend",
        choices=("auto", "lceda", "text"),
        default="auto",
        help="写入后端：auto=有客户端用官方对象 API 否则文本补丁；lceda=官方 API（仅 move_silkscreen 已验证）；text=实验性文本补丁",
    )
    fix_cmd.add_argument("-c", "--config", help="自定义规则配置文件路径（JSON）")
    fix_cmd.add_argument(
        "--profile",
        choices=sorted(PROFILES),
        default=None,
        help="工艺配置档预设（与 check 同语义）",
    )

    demo_cmd = subparsers.add_parser(
        "demo",
        help="重放随包分发的声明式验收 + 基线回归样例（离线、真实 CLI 子进程）",
    )
    demo_cmd.add_argument(
        "--evidence-dir",
        default=None,
        help="证据输出目录；省略时源码模式写入仓内样例 evidence，安装模式写入当前目录 eprj3-doctor-demo-evidence",
    )
    demo_cmd.add_argument(
        "--doctor",
        default=None,
        help="可选：指定另一个同版本 eprj3-doctor 可执行文件运行重放",
    )

    subparsers.add_parser(
        "mcp",
        help="启动 MCP stdio 服务器，供 AI Agent 宿主调用体检 / 解析 / 校验工具",
    )

    subparsers.add_parser(
        "env",
        help="环境自检：Python/工具版本、Node/官方校验脚本/客户端/AI 配置可用性（JSON，密钥脱敏）",
    )

    from .cli_rc3 import register_rc3_subcommands
    register_rc3_subcommands(subparsers)

    return parser


def _format_input_error(exc: Exception, args) -> str:
    """把工程加载/解析等输入异常转为清晰中文提示（原因+建议），替代裸 traceback。

    退出码语义不变：此类错误原本以未捕获异常退出 1，这里仍返回 1（非假 PASS，
    不输出体检/测试报告）。断言/判定逻辑不受影响。
    """
    target = (getattr(args, "target", None) or getattr(args, "before", None)
              or getattr(args, "spec", None))
    msg = str(exc)
    if isinstance(exc, json.JSONDecodeError):
        reason = "工程索引或输入文件不是合法 JSON（文件损坏或格式错误）"
        action = "确认工程/规格文件完整未损坏；必要时从嘉立创 EDA 专业版重新导出工程。"
    elif isinstance(exc, FileNotFoundError) and "索引文件" in msg:
        reason = "目录中缺少 .eprj3 索引文件（空目录或不是受支持的工程结构）"
        action = "请指向嘉立创 EDA 专业版导出的 .eprj3 工程文件夹（根目录含 *.eprj3 索引文件），或重新导出工程。"
    elif isinstance(exc, FileNotFoundError):
        reason = "路径不存在，或不是 .eprj3 工程目录/索引文件"
        action = "检查路径拼写与是否存在；目标应为 .eprj3 工程文件夹或 .eprj3 索引文件。"
    elif isinstance(exc, NotADirectoryError):
        reason = "路径不是目录"
        action = "请提供 .eprj3 工程文件夹路径（而非单个无关文件）。"
    elif isinstance(exc, ValueError):
        reason = "工程结构/内容无法解析（损坏或非工程结构）"
        action = "确认工程来自嘉立创 EDA 专业版且文件完整；必要时重新导出。"
    else:
        reason = "读取工程/输入文件失败"
        action = "检查路径与文件可读性后重试。"
    lines = [f"[输入错误] {reason}。"]
    if target:
        lines.append(f"  目标：{target}")
    lines.append(f"  详情：{msg}")
    lines.append(f"  建议：{action}")
    lines.append("  （退出码 1；未输出体检/测试报告，不构成 PASS。）")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _dispatch(args)
    except (OSError, ValueError) as exc:
        # 工程加载/解析等输入错误：清晰中文提示替代裸 traceback。
        # 退出码保持 1（与原未捕获异常退出码一致；非假 PASS，不输出报告）。
        sys.stderr.write(_format_input_error(exc, args) + "\n")
        return 1


def _dispatch(args) -> int:
    from .cli_rc3 import dispatch_rc3
    rc3_code = dispatch_rc3(args)
    if rc3_code is not None:
        return rc3_code

    if args.command == "demo":
        from .demo_declarative import main as demo_main
        return demo_main(
            (["--evidence-dir", args.evidence_dir] if args.evidence_dir else [])
            + (["--doctor", args.doctor] if args.doctor else []),
            generator="eprj3-doctor demo",
        )

    if args.command == "parse":
        parsed = parse_eprj3_project(args.target)
        payload = dict(parsed.to_dict())
        try:
            parse_cfg = load_rules_config(project_dir=parsed.project_dir)
        except ValueError:
            parse_cfg = load_rules_config()
        payload["coverage"] = build_coverage(payload, parse_cfg, {})
        exit_code = 0
        if args.validate:
            val_report = validate_project_sources(
                parsed.project_dir,
                validator_script=args.validator_script,
                lenient=args.lenient,
            )
            payload["format_validation"] = val_report
            if not val_report["ok"]:
                exit_code = 1

        text = json.dumps(payload, ensure_ascii=False, indent=2)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text + "\n")
        return exit_code

    if args.command == "validate":
        target = Path(args.target).resolve()
        project_dir = target.parent if target.is_file() else target
        report = validate_project_sources(
            project_dir,
            validator_script=args.validator_script,
            lenient=args.lenient,
            no_schema=args.no_schema,
            quiet=args.quiet,
        )
        sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        return 0 if report["ok"] else 1

    if args.command == "check":
        parsed = parse_eprj3_project(args.target)
        try:
            cfg = load_rules_config(
                args.config, profile=args.profile, project_dir=parsed.project_dir
            )
        except ValueError as exc:
            sys.stderr.write(f"[配置错误] {exc}\n")
            return 2
        if args.show_effective_config:
            cov = build_coverage(
                parsed.to_dict(), cfg, {}, profile=args.profile, config_path=args.config
            )
            sys.stdout.write(
                json.dumps(
                    {"effective_config": cov["effective_config"], "rules": cov["rules"]},
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n"
            )
            return 0
        report = run_rules(parsed.to_dict(), cfg)
        report["coverage"] = build_coverage(
            parsed.to_dict(), cfg, report, profile=args.profile, config_path=args.config
        )

        if args.ai_report:
            from .ai_report import (
                AiReportError,
                build_request_body,
                request_ai_analysis,
                resolve_ai_config,
                utc_now_iso,
            )

            try:
                ai_cfg = resolve_ai_config(model=args.ai_model, api_base=args.ai_api_base)
            except AiReportError as exc:
                sys.stderr.write(f"[AI 诊断] 配置缺失，已中止（退出码 2，未输出体检报告）：{exc}\n")
                return 2

            capture: dict = {}
            log_entry: dict = {
                "request_body": build_request_body(report, model=ai_cfg["model"]),
                "model": ai_cfg["model"],
                "api_base": ai_cfg["api_base"],
                "requested_at": utc_now_iso(),
                "project_name": report.get("project", {}).get("name"),
                "summary": report.get("summary", {}),
            }
            try:
                ai_result = request_ai_analysis(
                    report,
                    model=ai_cfg["model"],
                    api_base=ai_cfg["api_base"],
                    api_key=ai_cfg["api_key"],
                    timeout=args.ai_timeout,
                    capture=capture,
                )
            except AiReportError as exc:
                sys.stderr.write(
                    f"[AI 诊断] 警告：AI 诊断失败，已降级为纯静态体检报告（退出码不受影响）：{exc}\n"
                )
                report["ai_analysis"] = {"error": str(exc)}
                log_entry["error"] = str(exc)
            else:
                report["ai_analysis"] = ai_result
                log_entry["requested_at"] = ai_result.get("requested_at", log_entry["requested_at"])
                log_entry["provider"] = ai_result.get("provider", "openai-compatible")
            if "response_body" in capture:
                log_entry["response_body"] = capture["response_body"]
                if isinstance(capture["response_body"], dict):
                    log_entry["request_id"] = capture["response_body"].get("id")

            if args.ai_log:
                try:
                    Path(args.ai_log).write_text(
                        json.dumps(log_entry, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                except OSError as exc:
                    sys.stderr.write(f"[AI 诊断] 警告：AI 归档日志写入失败 {args.ai_log}：{exc}\n")

        if args.diagnostic_bundle:
            manifest = write_diagnostic_bundle(
                args.diagnostic_bundle,
                parsed.to_dict(),
                report,
                report["coverage"],
                tool_version=__version__,
            )
            sys.stdout.write(f"[diagnostic-bundle] 已写入: {manifest['path']}\n")
            sys.stdout.write("包内清单（供预览确认）:\n")
            for entry in manifest["entries"]:
                sys.stdout.write(f"  {entry['name']} ({entry['bytes']} bytes)\n")
            sys.stdout.write(
                f"  warnings={manifest['warnings_count']} findings={manifest['findings_count']}\n"
            )
            sys.stdout.write(
                "隐私边界: 已去除坐标/网络名/位号/器件型号/BOM/工程名/原文/绝对路径；"
                "对象 id 以 sha1[:12] 匿名化。\n"
            )
            summary = report["summary"]
            if summary["error"] > 0 or (args.strict and summary["warning"] > 0):
                return 1
            return 0

        if args.format == "json":
            if args.limit is not None or args.offset or args.rule_id or args.severity:
                page, meta = page_findings(
                    report, limit=args.limit, offset=args.offset,
                    rule_id=args.rule_id, severity=args.severity,
                )
                report["findings"] = page
                report["findings_pagination"] = meta
            sys.stdout.write(render_json_report(report) + "\n")
        elif args.format == "json-compact":
            sys.stdout.write(
                render_compact_json(
                    report, limit=args.limit, offset=args.offset,
                    rule_id=args.rule_id, severity=args.severity, indent=2,
                )
                + "\n"
            )
        elif args.format == "markdown":
            sys.stdout.write(render_markdown_report(report))
        else:
            use_color = (not args.no_color) and sys.stdout.isatty()
            sys.stdout.write(render_terminal_report(report, use_color=use_color) + "\n")

        if args.json_out:
            Path(args.json_out).write_text(render_json_report(report), encoding="utf-8")
        if args.md_out:
            Path(args.md_out).write_text(render_markdown_report(report), encoding="utf-8")

        summary = report["summary"]
        has_error = summary["error"] > 0
        has_warning = summary["warning"] > 0
        if has_error or (args.strict and has_warning):
            return 1
        return 0

    if args.command == "apply-fix":
        from .apply_fix import apply_actions
        from .fix_contract import suggest_fixes, verify_fix

        parsed = parse_eprj3_project(args.target)
        try:
            cfg = load_rules_config(
                args.config, profile=args.profile, project_dir=parsed.project_dir
            )
        except ValueError as exc:
            sys.stderr.write(f"[配置错误] {exc}\n")
            return 2
        before = run_rules(parsed.to_dict(), cfg)
        actions = suggest_fixes(before, parsed.to_dict())
        if args.action_id:
            wanted = set(args.action_id)
            actions = [a for a in actions if a["action_id"] in wanted]
            missing = wanted - {a["action_id"] for a in actions}
            if missing:
                sys.stderr.write(f"[apply-fix] 未知 action_id: {sorted(missing)}\n")
                return 2
        else:
            actions = [a for a in actions if a["risk_level"] == "safe"]
        if not actions:
            sys.stderr.write("[apply-fix] 无可执行的 safe 动作\n")
            return 0
        try:
            result = apply_actions(
                parsed.project_dir,
                actions,
                out_dir=args.out_dir,
                in_place=args.in_place,
                backup=args.backup,
                dry_run=args.dry_run,
                backend=args.backend,
            )
        except ValueError as exc:
            sys.stderr.write(f"[apply-fix] {exc}\n")
            return 2
        payload: dict = dict(result)
        if not args.dry_run and result["applied"]:
            after_parsed = parse_eprj3_project(result["work_dir"])
            after = run_rules(after_parsed.to_dict(), cfg)
            scope = {
                "rule_ids": sorted({a["rule_id"] for a in actions if a.get("rule_id")}),
                "designators": sorted(
                    {
                        (a.get("verify_hint") or {}).get("designator")
                        for a in actions
                        if (a.get("verify_hint") or {}).get("designator")
                    }
                ),
            }
            payload["verify"] = verify_fix(before, after, scope)
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        if args.dry_run:
            return 0
        if not result["applied"]:
            return 1
        if payload.get("verify", {}).get("new"):
            sys.stderr.write(
                "[apply-fix] 警告：修复后出现新问题（见 verify.new），必要时用备份回滚\n"
            )
            return 1
        return 0

    if args.command == "mcp":
        from .mcp_server import serve_stdio

        return serve_stdio()

    if args.command == "env":
        import os
        import platform
        import shutil

        validator_script = os.environ.get("EPRJ3_VALIDATE_SOURCE_JS")
        sibling = Path(__file__).resolve().parents[2] / "easyeda-format-skill"
        ai_key = os.environ.get("EPRJ3_AI_API_KEY")
        payload = {
            "schema_version": "eprj3-doctor.env/v1",
            "tool_version": __version__,
            "python": platform.python_version(),
            "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
            "node": shutil.which("node"),
            "validator_script": validator_script or ("sibling:easyeda-format-skill" if sibling.is_dir() else None),
            "lceda_pro": shutil.which("lceda-pro"),
            "ai": {
                "api_key_set": bool(ai_key),
                "api_key_masked": (ai_key[:4] + "…" + ai_key[-2:]) if ai_key and len(ai_key) > 8 else None,
                "model": os.environ.get("EPRJ3_AI_MODEL"),
                "api_base": os.environ.get("EPRJ3_AI_API_BASE"),
                "local_no_key": os.environ.get("EPRJ3_AI_LOCAL_NO_KEY"),
            },
            "mcp_allowed_roots": os.environ.get("EPRJ3_MCP_ALLOWED_ROOTS"),
            "call_order": ["check", "suggest_fixes(MCP)", "apply-fix --out-dir 副本", "verify_fix(MCP)"],
        }
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
