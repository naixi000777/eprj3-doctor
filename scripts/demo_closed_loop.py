#!/usr/bin/env python3
"""最小可信闭环演示：查 → 建议 → 安全修复（带备份/副本）→ 复检归零，全程归档可重放。

用法：python scripts/demo_closed_loop.py [--fixture silk-over-pad] [--out <全新或本项目生成目录>]
缺省在仓库外系统临时区新建唯一目录，不写入仓库 docs/closed-loop。
流程：check_project 等价静态体检 → suggest_fixes（safe/manual 分级）→ apply-fix 等价执行
（输出副本，原工程零接触）→ verify_fix 复检 → 归档 before/after 工程、动作清单、复检结果与重放命令。
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "src"))

from eprj3_doctor.apply_fix import apply_actions  # noqa: E402
from eprj3_doctor.fix_contract import suggest_fixes, verify_fix  # noqa: E402
from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402
from rc3_demo_prepare import OutputSafetyError, prepare_output_dir  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fixture", default="silk-over-pad")
    ap.add_argument("--out", default=None, help="输出目录（缺省新建仓库外唯一目录；默认不写仓库 docs）")
    ap.add_argument("--force", action="store_true", help="仅覆盖带本项目 marker 的生成目录；须 --confirm-scope")
    ap.add_argument("--confirm-scope", default=None, help="二次确认：必须等于 --out 解析后的精确路径")
    ap.add_argument("--backend", choices=("auto", "text", "lceda"), default="auto")
    args = ap.parse_args()

    src = REPO / "tests" / "fixtures" / args.fixture / "project"
    if not src.is_dir():
        raise SystemExit(f"样例源不存在: {src}")
    try:
        out = prepare_output_dir(
            args.out,
            repo=REPO,
            source=src,
            force=args.force,
            confirm_scope=args.confirm_scope,
            generator="demo-closed-loop",
        )
    except OutputSafetyError as exc:
        raise SystemExit(str(exc)) from None

    ir = parse_eprj3_project(src).to_dict()
    before = run_rules(ir)
    actions = suggest_fixes(before, ir)
    safe = [a for a in actions if a["risk_level"] == "safe"]
    manual = [a for a in actions if a["risk_level"] == "manual"]
    print(f"[1/4] check: error={before['summary']['error']} warning={before['summary']['warning']}")
    print(f"[2/4] suggest: {len(safe)} safe / {len(manual)} manual")

    after_dir = out / "after-project"
    result = apply_actions(src, safe, out_dir=after_dir, backend=args.backend)
    print(f"[3/4] apply: {len(result['applied'])} applied, {len(result['skipped'])} skipped -> {after_dir}")

    after = run_rules(parse_eprj3_project(after_dir).to_dict())
    scope = {
        "rule_ids": sorted({a["rule_id"] for a in safe}),
        "designators": sorted(
            {(a.get("verify_hint") or {}).get("designator") for a in safe if (a.get("verify_hint") or {}).get("designator")}
        ),
    }
    verification = verify_fix(before, after, scope)
    print(
        f"[4/4] verify: resolved={len(verification['resolved'])} remaining={len(verification['remaining'])} "
        f"new={len(verification['new'])} zeroed={verification['zeroed']} scoped_zeroed={verification['scoped_zeroed']}"
    )

    shutil.copytree(src, out / "before-project")
    log = {
        "schema_version": "eprj3-doctor.closed-loop/v1",
        "fixture": args.fixture,
        "before_summary": before["summary"],
        "actions": actions,
        "apply_result": {k: result[k] for k in ("applied", "skipped", "work_dir", "backup_dir", "manifest_path")},
        "verify": verification,
        "after_summary": after["summary"],
        "replay_commands": [
            f"eprj3-doctor check tests/fixtures/{args.fixture}/project --format json",
            f"eprj3-doctor apply-fix tests/fixtures/{args.fixture}/project --out-dir <副本目录>",
            "eprj3-doctor check <副本目录> --format json   # 对比归零",
            f"python scripts/demo_closed_loop.py --fixture {args.fixture} --out <全新或本项目生成目录>",
        ],
    }
    (out / "run-log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "REPLAY.md").write_text(
        "# 闭环重放说明\n\n"
        f"- 样例：`tests/fixtures/{args.fixture}/project`（before-project/ 为原件副本）\n"
        "- after-project/ 为 safe 动作应用后的副本；run-log.json 含动作清单/复检三分类/重放命令\n"
        "- 一键重放：`python scripts/demo_closed_loop.py --out <全新或本项目生成目录>`（缺省新建唯一目录，不写仓库 docs）\n"
        "- 客户端 round-trip 确认见 docs/EDA_CROSSCHECK.md 追加节\n",
        encoding="utf-8",
    )
    ok = verification["scoped_zeroed"] and not verification["new"]
    print("CLOSED_LOOP", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
