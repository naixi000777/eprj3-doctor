"""eprj3-doctor 命令行入口（parse / validate / check）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .project_parser import parse_eprj3_project
from .reporter import render_json_report, render_markdown_report, render_terminal_report
from .rules import run_rules
from .rules_config import load_rules_config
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
        description="离线解析嘉立创 EDA 专业版 .eprj3 工程并输出体检报告。",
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
        choices=("text", "json", "markdown"),
        default="text",
        help="标准输出报告格式：text（默认彩色终端）/ json / markdown",
    )
    chk_cmd.add_argument("-c", "--config", help="自定义规则配置文件路径（JSON）")
    chk_cmd.add_argument("--json-out", help="额外输出 JSON 体检报告文件路径")
    chk_cmd.add_argument("--md-out", help="额外输出 Markdown 体检报告文件路径")
    chk_cmd.add_argument("--strict", action="store_true", help="严格模式：存在 warning 也返回非零退出码")
    chk_cmd.add_argument("--no-color", action="store_true", help="禁用终端 ANSI 彩色输出")

    subparsers.add_parser(
        "mcp",
        help="启动 MCP stdio 服务器，供 AI Agent 宿主调用体检 / 解析 / 校验工具",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "parse":
        parsed = parse_eprj3_project(args.target)
        payload = dict(parsed.to_dict())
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
        cfg = load_rules_config(args.config)
        report = run_rules(parsed.to_dict(), cfg)

        if args.format == "json":
            sys.stdout.write(render_json_report(report) + "\n")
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

    if args.command == "mcp":
        from .mcp_server import serve_stdio

        return serve_stdio()

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
