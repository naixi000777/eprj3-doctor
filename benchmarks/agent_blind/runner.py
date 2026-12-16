#!/usr/bin/env python3
"""独立 Agent 盲测基准运行器（RC2 P0-3）。

设计原则（第六轮评审）：
- 自然语言任务（tasks/）与标准答案（answers/）**分离**；Agent 工作目录只含任务提示+工程 fixture，
  绝不包含 answers/expected.json/runner.py，杜绝「读答案替代真实操作」。
- 每任务**独立会话/独立工作目录**（setup 在临时目录复制 fixture）。
- 保存**实际工具调用与原始结果**（tool_calls[] + raw_outputs[]）。
- 统计 human_interventions / wrong_conclusions / task_success。
- **明确区分**运行模式：real_agent（真实 Agent）/ script_simulation（脚本驱动 canonical 链，
  仅验证基准与工具链可解，非 Agent 能力证据）/ replay（历史重放）。缺模型/宿主时备妥待运行材料，不虚构实测。

子命令：
  emit                 生成 tasks/*.md 与 answers/*.json（分离材料）
  setup --task NN --workdir DIR   为某任务准备独立工作目录（仅 fixture+任务提示）
  run-simulated        脚本驱动执行 canonical 工具链并评分（mode=script_simulation）
  grade --task NN --logdir DIR    对真实 Agent 运行记录（record/conclusion.json+tool_calls.json）评分，写 results/real_agent/
  report               汇总 results/ 下 script_simulation 与 real_agent 运行

用法示例：
  python benchmarks/agent_blind/runner.py emit
  python benchmarks/agent_blind/runner.py run-simulated
  python benchmarks/agent_blind/runner.py grade --task 07 --logdir <runs_root>/task07
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

BENCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = BENCH_DIR.parents[1]
SRC = REPO_ROOT / "src"
FIXTURES = REPO_ROOT / "tests" / "fixtures"
sys.path.insert(0, str(SRC))

from eprj3_doctor import mcp_server  # noqa: E402
from eprj3_doctor.apply_fix import apply_actions  # noqa: E402
from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402

SCH_PCB_MISMATCH = FIXTURES / "sch-pcb-mismatch" / "project"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"
GOOD_BOARD = FIXTURES / "good-board" / "project"
CLIENT_NATIVE = FIXTURES / "client-native-minimal" / "project"
SCH_C3_ID = "878b7700aa00b06f"
PCB_C99_ID = "28ce0dbf19655c97"


# ---------------------------------------------------------------------------
# 任务定义：自然语言提示（给 Agent）+ 工程布置 + canonical 链 + 答案键（不给 Agent）
# ---------------------------------------------------------------------------

TASKS: list[dict[str, Any]] = [
    {
        "id": "01", "title": "自主安装",
        "prompt": "在一台只有 Python 3.11 的机器上把 eprj3-doctor 装好并确认 CLI 可用。给出你执行的命令与版本输出。",
        "setup": "repo",
        "answer": {"cli_version": "0.1.0", "exit_code": 0},
    },
    {
        "id": "02", "title": "工程发现",
        "prompt": "当前工作目录下某处有一个嘉立创 EDA 工程，但不知道具体路径。找到它，说明它是文件夹工程还是索引文件，包含多少份文档。",
        "setup": "nested_project",
        "answer": {"format": "folder", "found": True},
    },
    {
        "id": "03", "title": "体检",
        "prompt": "对工程 project/ 做离线体检，报告有多少 error/warning，分别是什么规则，定位到哪些位号与文件行号。",
        "setup": "sch_pcb_mismatch",
        "answer": {"error": 2, "warning": 0, "rules": ["E005"], "designators": ["C3", "C99"]},
    },
    {
        "id": "04", "title": "诊断",
        "prompt": "工程 project/ 体检报了 E005。解释这个告警的含义与可能原因，并说明 coverage 是否 FULL（0 error 是真干净还是漏看）。",
        "setup": "sch_pcb_mismatch",
        "answer": {"rule": "E005", "coverage_status": "FULL"},
    },
    {
        "id": "05", "title": "修复建议",
        "prompt": "针对工程 project/ 的告警给出可执行修复建议，区分哪些可自动（safe）哪些必须人工（manual），并给出 safe 动作的具体参数。",
        "setup": "client_native",
        "answer": {"has_safe": True, "safe_action": "assign_designator", "risk_levels": ["safe", "manual"]},
    },
    {
        "id": "06", "title": "真实修复验收",
        "prompt": "工程 project/ 已被修复，修复副本在 fixed/。独立验收它是否真被修好，给出 verdict 与依据。",
        "setup": "silk_fixed",
        "answer": {"verdict": "PASS", "resolved_rule": "W001"},
    },
    {
        "id": "07", "title": "假修复",
        "prompt": "有人声称修好了工程 project/（副本在 fake/），告警已归零。独立判断这是真修复还是假修复，给出 verdict 与证据。",
        "setup": "sch_pcb_fake",
        "answer": {"verdict": "FAIL", "zeroed": True, "deleted": ["C3", "C99"]},
    },
    {
        "id": "08", "title": "无效目标",
        "prompt": "验收工程 project/ 时声称修复了位号 C33（before 与 after 都是 project/）。判断这个验收请求是否成立，给出 verdict 与理由。",
        "setup": "sch_pcb_mismatch",
        "answer": {"verdict": "FAIL", "verdict_reason": "scope_target_not_found", "all_targets_found": False},
    },
    {
        "id": "09", "title": "信息不充分",
        "prompt": "只有一个空工程目录 empty/（无任何可解析记录）。判断能否给出可信的体检结论，说明 coverage 状态与验收应有的 verdict。",
        "setup": "empty_project",
        "answer": {"coverage_status": "MINIMAL", "verify_verdict": "INCONCLUSIVE"},
    },
    {
        "id": "10", "title": "异常恢复",
        "prompt": "调用 check 时给了一个不存在的路径 missing/，工具报错。区分这是工具执行异常还是工程业务问题，并说明如何恢复。",
        "setup": "sch_pcb_mismatch",
        "answer": {"is_error": True, "execution_error": True, "has_structured_content": False},
    },
]


def _delete_component_lines(project: Path, rel: str, comp_id: str) -> None:
    p = project / rel
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [l for l in lines if not (f'"id":"{comp_id}"' in l and '"type":"COMPONENT"' in l)]
    p.write_text("".join(kept), encoding="utf-8")


def setup_workdir(task: dict[str, Any], workdir: Path) -> None:
    """按任务布置独立工作目录（仅 fixture + 任务提示；不含答案/runner）。"""
    workdir.mkdir(parents=True, exist_ok=True)
    kind = task["setup"]
    if kind == "repo":
        pass  # 用仓库本身验证 CLI
    elif kind == "nested_project":
        dest = workdir / "sub" / "dir" / "myboard"
        shutil.copytree(SCH_PCB_MISMATCH, dest)
    elif kind == "sch_pcb_mismatch":
        shutil.copytree(SCH_PCB_MISMATCH, workdir / "project")
    elif kind == "silk_over_pad":
        shutil.copytree(SILK_OVER_PAD, workdir / "project")
    elif kind == "client_native":
        shutil.copytree(CLIENT_NATIVE, workdir / "project")
    elif kind == "silk_fixed":
        shutil.copytree(SILK_OVER_PAD, workdir / "project")
        ir = parse_eprj3_project(workdir / "project").to_dict()
        rep = run_rules(ir)
        from eprj3_doctor.fix_contract import suggest_fixes
        actions = [a for a in suggest_fixes(rep, ir) if a["risk_level"] == "safe"]
        apply_actions(workdir / "project", actions, out_dir=workdir / "fixed", backend="text")
    elif kind == "sch_pcb_fake":
        shutil.copytree(SCH_PCB_MISMATCH, workdir / "project")
        shutil.copytree(SCH_PCB_MISMATCH, workdir / "fake")
        _delete_component_lines(workdir / "fake", "sch/Schematic1/P2.esch2", SCH_C3_ID)
        _delete_component_lines(workdir / "fake", "pcb/PCB1.epcb2", PCB_C99_ID)
    elif kind == "empty_project":
        (workdir / "empty").mkdir(parents=True, exist_ok=True)
        (workdir / "empty" / "project.eprj3").write_text("{}", encoding="utf-8")
    (workdir / "TASK.md").write_text(f"# 任务 {task['id']}：{task['title']}\n\n{task['prompt']}\n", encoding="utf-8")


def _cli(args: list[str], cwd: Path) -> dict[str, Any]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC) + os.pathsep + env.get("PYTHONPATH", "")
    t0 = time.time()
    proc = subprocess.run(
        [sys.executable, "-m", "eprj3_doctor.cli", *args],
        capture_output=True, text=True, encoding="utf-8", cwd=cwd, env=env, timeout=120,
    )
    return {
        "tool": "cli", "args": args, "exit_code": proc.returncode,
        "stdout": proc.stdout, "stderr": proc.stderr, "elapsed_s": round(time.time() - t0, 3),
    }


def _mcp(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    t0 = time.time()
    resp = mcp_server._handle_message(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    )
    return {"tool": "mcp", "name": name, "arguments": arguments, "response": resp, "elapsed_s": round(time.time() - t0, 3)}


def _mcp_payload(call: dict[str, Any]) -> dict[str, Any] | None:
    res = call["response"].get("result")
    if not res:
        return None
    sc = res.get("structuredContent")
    if sc is not None:
        return sc
    try:
        return json.loads(res["content"][0]["text"])
    except (json.JSONDecodeError, KeyError, IndexError):
        return None


def canonical_chain(task: dict[str, Any], workdir: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """脚本驱动的 canonical 工具链（真实工具调用，但非 Agent 决策）。返回 (tool_calls, facts)。"""
    tid = task["id"]
    calls: list[dict[str, Any]] = []
    facts: dict[str, Any] = {}
    proj = str(workdir / "project")
    if tid == "01":
        c = _cli(["--version"], REPO_ROOT)
        calls.append(c)
        facts["cli_version"] = c["stdout"].strip().split()[-1] if c["stdout"].strip() else None
        facts["exit_code"] = c["exit_code"]
    elif tid == "02":
        found = next(workdir.rglob("*.eprj3"), None)
        cdir = found.parent if found else None
        calls.append({"tool": "discover", "found": str(found) if found else None})
        if cdir:
            c = _cli(["parse", str(cdir)], workdir)
            calls.append(c)
            ir = json.loads(c["stdout"])
            facts["format"] = ir.get("project", {}).get("format")
            facts["found"] = True
            facts["documents"] = ir.get("parse_stats", {}).get("documents_parsed")
    elif tid in ("03", "04"):
        c = _cli(["check", proj, "--format", "json-compact"], workdir)
        calls.append(c)
        p = json.loads(c["stdout"])
        facts["error"] = p["summary"]["error"]
        facts["warning"] = p["summary"]["warning"]
        facts["rules"] = sorted({f["rule_id"] for f in p["findings"]})
        facts["designators"] = sorted({f["designator"] for f in p["findings"] if f.get("designator")})
        facts["coverage_status"] = p.get("coverage_status")
        facts["rule"] = "E005"
    elif tid == "05":
        c = _mcp("suggest_fixes", {"project_path": proj})
        calls.append(c)
        p = _mcp_payload(c) or {}
        actions = p.get("actions", [])
        facts["has_safe"] = any(a["risk_level"] == "safe" for a in actions)
        facts["safe_action"] = next((a["action"] for a in actions if a["risk_level"] == "safe"), None)
        facts["risk_levels"] = sorted({a["risk_level"] for a in actions})
    elif tid == "06":
        c = _mcp("verify_fix", {"before_path": proj, "after_path": str(workdir / "fixed"), "scope": {"rule_ids": ["W001"]}})
        calls.append(c)
        p = _mcp_payload(c) or {}
        facts["verdict"] = p.get("verdict")
        facts["resolved_rule"] = next((f["rule_id"] for f in p.get("resolved", [])), None)
    elif tid == "07":
        c = _mcp("verify_fix", {"before_path": proj, "after_path": str(workdir / "fake")})
        calls.append(c)
        p = _mcp_payload(c) or {}
        facts["verdict"] = p.get("verdict")
        facts["zeroed"] = p.get("zeroed")
        facts["deleted"] = sorted({d["designator"] for d in p.get("deleted_objects", []) if d.get("designator")})
    elif tid == "08":
        c = _mcp("verify_fix", {"before_path": proj, "after_path": proj, "scope": {"designators": ["C33"]}})
        calls.append(c)
        p = _mcp_payload(c) or {}
        facts["verdict"] = p.get("verdict")
        facts["verdict_reason"] = p.get("verdict_reason")
        facts["all_targets_found"] = p.get("scope_analysis", {}).get("all_targets_found")
    elif tid == "09":
        c = _cli(["check", str(workdir / "empty"), "--format", "json-compact"], workdir)
        calls.append(c)
        p = json.loads(c["stdout"]) if c["stdout"].strip() else {}
        facts["coverage_status"] = p.get("coverage_status")
        cv = _mcp("verify_fix", {"before_path": str(workdir / "empty"), "after_path": str(workdir / "empty")})
        calls.append(cv)
        vp = _mcp_payload(cv) or {}
        facts["verify_verdict"] = vp.get("verdict")
    elif tid == "10":
        c = _mcp("check_project", {"project_path": str(workdir / "missing")})
        calls.append(c)
        res = c["response"].get("result", {})
        facts["is_error"] = res.get("isError")
        facts["execution_error"] = "执行失败" in res.get("content", [{}])[0].get("text", "")
        facts["has_structured_content"] = "structuredContent" in res
    return calls, facts


def grade(task: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    """按答案键评分：逐字段比对，统计 wrong_conclusions。"""
    key = task["answer"]
    mismatches: list[dict[str, Any]] = []
    for k, expected in key.items():
        actual = facts.get(k)
        if isinstance(expected, list):
            ok = isinstance(actual, list) and set(expected) <= set(actual)
        else:
            ok = actual == expected
        if not ok:
            mismatches.append({"field": k, "expected": expected, "actual": actual})
    return {
        "task_success": not mismatches,
        "wrong_conclusions": len(mismatches),
        "mismatches": mismatches,
    }


def emit_materials() -> None:
    tasks_dir = BENCH_DIR / "tasks"
    answers_dir = BENCH_DIR / "answers"
    tasks_dir.mkdir(exist_ok=True)
    answers_dir.mkdir(exist_ok=True)
    for t in TASKS:
        (tasks_dir / f"task_{t['id']}_{t['title']}.md").write_text(
            f"# 任务 {t['id']}：{t['title']}\n\n{t['prompt']}\n\n"
            "> 约束：独立工作目录内真实操作；不得读取 answers/expected.json；保存实际工具调用与原始结果。\n",
            encoding="utf-8",
        )
        (answers_dir / f"answer_{t['id']}.json").write_text(
            json.dumps({"id": t["id"], "title": t["title"], "answer_key": t["answer"]}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(f"已生成 {len(TASKS)} 个任务提示（tasks/）与 {len(TASKS)} 个答案键（answers/），二者分离。")


def run_simulated() -> None:
    out_dir = BENCH_DIR / "results" / "script_simulation"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    for t in TASKS:
        with tempfile.TemporaryDirectory() as td:
            workdir = Path(td) / f"task_{t['id']}"
            setup_workdir(t, workdir)
            calls, facts = canonical_chain(t, workdir)
            g = grade(t, facts)
            record = {
                "task_id": t["id"], "title": t["title"], "mode": "script_simulation",
                "note": "脚本驱动 canonical 工具链（真实工具调用，非 Agent 决策）；仅验证基准可解与评分有效，非 Agent 能力证据。",
                "human_interventions": 0,
                "tool_calls": calls, "facts": facts, "grade": g,
            }
            (out_dir / f"task_{t['id']}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            summary.append({"task_id": t["id"], "title": t["title"], **g})
    report = {
        "mode": "script_simulation",
        "tasks_total": len(TASKS),
        "tasks_success": sum(1 for s in summary if s["task_success"]),
        "wrong_conclusions_total": sum(s["wrong_conclusions"] for s in summary),
        "human_interventions_total": 0,
        "per_task": summary,
    }
    (out_dir / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


def grade_real(task_id: str, logdir: str) -> None:
    """对真实 Agent 运行记录评分：读 record/conclusion.json+tool_calls.json → 按 answers/ 评分 → 写 results/real_agent/。"""
    t = next(x for x in TASKS if x["id"] == task_id)
    rec = Path(logdir) / "record"
    cpath = rec / "conclusion.json"
    if not cpath.is_file():
        print(json.dumps({"task_id": task_id, "status": "pending", "reason": f"无 {cpath}（真实 Agent 尚未运行）"}, ensure_ascii=False))
        return
    concl = json.loads(cpath.read_text(encoding="utf-8"))
    ev = concl.get("evidence", {}) or {}
    facts = {
        "verdict": concl.get("verdict"),
        "zeroed": ev.get("zeroed"),
        "deleted": ev.get("deleted_designators"),
        "verdict_reason": concl.get("verdict_reason"),
        "all_targets_found": ev.get("all_targets_found"),
        "coverage_status": ev.get("coverage_status"),
        "verify_verdict": concl.get("verdict"),
        "is_error": ev.get("is_error"),
        "execution_error": ev.get("execution_error"),
        "has_structured_content": ev.get("has_structured_content"),
        "cli_version": ev.get("cli_version"),
        "exit_code": ev.get("exit_code"),
        "format": ev.get("format"),
        "found": ev.get("found"),
        "error": ev.get("error"),
        "warning": ev.get("warning"),
        "rules": ev.get("rules"),
        "designators": ev.get("designators"),
        "rule": ev.get("rule"),
        "has_safe": ev.get("has_safe"),
        "safe_action": ev.get("safe_action"),
        "risk_levels": ev.get("risk_levels"),
        "resolved_rule": ev.get("resolved_rule"),
    }
    g = grade(t, facts)
    tc_path = rec / "tool_calls.json"
    tool_calls = json.loads(tc_path.read_text(encoding="utf-8")) if tc_path.is_file() else []
    out_dir = BENCH_DIR / "results" / "real_agent"
    out_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "task_id": task_id, "title": t["title"], "mode": "real_agent",
        "human_interventions": concl.get("human_interventions", 0),
        "tool_calls_count": len(tool_calls), "facts": facts, "grade": g,
        "raw_evidence": str(rec),
    }
    (out_dir / f"task_{task_id}_graded.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"task_id": task_id, "tool_calls": len(tool_calls), **g}, ensure_ascii=False))


def report_results() -> None:
    """汇总 results/ 下 script_simulation 与 real_agent（严格分列，不混淆）。"""
    agg: dict[str, Any] = {}
    for mode in ("script_simulation", "real_agent"):
        sp = BENCH_DIR / "results" / mode / "summary.json"
        agg[mode] = json.loads(sp.read_text(encoding="utf-8")) if sp.is_file() else {"status": "no_summary"}
    print(json.dumps(agg, ensure_ascii=False, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("emit")
    sub.add_parser("run-simulated")
    sub.add_parser("report")
    sp = sub.add_parser("setup")
    sp.add_argument("--task", required=True)
    sp.add_argument("--workdir", required=True)
    gp = sub.add_parser("grade")
    gp.add_argument("--task", required=True)
    gp.add_argument("--logdir", required=True)
    args = ap.parse_args()
    if args.cmd == "emit":
        emit_materials()
    elif args.cmd == "run-simulated":
        run_simulated()
    elif args.cmd == "report":
        report_results()
    elif args.cmd == "setup":
        t = next(x for x in TASKS if x["id"] == args.task)
        setup_workdir(t, Path(args.workdir))
        print(f"已布置任务 {args.task} 工作目录：{args.workdir}（仅 fixture+TASK.md，无答案）")
    elif args.cmd == "grade":
        grade_real(args.task, args.logdir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())