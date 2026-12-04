"""eprj3-doctor 命令行入口（阶段 1：解析与格式校验）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .project_parser import parse_eprj3_project
from .validator import validate_project_sources


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eprj3-doctor",
        description="离线解析嘉立创 EDA 专业版 .eprj3 工程并输出结构化中间 JSON 与格式校验结果。",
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

    return parser


def main(argv: list[str] | None = None) -> int:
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

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
