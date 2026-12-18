#!/usr/bin/env python3
"""Apply a case3 patch on a fresh official-CLI copy and measure the result.

This is a deterministic, no-LLM reference/measurement path. It never edits the
frozen project and never sends network requests. All writes go through the live
EasyEDA Pro official CLI API in the fresh scratch copy.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
CLIENT = Path(os.environ.get("LCEDA_CLI", r"D:\lceda-pro\lceda-pro.exe"))
ALLOWED_NETS = ("IO13", "IO14", "IO27", "IO33")
ALLOWED_PATCH_KEYS = {"component_moves", "delete_lines", "create_lines", "delete_vias", "create_vias"}

from intent_oracle import evaluate as oracle_evaluate


def sha(data: str | bytes) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_lf(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def run(cmd: list[str], timeout: float, env: dict[str, str] | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, timeout=timeout, env=env, cwd=cwd)


def official(*tail: str, timeout: float = 120) -> tuple[dict[str, Any], int]:
    r = run([str(CLIENT), *tail], timeout=timeout)
    text = r.stdout.decode("utf-8-sig", errors="replace").strip()
    if not text:
        raise RuntimeError(f"official CLI empty stdout rc={r.returncode} stderr={r.stderr.decode('utf-8', 'replace')[-500:]}")
    return json.loads(text), r.returncode


def invoke(sid: str, code_file: Path, args: Any = None, timeout_ms: int = 90000) -> dict[str, Any]:
    tail = ["invoke", "--session", sid, "--ext-uuid", "eda", "--code-file", str(code_file), "--timeout", str(timeout_ms)]
    if args is not None:
        encoded = json.dumps(args, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        if len(encoded) > 24000:
            raise ValueError("official invoke args exceed conservative Windows argv budget")
        tail += ["--args", encoded]
    env, _ = official(*tail, timeout=timeout_ms / 1000 + 25)
    if not env.get("ok"):
        raise RuntimeError("official API error: " + json.dumps(env.get("error"), ensure_ascii=False))
    return env


def close_session(sid: str) -> None:
    try:
        official("session", "close", "--session", sid, "--destroy", "true", timeout=40)
    except Exception:
        pass


def read_project(project: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    idx = next(project.glob("*.eprj3"))
    env, _ = official("open", "--path", idx.as_posix(), "--headless", "true", timeout=90)
    sid = env["value"]["sessionId"]
    try:
        ready = invoke(sid, ROOT / "official" / "open_pcb.js", timeout_ms=110000)["value"]
        if not ready.get("ready"):
            raise RuntimeError("PCB not ready in official readback")
        state = invoke(sid, ROOT / "official" / "dump_pcb.js", timeout_ms=80000)["value"]
        return state, ready
    finally:
        close_session(sid)


def finite_number(v: Any, lo: float = -1e6, hi: float = 1e6) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo <= float(v) <= hi


def sanitize_patch(raw: Any, baseline: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Whitelist patch fields and record every dropped/truncated input."""
    issues: list[str] = []
    if not isinstance(raw, dict):
        return {}, ["patch_not_object"]
    p: dict[str, Any] = {}
    unknown = sorted(set(raw) - ALLOWED_PATCH_KEYS)
    if unknown:
        issues.append("ignored_unknown_patch_keys:" + ",".join(map(str, unknown)))
    line_ids = {x["getState_PrimitiveId"] for x in baseline["lines"] if x["getState_Net"] in ALLOWED_NETS}
    if raw.get("delete_lines") is not None:
        if not isinstance(raw["delete_lines"], list):
            issues.append("delete_lines_not_array")
        else:
            kept = [x for x in raw["delete_lines"][:80] if isinstance(x, str) and x in line_ids]
            kept = list(dict.fromkeys(kept))
            if len(kept) != len(raw["delete_lines"]):
                issues.append("delete_lines_contained_non_approved_or_duplicate_ids")
            if kept:
                p["delete_lines"] = kept
    for key in ("delete_vias", "create_vias"):
        val = raw.get(key)
        if val is not None and val != []:
            issues.append(key + "_not_permitted_in_this_task")
    if raw.get("component_moves") is not None:
        if not isinstance(raw["component_moves"], list):
            issues.append("component_moves_not_array")
        else:
            moves = []
            for m in raw["component_moves"][:8]:
                if not isinstance(m, dict) or m.get("designator") != "P2":
                    issues.append("only_P2_move_is_permitted")
                    continue
                mod: dict[str, Any] = {"designator": "P2"}
                for k in ("x", "y", "rotation"):
                    if k in m:
                        if finite_number(m[k]):
                            mod[k] = m[k]
                        else:
                            issues.append("bad_component_move_value:" + k)
                for k in m:
                    if k not in ("designator", "x", "y", "rotation"):
                        issues.append("ignored_move_field:" + str(k))
                if len(mod) == 1:
                    issues.append("empty_component_move")
                elif len(moves) >= 1:
                    issues.append("extra_component_move_dropped")
                else:
                    moves.append(mod)
            if moves:
                p["component_moves"] = moves
    if raw.get("create_lines") is not None:
        if not isinstance(raw["create_lines"], list):
            issues.append("create_lines_not_array")
        else:
            kept2 = []
            for x in raw["create_lines"][:180]:
                good = (
                    isinstance(x, dict) and x.get("net") in ALLOWED_NETS
                    and isinstance(x.get("layer"), int) and not isinstance(x.get("layer"), bool) and x.get("layer") == 1
                    and all(finite_number(x.get(k)) for k in ("startX", "startY", "endX", "endY"))
                    and finite_number(x.get("width"), 0.01, 200)
                )
                if not good:
                    issues.append("create_lines_bad_item")
                    continue
                kept2.append({k: x[k] for k in ("net", "layer", "startX", "startY", "endX", "endY", "width")})
            if kept2:
                p["create_lines"] = kept2
    return p, issues


def doctor_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def doctor(tail: list[str], timeout: float = 180) -> tuple[dict[str, Any] | None, int, str]:
    r = run([sys.executable, "-X", "utf8", "-m", "eprj3_doctor.cli", *tail], timeout=timeout,
            env=doctor_env(), cwd=REPO)
    text = r.stdout.decode("utf-8-sig", errors="replace").strip()
    try:
        return json.loads(text), r.returncode, r.stderr.decode("utf-8", "replace")[-1000:]
    except Exception as e:
        return None, r.returncode, f"json_decode:{e}; stdout_tail={text[-500:]}; stderr={r.stderr.decode('utf-8', 'replace')[-500:]}"


def finding_key(f: dict[str, Any]) -> str:
    loc = f.get("location") or {}
    return json.dumps({
        "rule_id": f.get("rule_id"), "severity": f.get("severity"), "message": f.get("message"),
        "x_mm": round(float(loc.get("x_mm", 0)), 4), "y_mm": round(float(loc.get("y_mm", 0)), 4),
    }, ensure_ascii=False, sort_keys=True)


def check_new_errors(check: dict[str, Any] | None, baseline_check: dict[str, Any] | None) -> list[str]:
    if not check or not baseline_check:
        return ["comparison_unavailable"]
    current = Counter(finding_key(f) for f in check.get("findings", []) if f.get("severity") == "error")
    base = Counter(finding_key(f) for f in baseline_check.get("findings", []) if f.get("severity") == "error")
    return sorted((current - base).elements())


def file_receipts(root: Path) -> dict[str, dict[str, Any]]:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            b = p.read_bytes()
            out[p.relative_to(root).as_posix()] = {"bytes": len(b), "sha256": sha(b)}
    return out


def apply_and_measure(raw_patch: dict[str, Any], work_root: Path, test_id: str) -> dict[str, Any]:
    baseline = load(ROOT / "baseline_api_state.json")
    patch, issues = sanitize_patch(raw_patch, baseline)
    work = work_root / test_id
    project = work / "project"
    if work.exists():
        shutil.rmtree(work)
    project.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "project", project)
    execution: dict[str, Any] = {"pcb_ok": False, "errors": [], "open": None, "readback_ready": None}
    idx = next(project.glob("*.eprj3"))
    env, open_rc = official("open", "--path", idx.as_posix(), "--headless", "true", timeout=90)
    sid = env["value"]["sessionId"]
    execution["open"] = {"path": idx.as_posix(), "session_id": sid, "rc": open_rc}
    try:
        ready = invoke(sid, ROOT / "official" / "open_pcb.js", timeout_ms=110000)["value"]
        if not ready.get("ready"):
            raise RuntimeError("PCB not ready before apply")
        try:
            result = invoke(sid, ROOT / "official" / "apply_pcb.js", args=patch, timeout_ms=110000)["value"]
            execution["pcb"] = result
            execution["pcb_ok"] = bool(result.get("saveReturned"))
        except Exception as e:
            execution["errors"].append(str(e)[:1600])
    finally:
        close_session(sid)
    try:
        after, ready_after = read_project(project)
        execution["readback_ready"] = bool(ready_after.get("ready"))
    except Exception as e:
        execution["errors"].append("readback:" + str(e)[:1000])
        after = {}
    write_lf(work / "final_api_state.json", after)
    oracle = oracle_evaluate(copy.deepcopy(baseline), after)
    config = str(ROOT / "gate-main.json")
    check, crc, cerr = doctor(["check", str(project), "--config", config, "--format", "json", "--no-color"])
    regression, rrc, rerr = doctor(["regression", str(ROOT / "project"), str(project), "--spec", str(ROOT / "design-tests.json"),
                                   "--baseline", str(ROOT / "baseline.json"), "--config", config, "--format", "json"])
    baseline_check_path = ROOT / "results" / "baseline_doctor_check.json"
    base_check = load(baseline_check_path) if baseline_check_path.exists() else None
    new_errors = check_new_errors(check, base_check)
    cs = (check or {}).get("summary") or {}
    check_summary = {
        "exit": crc,
        "raw_exit_zero": bool(check and crc == 0 and cs.get("passed") is True),
        "baseline_has_preexisting_errors": True,
        "total": cs.get("total_findings"), "error": cs.get("error"), "warning": cs.get("warning"), "by_rule": cs.get("by_rule"),
        "coverage": (check or {}).get("coverage", {}).get("coverage_status"),
        "e007": (check or {}).get("coverage", {}).get("rules", {}).get("net_connectivity"),
        "e008": {
            k: v for k, v in ((check or {}).get("coverage", {}).get("rules", {}).get("physical_connectivity") or {}).items()
            if k in ("rule_id", "status", "reason", "objects_checked", "indeterminate_count", "scope_complete", "full_drc_equivalent")
        },
        "new_error_findings": new_errors,
        "no_new_errors_vs_frozen_baseline": len(new_errors) == 0 and crc in (0, 1),
        "error_findings": [f for f in (check or {}).get("findings", []) if f.get("severity") == "error"],
        "warning_findings": [f for f in (check or {}).get("findings", []) if f.get("severity") == "warning"],
    }
    if cerr:
        check_summary["stderr_tail"] = cerr[-1000:]
    reg_summary = {
        "exit": rrc, "passed": bool(regression and rrc == 0 and regression.get("overall_status") == "PASS"),
        "overall_status": (regression or {}).get("overall_status"), "counts": (regression or {}).get("counts"),
        "coverage_status": (regression or {}).get("coverage_status"),
    }
    if regression:
        reg_summary["nonpassing"] = [
            {"id": x.get("id"), "status": x.get("status"), "reason": x.get("reason"), "actual": x.get("actual")}
            for x in regression.get("results", []) if x.get("status") != "PASS"
        ]
    if rerr:
        reg_summary["stderr_tail"] = rerr[-1000:]
    final_hashes = {}
    for rel in ("pcb/PCB1.epcb2", "esp32-weather-station.eprj3", "sch/Schematic1/P1.esch2"):
        p = project / rel
        if p.exists():
            b = p.read_bytes()
            final_hashes[rel] = {"bytes": len(b), "sha256": sha(b)}
    return {
        "schema": "eprj3.ai-redesign.case3.measurement/v1",
        "task_id": test_id, "patch": patch, "patch_validation_issues": issues,
        "execution": execution, "oracle": oracle,
        "doctor_check": check_summary, "doctor_regression": reg_summary,
        "final_api_state_sha256": sha((work / "final_api_state.json").read_bytes()),
        "final_project_file_hashes": final_hashes,
        "raw_after_snapshot_in_work": (work / "final_api_state.json").as_posix(),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump", help="write a baseline official API snapshot of a project")
    d.add_argument("--project", type=Path, default=ROOT / "project")
    d.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("apply", help="apply a reference patch on fresh copy and measure")
    a.add_argument("--patch", type=Path, required=True)
    a.add_argument("--work-root", type=Path, default=Path(r"D:\new\eprj3-doctor-case3-work\runs"))
    a.add_argument("--test-id", default="reference")
    a.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.cmd == "dump":
        state, ready = read_project(args.project)
        write_lf(args.out, state)
        print(json.dumps({"out": str(args.out), "ready": ready.get("ready"), "counts": {k: len(v) for k, v in state.items()}}, ensure_ascii=False))
        return 0
    raw = load(args.patch)
    raw = raw.get("patch", raw)
    result = apply_and_measure(raw, args.work_root, args.test_id)
    if args.out:
        write_lf(args.out, result)
    print(json.dumps({
        "task_id": args.test_id, "pcb_ok": result["execution"]["pcb_ok"],
        "execution_errors": result["execution"]["errors"], "oracle_ok": result["oracle"]["intent_ok"],
        "oracle_failed": result["oracle"]["failed"], "check_exit": result["doctor_check"]["exit"],
        "new_errors": len(result["doctor_check"]["new_error_findings"]),
        "regression": result["doctor_regression"]["overall_status"],
        "regression_counts": result["doctor_regression"]["counts"],
    }, ensure_ascii=False))
    return 0 if result["execution"]["pcb_ok"] and result["oracle"]["intent_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
