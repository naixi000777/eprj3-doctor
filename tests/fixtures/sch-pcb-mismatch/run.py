"""一条命令运行当前 fixture 案例并比对 expected.json。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = CASE_DIR / "project"
EXPECTED = json.loads((CASE_DIR / "expected.json").read_text(encoding="utf-8"))


def main() -> int:
    exe = shutil.which("eprj3-doctor")
    cmd = [exe] if exe else [sys.executable, "-m", "eprj3_doctor.cli"]
    cmd.extend(["check", str(PROJECT_DIR), "--format", "json"])
    if EXPECTED.get("strict"):
        cmd.append("--strict")

    # 强制子进程 UTF-8 输出，避免 Windows GBK 控制台导致管道解码失败
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False, env=env)
    if proc.returncode != EXPECTED["expected_exit_code"]:
        print(f"[FAIL] {CASE_DIR.name}: exit_code={proc.returncode}, expected={EXPECTED['expected_exit_code']}")
        print(proc.stderr)
        return 1

    report = json.loads(proc.stdout)
    summary = report["summary"]
    if summary["error"] != EXPECTED["expected_error"] or summary["warning"] != EXPECTED["expected_warning"]:
        print(f"[FAIL] {CASE_DIR.name}: summary={summary}, expected={EXPECTED}")
        return 1

    actual_rules = sorted({f["rule_id"] for f in report["findings"]})
    if actual_rules != sorted(EXPECTED["expected_rule_ids"]):
        print(f"[FAIL] {CASE_DIR.name}: rules={actual_rules}, expected={EXPECTED['expected_rule_ids']}")
        return 1

    # 对象级断言（可选字段 findings）：找错器件/找错对象也会失败，而不只是数量对
    expected_findings = EXPECTED.get("findings")
    if expected_findings is not None:
        from collections import Counter

        def key(f):
            e = f.get("extra") or {}
            kind = e.get("scope") or e.get("issue") or (
                "pin" if e.get("pin_number") is not None else ("pad" if e.get("pad_id") else "-")
            )
            return (f["rule_id"], f["location"].get("designator"), kind)

        actual = Counter(key(f) for f in report["findings"])
        want = Counter(
            (x["rule_id"], x.get("designator"), x.get("kind", "-")) for x in expected_findings
        )
        if actual != want:
            print(f"[FAIL] {CASE_DIR.name}: object-level findings mismatch")
            print(f"  actual={dict(actual)}")
            print(f"  expected={dict(want)}")
            return 1

    print(
        f"[PASS] {CASE_DIR.name}: exit={proc.returncode}, "
        f"error={summary['error']}, warning={summary['warning']}, rules={actual_rules}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
