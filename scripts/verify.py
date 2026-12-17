#!/usr/bin/env python3
"""统一核验入口：区分 LIVE PASS / ARCHIVED / SKIP / INCONCLUSIVE / NOT RUN / FAIL，绝不把 SKIP 混入 PASS。

用法（仓库根目录，先 pip install .）：
    python scripts/verify.py --offline      # 纯 Python、无外网：安装/CLI/离线测试/fixture 对象级断言/MCP/AI mock
    python scripts/verify.py --integration  # 追加官方 validate-source.js 集成（需 Node.js + 校验器）
    python scripts/verify.py --all          # 追加真实仓库证据校验（清单/对账账本/矩阵）与可选 live 环境探测（不自动调用客户端/模型）

Python 3.10 验证工具兼容性：本脚本会导入 scripts/competition 质量门工具，Python 3.10 需先安装
scripts/competition/requirements-verify-py310.txt 中的测试/验证专用 tomli 回移；Python 3.11+
使用标准库 tomllib，无需额外包。核心 eprj3_doctor 运行时仍为零第三方依赖。

统计语义（评审 P0.2）：run_suite 用 unittest.TestResult 收集，五桶分别计数并打印——
    passed / failed / errors / INCONCLUSIVE（skip reason 含 REQUEST_TIMEOUT 或 冷启动）/ SKIP（环境缺失：
    symlink 权限、无客户端等）。discovered 为发现总数。退出码仅由 failed/errors（及非测试 FAIL 记录）决定；
    SKIP / INCONCLUSIVE / NOT RUN / ARCHIVED 永不影响退出码，未执行的客户端/模型验证永远 NOT RUN/SKIP，绝不 LIVE PASS。
    ARCHIVED 真实模型行从 docs/compat-manifest.json 生成（厂商/模型/共同基准+补充=总数）。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

RESULTS: list[tuple[str, str, str]] = []
COMPAT_MANIFEST = REPO / "docs" / "compat-manifest.json"
BUCKETS = ("passed", "failed", "errors", "inconclusive", "skipped")


def record(state: str, name: str, detail: str = "") -> None:
    RESULTS.append((state, name, detail))
    print(f"[{state}] {name}" + (f" — {detail}" if detail else ""), flush=True)


def _child_env() -> dict:
    """强制子进程 UTF-8，避免 Windows GBK 控制台与父进程 utf-8 解码不一致。"""
    return {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}


def _filter_suite(suite: unittest.TestSuite, exclude_class: str) -> unittest.TestSuite:
    out = unittest.TestSuite()
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            out.addTest(_filter_suite(item, exclude_class))
        elif type(item).__name__ != exclude_class:
            out.addTest(item)
    return out


def classify_skip(reason: str) -> str:
    """skip 分类：超时/冷启动 → INCONCLUSIVE（结果不确定）；其余（symlink 权限/无客户端等）→ SKIP（环境缺失）。"""
    r = reason or ""
    if r.startswith("INCONCLUSIVE") or "REQUEST_TIMEOUT" in r or "冷启动" in r:
        return "INCONCLUSIVE"
    return "SKIP"


def collect_stats(result: unittest.TestResult) -> dict:
    """从 TestResult 计算五桶 + discovered。expectedFailures 视为按预期通过；unexpectedSuccesses 计入 failed。"""
    inconclusive = sum(1 for _, reason in result.skipped if classify_skip(reason) == "INCONCLUSIVE")
    env_skip = len(result.skipped) - inconclusive
    failed = len(result.failures) + len(result.unexpectedSuccesses)
    errors = len(result.errors)
    passed = (
        result.testsRun
        - len(result.failures)
        - len(result.errors)
        - len(result.skipped)
        - len(result.unexpectedSuccesses)
    )
    return {
        "discovered": result.testsRun,
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "inconclusive": inconclusive,
        "skipped": env_skip,
    }


def _fmt_buckets(stats: dict) -> str:
    return (
        f"discovered={stats['discovered']} passed={stats['passed']} failed={stats['failed']} "
        f"errors={stats['errors']} inconclusive={stats['inconclusive']} skipped={stats['skipped']}"
    )


def run_suite(suite: unittest.TestSuite, label: str = "suite") -> dict:
    """用 TestResult 运行 suite，打印失败/错误/跳过明细与五桶计数，返回统计 dict。"""
    result = unittest.TestResult()
    suite.run(result)
    stats = collect_stats(result)
    for test, tb in result.failures:
        print(f"[FAIL] {test.id()}\n{tb}", flush=True)
    for test, tb in result.errors:
        print(f"[ERROR] {test.id()}\n{tb}", flush=True)
    for test, reason in result.skipped:
        print(f"[{classify_skip(reason)}] {test.id()} — {reason}", flush=True)
    print(f"[SUITE] {label}: {_fmt_buckets(stats)}", flush=True)
    return stats


def _merge_stats(total: dict, part: dict) -> None:
    for k in ("discovered", *BUCKETS):
        total[k] = total.get(k, 0) + part.get(k, 0)


def load_compat_manifest() -> dict | None:
    if not COMPAT_MANIFEST.is_file():
        return None
    try:
        return json.loads(COMPAT_MANIFEST.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def archived_ai_name(m: dict) -> str:
    t = m["totals"]
    return (
        f"Real model requests ({t['vendors']} vendors / {t['models']} models / "
        f"{t['common_benchmark_runs']}+{t['extra_model_runs']}={t['total_runs']} runs)"
    )


def archived_ai_detail(m: dict) -> str:
    ct = m.get("channel_types", {})
    proxy = ct.get("third_party_openai_compatible_proxy", {}).get("runs", 0)
    cli = ct.get("local_cli_adapter", {}).get("runs", 0)
    direct = ct.get("official_direct", {}).get("runs", 0)
    return (
        "docs/ai-runs/ + docs/AI_COMPAT_MATRIX.md + docs/compat-manifest.json; "
        f"channels: proxy={proxy} cli={cli} official_direct={direct}"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--integration", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    # F1（净室预演）：进程内 cli_main 会 reconfigure 本进程 stdout；入口先统一 UTF-8 避免混合编码
    from eprj3_doctor.cli import _force_utf8_stdio

    _force_utf8_stdio()
    do_integration = args.integration or args.all
    do_all = args.all

    print("EPRJ3-DOCTOR RELEASE VERIFICATION\n", flush=True)
    suite_stats: dict = {k: 0 for k in ("discovered", *BUCKETS)}

    # 1. 安装与 CLI 入口
    try:
        import eprj3_doctor

        record("PASS", "Installation and CLI entrypoint", f"version {eprj3_doctor.__version__}")
    except ImportError as exc:
        record("FAIL", "Installation and CLI entrypoint", str(exc))
        return 1
    r = subprocess.run(
        [sys.executable, "-m", "eprj3_doctor.cli", "--version"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=_child_env(),
    )
    if r.returncode != 0:
        record("FAIL", "CLI --version", r.stderr.strip())
    else:
        record("PASS", "CLI --version", r.stdout.strip())

    # 2. 离线测试（排除官方校验器集成类）
    loader = unittest.TestLoader()
    suite = _filter_suite(loader.discover(str(REPO / "tests")), "ValidateSourceIntegrationTest")
    off = run_suite(suite, "offline")
    _merge_stats(suite_stats, off)
    off_ok = off["failed"] == 0 and off["errors"] == 0
    record(
        "PASS" if off_ok else "FAIL",
        "Offline suite (parser/rules/fixtures/MCP/AI-mock/encoding/apply-fix)",
        _fmt_buckets(off),
    )

    # 3. fixture 逐条对象级断言（runner 退出码 0 = 断言通过；被测 CLI 退出码见 expected.json）
    fx_ok = True
    for fx in sorted((REPO / "tests" / "fixtures").iterdir()):
        run_py = fx / "run.py"
        if not run_py.is_file():
            continue
        r = subprocess.run(
            [sys.executable, str(run_py)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=_child_env(),
        )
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
        val_err = ""
        try:
            from eprj3_doctor.validator import resolve_validate_source_js

            validator = resolve_validate_source_js()
        except Exception as exc:  # noqa: BLE001
            validator = None
            val_err = str(exc)
        if not node:
            record("SKIP", "Official validator integration", "Node.js absent")
        elif validator is None:
            record("SKIP", "Official validator integration", f"validator absent: {val_err}")
        else:
            os.environ.setdefault("EPRJ3_VALIDATE_SOURCE_JS", str(validator))
            full = loader.discover(str(REPO / "tests"))
            only = unittest.TestSuite()

            def pick(s):
                for it in s:
                    if isinstance(it, unittest.TestSuite):
                        pick(it)
                    elif type(it).__name__ == "ValidateSourceIntegrationTest":
                        only.addTest(it)

            pick(full)
            ist = run_suite(only, "official-validator")
            _merge_stats(suite_stats, ist)
            int_ok = ist["failed"] == 0 and ist["errors"] == 0
            record("PASS" if int_ok else "FAIL", "Official validator integration", f"{validator}; {_fmt_buckets(ist)}")
    else:
        record("NOT RUN", "Official validator integration", "use --integration / --all")

    # 5. 归档证据完整性（真实仓库调用：checksums + reconciliation + compat matrix rows）
    if do_all:
        r = subprocess.run(
            [sys.executable, str(REPO / "scripts" / "verify_evidence.py")],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=_child_env(),
        )
        if r.returncode == 0:
            record(
                "ARCHIVED",
                "Evidence integrity (EDA cross-check / MCP inspector / AI runs / closed-loop)",
                "checksums + archive reconciliation + compat matrix coverage/rows verified",
            )
        else:
            record("FAIL", "Evidence integrity", r.stdout.strip()[-300:] + r.stderr.strip()[-300:])
        # 5b. 许可/来源硬门禁：全树受跟踪+未跟踪非忽略文件、显式 MIT/原创 first-party 根、
        # 旧无许可 13 文件哈希与同源指纹、unresolved 台账。当前树若有未清偿残余必须如实 FAIL。
        r = subprocess.run(
            [sys.executable, str(REPO / "scripts" / "verify_provenance.py"), "--all-tree"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=_child_env(),
        )
        prov_lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        prov_summary = prov_lines[-1] if prov_lines else (r.stderr.strip()[-200:] or "no output")
        if r.returncode == 0:
            record("PASS", "License provenance gate (full tree)", prov_summary)
        else:
            first_fail = next((ln for ln in prov_lines if ln.startswith("[FAIL]")), "")
            record("FAIL", "License provenance gate (full tree)", (prov_summary + ("; " + first_fail if first_fail else ""))[-500:])
        record("ARCHIVED", "EDA client cross-check (4.1.123, 9 metrics)", "docs/EDA_CROSSCHECK.md + docs/eda-evidence/")
        manifest = load_compat_manifest()
        if manifest is None:
            record("FAIL", "Real model requests (compat-manifest)", "docs/compat-manifest.json absent/unreadable; run scripts/build_compat_manifest.py")
        else:
            record("ARCHIVED", archived_ai_name(manifest), archived_ai_detail(manifest))
        # 未执行的 live 验证永远 NOT RUN / SKIP，绝不 LIVE PASS。
        client = shutil.which("lceda-pro") or shutil.which("easyeda-pro")
        record("NOT RUN" if not client else "SKIP", "Live EDA client verification", "manual protocol: docs/EDA_CROSSCHECK.md §11-15" if client else "client absent on this machine")
        record("NOT RUN" if not os.environ.get("EPRJ3_AI_API_KEY") else "SKIP", "Live model call", "explicit --ai-report run required; archives in docs/ai-runs/")
    else:
        record("NOT RUN", "Evidence integrity / live probes", "use --all")

    fails = [x for x in RESULTS if x[0] == "FAIL"]
    print("\n===== SUMMARY =====", flush=True)
    print(f"Test buckets (all suites): {_fmt_buckets(suite_stats)}", flush=True)
    offline_states = [s for s, n, _ in RESULTS if "Offline" in n or "fixture" in n or "CLI" in n or "Installation" in n]
    print(f"Offline verification: {'FAIL' if any(s == 'FAIL' for s in offline_states) else 'PASS'}", flush=True)
    print(f"Live integration: {'NOT RUN' if not do_integration else 'see above'}", flush=True)
    print(f"Non-test FAIL records: {len(fails)}", flush=True)
    print("Exit code driven by failed/errors + FAIL records only; SKIP/INCONCLUSIVE/NOT RUN/ARCHIVED never affect it.", flush=True)
    exit_bad = suite_stats["failed"] + suite_stats["errors"] + len(fails)
    return 1 if exit_bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
