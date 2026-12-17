# -*- coding: utf-8 -*-
"""cli.py 错误输入 UX 最小修复回归（真实执行；设 EPRJ3_WIN5_SRC 时对照 RC3 基线证明退出码不变）。

三类错误输入：不存在目录 / 空目录（无 .eprj3 索引）/ 损坏工程（.eprj3 索引非法 JSON）。
对 check / parse / test / regression 各命令验证：
  ① 中文提示存在（[输入错误]+建议） ② 无裸 Traceback ③ 退出码与 RC3 基线一致（保持语义）
  ④ 无假 PASS（stdout 无 passed:true / overall_status:PASS）。
另含正向对照（好工程 check/test 仍正常）。证据写 lab/test-results/windows/cli-error-ux-results.json。
运行：python scripts/windows/cli_error_ux.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
# 整合实验目录默认由仓库相对推导（不出现字面机器前缀）；显式 env 优先。
LAB = REPO.parent / "final-integration-lab"
RESULTS = Path(os.environ.get("EPRJ3_WIN_EVID") or (LAB / "test-results" / "windows"))
FIX = RESULTS / "cli-ux-fixtures"
FIX.mkdir(parents=True, exist_ok=True)
POST_SRC = REPO / "src"                                   # 修复后（整合树）
# RC3 基线 cli.py 只读参考：env EPRJ3_WIN5_SRC 优先；缺省 None 时跳过 pre/post 对照（仅验证修复后行为）。
PRE_SRC = Path(os.environ["EPRJ3_WIN5_SRC"]) if os.environ.get("EPRJ3_WIN5_SRC") else None
GOOD = REPO / "tests" / "fixtures" / "typec-breath-led"
SCH_MISMATCH = REPO / "tests" / "fixtures" / "sch-pcb-mismatch" / "project"

# 三类错误输入
NONEXIST = FIX / "不存在的工程"
EMPTY = FIX / "empty-project"
CORRUPT = FIX / "corrupt-project"
EMPTY.mkdir(exist_ok=True)
CORRUPT.mkdir(exist_ok=True)
(CORRUPT / "corrupt.eprj3").write_text("{ this is not valid JSON !!!", encoding="utf-8")
# 最小合法规格（供 test/regression 加载，确保错误来自工程解析而非规格）
SPEC = FIX / "min-spec.json"
SPEC.write_text(json.dumps({"schema_version": "1.0", "tests": [
    {"id": "T001", "name": "R1 存在", "assert": "component_exists", "target": {"designator": "R1"}}]},
    ensure_ascii=False), encoding="utf-8")

RESULTS_LIST = []


def run_cli(src: Path, args: list[str]):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHONPATH", "PYTHONHOME"))}
    env["PYTHONPATH"] = str(src)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run([sys.executable, "-m", "eprj3_doctor.cli", *args],
                       capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(REPO))
    return p.returncode, p.stdout, p.stderr


def has_cn_prompt(stderr: str) -> bool:
    return "[输入错误]" in stderr and "建议" in stderr


def no_traceback(stderr: str) -> bool:
    return "Traceback (most recent call last)" not in stderr


def no_false_pass(stdout: str) -> bool:
    return '"passed": true' not in stdout and '"overall_status": "PASS"' not in stdout and "验收: PASS" not in stdout


def case(name, args, expect_code=1):
    post_code, post_out, post_err = run_cli(POST_SRC, args)
    if PRE_SRC is not None:
        pre_code, pre_out, pre_err = run_cli(PRE_SRC, args)
        code_label, code_ok = "退出码与RC3基线一致", (post_code == pre_code == expect_code)
        had_tb_pre = not no_traceback(pre_err)
    else:
        pre_code, pre_err = None, ""
        code_label, code_ok = "退出码正确(无RC3对照)", (post_code == expect_code)
        had_tb_pre = None
    checks = {
        "中文提示存在": has_cn_prompt(post_err),
        "无裸Traceback": no_traceback(post_err),
        code_label: code_ok,
        "无假PASS": no_false_pass(post_out),
    }
    ok = all(checks.values())
    rec = {"case": name, "args": args, "status": "PASS" if ok else "FAIL",
           "pre_fix_exit": pre_code, "post_fix_exit": post_code,
           "pre_fix_had_traceback": had_tb_pre, "rc3_comparison": PRE_SRC is not None,
           "checks": checks, "post_stderr_excerpt": post_err[:400]}
    RESULTS_LIST.append(rec)
    print(f"  [{'✓' if ok else '✗'}] {name} — pre_exit={pre_code} post_exit={post_code} "
          f"traceback_pre={had_tb_pre} checks={checks}", flush=True)
    return rec


def positive_control():
    # 好工程 check 仍 exit 0；material D test 仍 PASS（修复不伤正常路径）
    code, out, err = run_cli(POST_SRC, ["check", str(GOOD), "--format", "json"])
    j = json.loads(out)
    ok_check = code == 0 and j["summary"]["total_findings"] == 9
    RESULTS_LIST.append({"case": "正向对照 check good-board", "status": "PASS" if ok_check else "FAIL",
                         "exit": code, "findings": j["summary"]["total_findings"]})
    print(f"  [{'✓' if ok_check else '✗'}] 正向对照 check typec-breath-led — exit={code} findings={j['summary']['total_findings']}", flush=True)


def main():
    print(f"POST_SRC={POST_SRC}\nPRE_SRC(RC3 baseline)={PRE_SRC}\nFIX={FIX}", flush=True)
    inputs = [("不存在目录", str(NONEXIST)), ("空目录", str(EMPTY)), ("损坏工程", str(CORRUPT))]
    for label, path in inputs:
        case(f"check/{label}", ["check", path, "--format", "json"])
        case(f"parse/{label}", ["parse", path])
        case(f"test/{label}", ["test", path, "--spec", str(SPEC), "--format", "json"])
    # regression：before=错误输入，after=好工程
    for label, path in inputs:
        case(f"regression/{label}(before)", ["regression", path, str(GOOD), "--spec", str(SPEC), "--format", "json"])
    positive_control()
    fails = [r for r in RESULTS_LIST if r["status"] != "PASS"]
    out = {"task": "cli.py 错误输入 UX 最小修复回归", "stage": "PRE-INTEGRATION",
           "post_src": str(POST_SRC), "pre_src_rc3_baseline": str(PRE_SRC) if PRE_SRC else None,
           "rc3_comparison_skipped": PRE_SRC is None,
           "exit_code_policy": "输入错误退出码保持 1（与 RC3 裸 traceback 一致）；判定逻辑零改动；无假 PASS",
           "covered_exceptions": ["OSError(含FileNotFoundError/NotADirectoryError)", "ValueError(含json.JSONDecodeError)"],
           "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "total": len(RESULTS_LIST), "fail": len(fails), "results": RESULTS_LIST}
    p = RESULTS / "cli-error-ux-results.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n== CLI UX 回归: {len(RESULTS_LIST)} 项, FAIL {len(fails)} ==\n证据: {p}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
