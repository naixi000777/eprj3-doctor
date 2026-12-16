#!/usr/bin/env python3
"""一键复现全部验收证据（跨平台，纯标准库）。

用法（仓库根目录）：
    python scripts/reproduce_all.py                 # 建独立 venv 安装并复现
    python scripts/reproduce_all.py --skip-venv     # 用当前环境（需已 pip install .）
    python scripts/reproduce_all.py --validator <path>  # 指定 validate-source.js 或官方仓库目录

复现链：安装 → 全量单测/集成测试 → 7+ fixture 对照 → MCP stdio 协议自检 → AI 层本地 mock 测试。
任一步失败即非零退出；全程输出可存档供评审核验。
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    print(f"\n$ {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, cwd=REPO, check=False, **kw)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-venv", action="store_true")
    ap.add_argument("--validator", default=os.environ.get("EPRJ3_VALIDATE_SOURCE_JS", ""))
    args = ap.parse_args()

    env = {**os.environ}
    if args.validator:
        env["EPRJ3_VALIDATE_SOURCE_JS"] = args.validator
    else:
        sibling = REPO.parent / "easyeda-format-skill"
        if sibling.exists():
            env["EPRJ3_VALIDATE_SOURCE_JS"] = str(sibling)

    py = sys.executable
    if not args.skip_venv:
        vdir = REPO / ".repro-venv"
        if not vdir.exists():
            print("== 创建独立 venv ==", flush=True)
            venv.create(vdir, with_pip=True)
        py = str(vdir / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
        r = run([py, "-m", "pip", "install", "--quiet", str(REPO)])
        if r.returncode:
            return r.returncode

    steps: list[tuple[str, list[str]]] = [
        ("全量单元/集成测试", [py, "-m", "unittest", "discover", "-s", "tests", "-v"]),
    ]
    fixtures = sorted(p for p in (REPO / "tests" / "fixtures").iterdir() if (p / "run.py").is_file())
    for fx in fixtures:
        steps.append((f"fixture {fx.name}", [py, str(fx / "run.py")]))
    steps.append(("MCP stdio 协议自检", [py, "-m", "unittest", "tests.test_mcp", "-v"]))
    steps.append(("AI 层本地 mock（无外网）", [py, "-m", "unittest", "tests.test_ai_report", "tests.test_ai_providers", "-v"]))

    failed: list[str] = []
    for name, cmd in steps:
        print(f"\n===== {name} =====", flush=True)
        r = run(cmd, env=env)
        if r.returncode:
            failed.append(name)

    print("\n===== 复现汇总 =====", flush=True)
    for name, _ in steps:
        print(f"{'FAIL' if name in failed else 'PASS'}  {name}", flush=True)
    if failed:
        print(f"\n{len(failed)} 步失败", flush=True)
        return 1
    print("\n全部复现通过", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())