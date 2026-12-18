#!/usr/bin/env python3
"""Replay the frozen thirty case2 deliveries through the newer Doctor.

This is a retrospective calibration only.  It never calls a model and never
changes the original ``results/runs`` receipts.  The inputs are persisted
official-EDA projects produced by the original batch (one directory per run).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _doctor(project: Path, config: Path) -> tuple[dict[str, Any], int, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "eprj3_doctor.cli", "check", str(project),
         "--config", str(config), "--format", "json", "--no-color"],
        cwd=str(REPO), env=env, capture_output=True, text=True, encoding="utf-8", timeout=120,
    )
    try:
        return json.loads(proc.stdout), proc.returncode, proc.stderr[-1000:]
    except Exception as exc:
        raise RuntimeError(f"Doctor did not return JSON for {project}: {exc}; stderr={proc.stderr[-500:]}") from exc


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-root", type=Path, required=True,
                    help="Directory holding <run-id>/project copies saved by the official CLI.")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "e008-replay.json")
    ap.add_argument("--config", type=Path, default=ROOT / "enable-e008.json")
    args = ap.parse_args()

    rows: list[dict[str, Any]] = []
    source_files = sorted((ROOT / "results" / "runs").glob("*.json"))
    for source in source_files:
        original = json.loads(source.read_text(encoding="utf-8"))
        rid = original["run_id"]
        project = args.runs_root / rid / "project"
        if not project.is_dir() or not list(project.glob("*.eprj3")):
            raise RuntimeError(f"missing persisted official project for {rid}: {project}")
        report, exit_code, stderr = _doctor(project, args.config)
        findings = report.get("findings") or []
        err = [f for f in findings if f.get("severity") == "error"]
        e008 = [f for f in findings if f.get("rule_key") == "physical_connectivity"]
        cov = (report.get("coverage") or {}).get("rules") or {}
        old_check = original.get("doctor_check") or {}
        rows.append({
            "run_id": rid,
            "model_key": original.get("model_key"),
            "claim": original.get("claim"),
            "oracle_intent_ok": bool((original.get("oracle") or {}).get("intent_ok")),
            "oracle_failed": (original.get("oracle") or {}).get("failed") or [],
            "original_doctor_check_passed": old_check.get("passed"),
            "original_doctor_exit": old_check.get("exit"),
            "original_error_rules": sorted(k for k in (old_check.get("by_rule") or {})
                                           if any(f.get("rule_key") == k and f.get("severity") == "error"
                                                  for f in old_check.get("error_findings") or [])),
            "replay_check_passed": bool(report.get("summary", {}).get("passed") is True and exit_code == 0),
            "replay_exit": exit_code,
            "replay_summary": report.get("summary"),
            "replay_error_rules": sorted({f.get("rule_key") for f in err}),
            "replay_error_findings": [
                {"rule_id": f.get("rule_id"), "rule_key": f.get("rule_key"),
                 "message": f.get("message"), "location": f.get("location"), "extra": f.get("extra")}
                for f in err
            ],
            "e008_coverage": cov.get("physical_connectivity"),
            "e007_coverage": cov.get("net_connectivity"),
            "replay_stderr_tail": stderr or None,
        })
        print(json.dumps({"run_id": rid, "exit": exit_code, "error_rules": rows[-1]["replay_error_rules"],
                          "e008": len(e008)}, ensure_ascii=False), flush=True)

    if len(rows) != 30:
        raise RuntimeError(f"expected exactly 30 AI runs, got {len(rows)}")
    e008_runs = [r["run_id"] for r in rows if r["e008_coverage"]
                 and any(f.get("rule_key") == "physical_connectivity" for f in r["replay_error_findings"])]
    oracle_failed = [r["run_id"] for r in rows if not r["oracle_intent_ok"]]
    oracle_conn_failed = [r["run_id"] for r in rows
                          if any(str(x).startswith("physical_connectivity_") for x in r["oracle_failed"])]
    result = {
        "schema": "eprj3-doctor.case2-e008-replay/v1",
        "status": "retrospective_same_frozen_deliveries_not_new_model_trials",
        "replayed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "config": {"path": args.config.relative_to(REPO).as_posix() if args.config.is_relative_to(REPO) else str(args.config),
                   "sha256": _sha(args.config)},
        "source": {"git_head_at_replay": subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                                                                 text=True).strip(),
                   "working_tree_rules_py_sha256": _sha(REPO / "src" / "eprj3_doctor" / "rules.py"),
                   "note": "Replay may include uncommitted feature code; final report binds the published commit."},
        "counts": {
            "runs": len(rows), "oracle_failed": len(oracle_failed),
            "oracle_physical_connectivity_failed": len(oracle_conn_failed),
            "new_e008_failed": len(e008_runs),
            "new_e008_detected_when_oracle_flagged_disconnect": len(set(e008_runs) & set(oracle_conn_failed)),
        },
        "ids": {"e008_failed": e008_runs, "oracle_failed": oracle_failed,
                "oracle_physical_connectivity_failed": oracle_conn_failed},
        "runs": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result["counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
