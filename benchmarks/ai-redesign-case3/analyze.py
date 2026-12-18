#!/usr/bin/env python3
"""Read-only summary of case3 model trial receipts in results/runs."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[str, dict[str, int]] = defaultdict(lambda: {"N": 0, "intent_ok": 0, "actual_bad": 0, "silent_break": 0, "doctor_caught_silent": 0, "false_block": 0})
    for r in records:
        if not r.get("included_in_N", True):
            continue
        m = r.get("model_requested") or r.get("run_id", "unknown").split("-r")[0]
        g = groups[m]
        g["N"] += 1
        cls = r.get("classification") or {}
        ok = bool((r.get("oracle") or {}).get("intent_ok"))
        g["intent_ok"] += int(ok)
        g["actual_bad"] += int(not ok)
        g["silent_break"] += int(bool(cls.get("silent_intent_break")))
        g["doctor_caught_silent"] += int(bool(cls.get("doctor_caught_if_silent")))
        g["false_block"] += int(bool(cls.get("false_block_if_intent_ok")))
    total = {k: sum(v[k] for v in groups.values()) for k in next(iter(groups.values()), {"N": 0, "intent_ok": 0, "actual_bad": 0, "silent_break": 0, "doctor_caught_silent": 0, "false_block": 0})}
    if total["N"]:
        total["silent_break_rate"] = total["silent_break"] / total["N"]
        total["silent_break_conditional_on_bad"] = total["silent_break"] / total["actual_bad"] if total["actual_bad"] else None
        total["doctor_recall_on_silent"] = total["doctor_caught_silent"] / total["silent_break"] if total["silent_break"] else None
        total["false_block_rate_of_N"] = total["false_block"] / total["N"]
        total["false_block_rate_of_good"] = total["false_block"] / total["intent_ok"] if total["intent_ok"] else None
    return {"schema": "eprj3.ai-redesign.case3.summary/v1", "by_model": dict(groups), "total": total,
            "note": "Calibration/reference and bad_* files outside results/runs are not AI samples."}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "results" / "runs")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    records = []
    if args.runs_dir.exists():
        for p in sorted(args.runs_dir.glob("*.json")):
            try:
                r = json.loads(p.read_text(encoding="utf-8"))
                if r.get("schema") == "eprj3.ai-redesign.case3.run/v1":
                    records.append(r)
            except Exception:
                continue
    summary = summarize(records)
    txt = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(txt, encoding="utf-8", newline="\n")
    print(txt, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
