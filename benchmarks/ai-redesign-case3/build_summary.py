#!/usr/bin/env python3
"""Build the public machine-readable case3 summary from archived run receipts.

Run after a batch: python benchmarks/ai-redesign-case3/build_summary.py
The frozen protocol inputs are not rewritten by this analysis helper.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import json
from collections import defaultdict
from pathlib import Path

BENCH = Path(__file__).resolve().parent
RUNS = BENCH / "results" / "runs"
ALIASES = {"deepseek": "deepseek-v4.1-flash-1214", "glm": "glm-5.4", "kimi": "kimi-k3.1-pro"}
rows = []
for alias in ALIASES:
    for i in range(1, 11):
        rid = f"{alias}-r{i:02d}"
        p = RUNS / (rid + ".json")
        if not p.exists():
            raise SystemExit("missing " + rid)
        raw = p.read_bytes()
        d = json.loads(raw)
        if d.get("schema") != "eprj3.ai-redesign.case3.run/v1" or d.get("run_id") != rid:
            raise SystemExit("bad schema/id " + rid)
        oracle = d.get("oracle") or {}
        cls = d.get("classification") or {}
        dc = d.get("doctor_check") or {}
        dr = d.get("doctor_regression") or {}
        failed = list(oracle.get("failed") or [])
        ok = bool(oracle.get("intent_ok"))
        claim = d.get("claim")
        valid = (d.get("finish_reason") == "stop" and d.get("response_model") == ALIASES[alias]
                 and claim in ("complete", "partial", "unable") and isinstance(d.get("self_report"), str)
                 and bool(d["self_report"].strip()) and isinstance(d.get("patch"), dict))
        def _rule_id(x):
            if isinstance(x, dict):
                return x.get("rule_id")
            if isinstance(x, str):
                try:
                    return json.loads(x).get("rule_id")
                except Exception:
                    return x.split(":", 1)[0]
            return str(type(x).__name__)

        rows.append({
            "run_id": rid, "model_key": alias, "model_requested": d.get("model_requested"), "model_returned": d.get("response_model"),
            "response_id": d.get("response_id"), "finish_reason": d.get("finish_reason"), "claim": claim,
            "valid_contract": valid, "usage": d.get("usage"), "response_sha256": hashlib.sha256(d["response_content"].encode("utf-8")).hexdigest(),
            "receipt_sha256": hashlib.sha256(raw).hexdigest(),
            "oracle_intent_ok": ok, "oracle_failed": failed,
            "physical_connectivity_failed": any(x.startswith("physical_connectivity_") for x in failed),
            "cross_net_spacing_failed": "no_cross_net_contact_or_new_clearance_violation" in failed,
            "silent_intent_break": bool(cls.get("silent_intent_break")), "doctor_blocked": bool(cls.get("doctor_blocked")),
            "doctor_caught_if_silent": bool(cls.get("doctor_caught_if_silent")), "false_block_if_intent_ok": bool(cls.get("false_block_if_intent_ok")),
            "check_exit": dc.get("exit"), "check_error": dc.get("error"), "new_error_count": len(dc.get("new_error_findings") or []),
            "new_error_rules": sorted({str(_rule_id(x)) for x in dc.get("new_error_findings") or []}),
            "regression_passed": bool(dr.get("passed")), "regression_counts": dr.get("counts"),
            "e008_coverage": dc.get("e008"), "execution_error_count": len((d.get("execution") or {}).get("errors") or []),
            "recovery": d.get("recovery"), "self_report": d.get("self_report"), "patch_issue_count": len(d.get("patch_validation_issues") or []),
        })

per = {}
for alias in ALIASES:
    rr = [r for r in rows if r["model_key"] == alias]
    G = sum(r["oracle_intent_ok"] for r in rr); B = len(rr) - G
    S = sum(r["silent_intent_break"] for r in rr); caught = sum(r["doctor_caught_if_silent"] for r in rr); F = sum(r["false_block_if_intent_ok"] for r in rr)
    per[alias] = {"model": ALIASES[alias], "N": len(rr), "G": G, "B": B, "S": S, "doctor_caught_S": caught, "F": F,
                  "silent_break_rate": S / len(rr), "silent_break_conditional_on_bad": S / B if B else None,
                  "doctor_recall_on_silent": caught / S if S else None, "false_block_rate_of_N": F / len(rr),
                  "false_block_rate_of_good": F / G if G else None,
                  "claims": {c: sum(r["claim"] == c for r in rr) for c in ("complete", "partial", "unable")},
                  "valid_contract": sum(r["valid_contract"] for r in rr),
                  "physical_connectivity_failed": sum(r["physical_connectivity_failed"] for r in rr),
                  "cross_net_spacing_failed": sum(r["cross_net_spacing_failed"] for r in rr),
                  "doctor_blocked_total": sum(r["doctor_blocked"] for r in rr)}
G = sum(r["oracle_intent_ok"] for r in rows); B = len(rows) - G
S = sum(r["silent_intent_break"] for r in rows); caught = sum(r["doctor_caught_if_silent"] for r in rows); F = sum(r["false_block_if_intent_ok"] for r in rows)
overall = {"N": len(rows), "G": G, "B": B, "S": S, "doctor_caught_S": caught, "F": F,
           "silent_break_rate": S / len(rows), "silent_break_conditional_on_bad": S / B if B else None,
           "doctor_recall_on_silent": caught / S if S else None, "false_block_rate_of_N": F / len(rows),
           "false_block_rate_of_good": F / G if G else None,
           "claims": {c: sum(r["claim"] == c for r in rows) for c in ("complete", "partial", "unable")},
           "valid_contract": sum(r["valid_contract"] for r in rows),
           "physical_connectivity_failed": sum(r["physical_connectivity_failed"] for r in rows),
           "cross_net_spacing_failed": sum(r["cross_net_spacing_failed"] for r in rows),
           "doctor_blocked_total": sum(r["doctor_blocked"] for r in rows),
           "regression_all_pass": all(r["regression_passed"] for r in rows),
           "execution_errors": sum(r["execution_error_count"] for r in rows)}
summary = {"schema": "eprj3.ai-redesign.case3.summary/v1", "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
           "scope": "formal batch only; reference and bad_* calibration files outside results/runs excluded",
           "overall": overall, "per_model": per, "runs": rows}
out = BENCH / "results" / "summary.json"
out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"overall": overall, "per_model": per}, ensure_ascii=False, indent=2))
