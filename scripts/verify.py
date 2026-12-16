#!/usr/bin/env python3
"""统一核验入口：区分 LIVE PASS / ARCHIVED / SKIP / NOT RUN / FAIL，绝不把 SKIP 混入 PASS。

用法（仓库根目录，先 pip install .）：
    python scripts/verify.py --offline      # 纯 Python、无外网：安装/CLI/离线测试/fixture 对象级断言/MCP/AI mock
    python scripts/verify.py --integration  # 追加官方 validate-source.js 集成（需 Node.js + 校验器）
    python scripts/verify.py --all          # 追加归档证据完整性校验与可选 live 环境探测（不自动调用客户端/模型）

退出码：0=无 FAIL；1=存在 FAIL。SKIP/NOT RUN/ARCHIVED 不影响退出码但逐条列明原因。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

RESULTS: list[tuple[str, str, str]] = []


def record(state: str, name: str, detail: str = "") -> None:
    RESULTS.append((state, name, detail))
    print(f"[{state}] {name}" + (f" — {detail}" if detail else ""), flush=True)


def _filter_suite(suite: unittest.TestSuite, exclude_class: str) -> unittest.TestSuite:
    out = unittest.TestSuite()
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            out.addTest(_filter_suite(item, exclude_class))
        elif type(item).__name__ != exclude_class:
            out.addTest(item)
    return out


def run_suite(suite: unittest.TestSuite) -> bool:
    runner = unittest.TextTestRunner(verbosity=1, stream=sys.stdout)
    return runner.run(suite).wasSuccessful()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--integration", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    do_integration = args.integration or args.all
    do_all = args.all

    print("EPRJ3-DOCTOR RELEASE VERIFICATION\n", flush=True)

    # 1. 安装与 CLI 入口
    try:
        import eprj3_doctor

        record("PASS", "Installation and CLI entrypoint", f"version {eprj3_doctor.__version__}")
    except ImportError as exc:
        record("FAIL", "Installation and CLI entrypoint", str(exc))
        return 1
    r = subprocess.run([sys.executable, "-m", "eprj3_doctor.cli", "--version"], capture_output=True, text=True)
    if r.returncode != 0:
        record("FAIL", "CLI --version", r.stderr.strip())
    else:
        record("PASS", "CLI --version", r.stdout.strip())

    # 2. 离线测试（排除官方校验器集成类）
    loader = unittest.TestLoader()
    suite = _filter_suite(loader.discover(str(REPO / "tests")), "ValidateSourceIntegrationTest")
    ok = run_suite(suite)
    record("PASS" if ok else "FAIL", "Offline suite (parser/rules/fixtures/MCP/AI-mock/encoding/apply-fix)")

    # 3. fixture 逐条对象级断言（runner 退出码 0 = 断言通过；被测 CLI 退出码见 expected.json）
    fx_ok = True
    for fx in sorted((REPO / "tests" / "fixtures").iterdir()):
        run_py = fx / "run.py"
        if not run_py.is_file():
            continue
        r = subprocess.run([sys.executable, str(run_py)], capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            fx_ok = False
            record("FAIL", f"fixture {fx.name}", r.stdout.strip()[-300:])
        else:
            record("PASS", f"fixture {fx.name} (object-level assertions)", r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")
    if not fx_ok:
        record("FAIL", "Fixture suite aggregate")

    # 4. 官方校验器集成
    if do_integration:
        node = shutil.which("node")
        validator = None
        try:
            from eprj3_doctor.validator import resolve_validate_source_js

            validator = resolve_validate_source_js()
        except Exception as exc:
            validator = None
            val_err = str(exc)
        if not node:
            record("SKIP", "Official validator integration", "Node.js absent")
        elif validator is None:
            record("SKIP", "Official validator integration", f"validator absent: {val_err}")
        else:
            os.environ.setdefault("EPRJ3_VALIDATE_SOURCE_JS", str(validator))
            isuite = unittest.TestSuite()
            for item in loader.discover(str(REPO / "tests")):
                pass
            full = loader.discover(str(REPO / "tests"))
            only = unittest.TestSuite()

            def pick(s):
                for it in s:
                    if isinstance(it, unittest.TestSuite):
                        pick(it)
                    elif type(it).__name__ == "ValidateSourceIntegrationTest":
                        only.addTest(it)

            pick(full)
            ok = run_suite(only)
            record("PASS" if ok else "FAIL", "Official validator integration", str(validator))
    else:
        record("NOT RUN", "Official validator integration", "use --integration / --all")

    # 5. 归档证据完整性
    if do_all:
        r = subprocess.run([sys.executable, str(REPO / "scripts" / "verify_evidence.py")], capture_output=True, text=True)
        if r.returncode == 0:
            record("ARCHIVED", "Evidence integrity (EDA cross-check / MCP inspector / AI runs / closed-loop)", "checksums match")
        else:
            record("FAIL", "Evidence integrity", r.stdout.strip()[-300:] + r.stderr.strip()[-300:])
        record("ARCHIVED", "EDA client cross-check (4.1.123, 9 metrics)", "docs/EDA_CROSSCHECK.md + docs/eda-evidence/")
        record("ARCHIVED", "Real model requests (DeepSeek x2 models, Google Gemini)", "docs/ai-runs/ + docs/AI_COMPAT_MATRIX.md")
        client = shutil.which("lceda-pro") or shutil.which("easyeda-pro")
        record("NOT RUN" if not client else "SKIP", "Live EDA client verification", "manual protocol: docs/EDA_CROSSCHECK.md §11-15" if client else "client absent on this machine")
        record("NOT RUN" if not os.environ.get("EPRJ3_AI_API_KEY") else "SKIP", "Live model call", "explicit --ai-report run required; archives in docs/ai-runs/")
    else:
        record("NOT RUN", "Evidence integrity / live probes", "use --all")

    fails = [x for x in RESULTS if x[0] == "FAIL"]
    print("\n===== SUMMARY =====", flush=True)
    offline_states = [s for s, n, _ in RESULTS if "Offline" in n or "fixture" in n or "CLI" in n or "Installation" in n]
    print(f"Offline verification: {'FAIL' if any(s == 'FAIL' for s in offline_states) else 'PASS'}", flush=True)
    print(f"Live integration: {'NOT RUN' if not do_integration else 'see above'}", flush=True)
    print(f"FAIL count: {len(fails)}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())