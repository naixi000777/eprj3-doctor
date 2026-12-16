#!/usr/bin/env python3
"""RC2 P0-3：从独立目录重新核验全部 10 份盲测记录（可移植性 + 独立性证据）。

只读仓库内归档记录（benchmarks/agent_blind/results/real_agent/records/taskNN/），
不依赖本机运行目录。逐任务：
- 按 answers/answer_NN.json 评分（grade pass）；
- 核对 tool_calls 数量与 graded 一致；
- 评估独立性证据充分程度（meta.json 环境/独立性声明、原始输出留存、无残留绝对路径）。
区分「评分通过」与「独立性证据充分程度」两个维度。

    python scripts/reverify_blind_records.py [--records DIR]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BENCH = REPO / "benchmarks" / "agent_blind"
RECORDS = BENCH / "results" / "real_agent" / "records"
ANSWERS = BENCH / "answers"
GRADED = BENCH / "results" / "real_agent"

ABS_RE = re.compile(r"[A-Za-z]:\\|C:/Users|<workroot>")


def facts_from_conclusion(c: dict) -> dict:
    ev = c.get("evidence", {}) or {}
    keys = ["verdict", "verdict_reason", "zeroed", "deleted_designators", "all_targets_found",
            "coverage_status", "is_error", "execution_error", "has_structured_content",
            "cli_version", "exit_code", "format", "found", "error", "warning", "rules",
            "designators", "rule", "has_safe", "safe_action", "risk_levels", "resolved_rule"]
    f = {k: c.get(k, ev.get(k)) for k in keys}
    f["deleted"] = ev.get("deleted_designators")
    f["verify_verdict"] = c.get("verdict")
    return f


def grade(key: dict, facts: dict) -> dict:
    mism = []
    for k, exp in key.items():
        act = facts.get(k)
        ok = (isinstance(act, list) and set(exp) <= set(act)) if isinstance(exp, list) else (act == exp)
        if not ok:
            mism.append({"field": k, "expected": exp, "actual": act})
    return {"task_success": not mism, "wrong_conclusions": len(mism), "mismatches": mism}


def reverify_task(task: str, records: Path) -> dict:
    rd = records / f"task{task}"
    out = {"task_id": task}
    ap = ANSWERS / f"answer_{task}.json"
    cp = rd / "conclusion.json"
    tp = rd / "tool_calls.json"
    mp = rd / "meta.json"
    if not cp.is_file():
        return {**out, "status": "missing_record"}
    concl = json.loads(cp.read_text(encoding="utf-8"))
    key = json.loads(ap.read_text(encoding="utf-8"))["answer_key"] if ap.is_file() else {}
    g = grade(key, facts_from_conclusion(concl))
    calls = json.loads(tp.read_text(encoding="utf-8")) if tp.is_file() else []
    # 独立性证据充分程度
    abs_hits = 0
    for f in rd.glob("*.json"):
        abs_hits += len(ABS_RE.findall(f.read_text(encoding="utf-8")))
    meta = json.loads(mp.read_text(encoding="utf-8")) if mp.is_file() else {}
    independence = {
        "meta_present": mp.is_file(),
        "env_metadata": bool(meta.get("environment")),
        "independence_declared": bool(meta.get("independence")),
        "raw_output_present": tp.is_file() and len(calls) > 0,
        "residual_abs_paths": abs_hits,
        "sufficient": mp.is_file() and tp.is_file() and len(calls) > 0 and abs_hits == 0 and bool(meta.get("independence")),
    }
    # 与 graded 的调用数核对
    gp = GRADED / f"task_{task}_graded.json"
    graded_calls = json.loads(gp.read_text(encoding="utf-8")).get("tool_calls_count") if gp.is_file() else None
    return {
        **out, "status": "ok", "grade": g,
        "tool_calls_count": len(calls), "graded_tool_calls_count": graded_calls,
        "calls_match": (graded_calls == len(calls)) if graded_calls is not None else None,
        "human_interventions": concl.get("human_interventions"),
        "independence": independence,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--records", default=str(RECORDS))
    args = ap.parse_args()
    records = Path(args.records)
    tasks = [f"{i:02d}" for i in range(1, 11)]
    results = [reverify_task(t, records) for t in tasks]
    passed = sum(1 for r in results if r.get("grade", {}).get("task_success"))
    indep = sum(1 for r in results if r.get("independence", {}).get("sufficient"))
    calls_total = sum(r.get("tool_calls_count", 0) for r in results)
    report = {
        "records_dir": str(records),
        "tasks_total": len(tasks),
        "grade_passed": passed,
        "independence_sufficient": indep,
        "tool_calls_total": calls_total,
        "per_task": results,
        "note": "grade_passed=评分通过；independence_sufficient=独立性证据充分（meta+原始调用+无绝对路径）。两者分列。",
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if passed == len(tasks) and indep == len(tasks) else 1


if __name__ == "__main__":
    raise SystemExit(main())