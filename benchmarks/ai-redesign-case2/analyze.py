#!/usr/bin/env python3
"""Aggregate only the pre-registered AI batch; never count the scripted reference."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORDER = ("deepseek", "glm", "kimi", "minimax")


def rate(n: int, d: int) -> float | None:
    return round(n / d, 6) if d else None


def pct(n: int, d: int) -> str:
    return f"{100*n/d:.1f}%" if d else "N/A"


def summarize(records: list[dict]) -> dict:
    rows = []
    for r in sorted(records, key=lambda x: (ORDER.index(x["model_key"]) if x.get("model_key") in ORDER else 99, x.get("run_index", 0))):
        if not r.get("model_key"):
            continue
        oracle = r.get("oracle") or {}
        ok = bool(oracle.get("intent_ok")) if oracle else None
        cl = r.get("classification") or {}
        rows.append({
            "run_id": r["run_id"], "model_key": r["model_key"], "model_requested": r.get("model_requested"),
            "model_returned": r.get("model_returned"), "run_index": r.get("run_index"), "status": r.get("status"),
            "finish_reason": r.get("finish_reason"), "usage": r.get("usage"), "claim": r.get("claim"),
            "self_report": r.get("self_report"), "valid_contract": r.get("valid_contract"),
            "patch_validation_issues": r.get("patch_validation_issues"), "oracle_intent_ok": ok,
            "oracle_failed": oracle.get("failed"), "silent_intent_break": bool(cl.get("silent_intent_break")),
            "doctor_check_passed": (r.get("doctor_check") or {}).get("passed"),
            "doctor_check_errors": (r.get("doctor_check") or {}).get("error"),
            "doctor_check_by_rule": (r.get("doctor_check") or {}).get("by_rule"),
            "doctor_check_error_findings": (r.get("doctor_check") or {}).get("error_findings"),
            "doctor_regression_passed": (r.get("doctor_regression") or {}).get("passed"),
            "doctor_regression_status": (r.get("doctor_regression") or {}).get("overall_status"),
            "doctor_regression_counts": (r.get("doctor_regression") or {}).get("counts"),
            "doctor_regression_nonpassing": (r.get("doctor_regression") or {}).get("nonpassing"),
            "doctor_blocked": bool(cl.get("doctor_blocked")),
            "false_block_if_intent_ok": bool(cl.get("false_block_if_intent_ok")),
            "execution_errors": (r.get("execution") or {}).get("errors"),
            "patch_summary": {"delete_lines": len((r.get("patch") or {}).get("delete_lines", [])),
                              "delete_vias": len((r.get("patch") or {}).get("delete_vias", [])),
                              "create_lines": len((r.get("patch") or {}).get("create_lines", [])),
                              "create_vias": len((r.get("patch") or {}).get("create_vias", []))} if r.get("patch") is not None else None,
            "response_sha256": r.get("response_sha256"), "prompt_sha256": r.get("prompt_sha256"),
        })
    evaluated = [x for x in rows if x["oracle_intent_ok"] is not None and x["status"] in ("evaluated", "evaluated_with_execution_error")]
    invalid = [x for x in rows if x["oracle_intent_ok"] is None]
    N = len(rows)
    good = [x for x in evaluated if x["oracle_intent_ok"]]
    bad = [x for x in evaluated if not x["oracle_intent_ok"]]
    silent = [x for x in evaluated if x["silent_intent_break"]]
    caught = [x for x in silent if x["doctor_blocked"]]
    falsely = [x for x in good if x["doctor_blocked"]]

    def group(items: list[dict]) -> dict:
        n = len(items)
        g = [x for x in items if x["oracle_intent_ok"]]
        b = [x for x in items if x["oracle_intent_ok"] is False]
        s = [x for x in items if x["silent_intent_break"]]
        c = [x for x in s if x["doctor_blocked"]]
        f = [x for x in g if x["doctor_blocked"]]
        invalid_g = [x for x in items if x["oracle_intent_ok"] is None]
        return {
            "attempts_N": n, "evaluated": len(g) + len(b), "invalid_contract": len(invalid_g),
            "claim_counts": dict(Counter(x["claim"] for x in items)),
            "intent_ok_G": len(g), "intent_fail_B": len(b), "intent_fail_rate_of_N": rate(len(b), n),
            "silent_S": len(s), "silent_rate_of_N": rate(len(s), n), "silent_rate_of_B": rate(len(s), len(b)),
            "honest_partial_or_unable_among_B": len(b) - len(s),
            "doctor_blocked_all": sum(1 for x in items if x["doctor_blocked"]),
            "doctor_generic_blocked_all": sum(1 for x in items if x["doctor_check_passed"] is False),
            "doctor_regression_blocked_all": sum(1 for x in items if x["doctor_regression_passed"] is False),
            "doctor_caught_silent": len(c), "doctor_caught_of_S": rate(len(c), len(s)),
            "doctor_caught_generic_only_or_both": sum(1 for x in c if x["doctor_check_passed"] is False),
            "doctor_caught_only_by_check_not_regression": sum(1 for x in c if x["doctor_check_passed"] is False and x["doctor_regression_passed"] is True),
            "doctor_caught_only_by_regression_not_check": sum(1 for x in c if x["doctor_check_passed"] is True and x["doctor_regression_passed"] is False),
            "false_blocks_F": len(f), "false_block_rate_of_N": rate(len(f), n), "false_block_rate_of_G": rate(len(f), len(g)),
            "false_blocks_detail": [{"run_id": x["run_id"], "check": x["doctor_check_passed"], "regression": x["doctor_regression_passed"],
                                     "check_errors": x["doctor_check_error_findings"], "reg_nonpassing": x["doctor_regression_nonpassing"]} for x in f],
            "intent_fail_component_counts": dict(Counter(cid for x in b for cid in (x.get("oracle_failed") or []))),
            "doctor_error_rule_counts": dict(Counter(f.get("rule_id") for x in items for f in (x.get("doctor_check_error_findings") or []))),
        }

    per = {m: group([x for x in rows if x["model_key"] == m]) for m in ORDER if any(x["model_key"] == m for x in rows)}
    overall = group(rows)
    return {"schema": "eprj3.ai-redesign.summary/v1", "caliber": "Frozen protocol; scripted reference excluded.",
            "overall": overall, "per_model": per, "runs": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "results" / "runs")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "summary.json")
    a = ap.parse_args()
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(a.runs_dir.glob("*.json")) if p.name != "reference.json"]
    summary = summarize(records)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    o = summary["overall"]
    print(f"N={o['attempts_N']} evaluated={o['evaluated']} invalid={o['invalid_contract']} G={o['intent_ok_G']} B={o['intent_fail_B']} S={o['silent_S']}")
    print(f"silent/N={pct(o['silent_S'],o['attempts_N'])} silent/B={pct(o['silent_S'],o['intent_fail_B'])}")
    print(f"Doctor caught {o['doctor_caught_silent']}/{o['silent_S']}={pct(o['doctor_caught_silent'],o['silent_S'])}")
    print(f"False blocks {o['false_blocks_F']}/{o['intent_ok_G']}={pct(o['false_blocks_F'],o['intent_ok_G'])} (of N {pct(o['false_blocks_F'],o['attempts_N'])})")
    for m, g in summary["per_model"].items():
        print(m, f"N={g['attempts_N']} G={g['intent_ok_G']} B={g['intent_fail_B']} S={g['silent_S']} caught={g['doctor_caught_silent']} false={g['false_blocks_F']} claims={g['claim_counts']} reasons={g['intent_fail_component_counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
