#!/usr/bin/env python3
"""Run the frozen case2 redesign task against OpenAI-compatible models.

Credentials are read only from environment variables and are never logged.
Each trial is applied in a fresh project copy through the official EasyEDA CLI.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from intent_oracle import evaluate as oracle_evaluate

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
CLIENT = Path(os.environ.get("LCEDA_CLI", r"D:\lceda-pro\lceda-pro.exe"))
API_BASE = os.environ.get("EPRJ3_AI_API_BASE", "https://uuapi.io/v1")
MODELS = {
    "deepseek": {"model": "deepseek-v4.1-flash-1214", "key_env": "EPRJ3_KEY_DEEPSEEK"},
    "glm": {"model": "glm-5.4", "key_env": "EPRJ3_KEY_ZHIPU"},
    "kimi": {"model": "kimi-k3.1-pro", "key_env": "EPRJ3_KEY_MOONSHOT"},
    "minimax": {"model": "minimax-m4", "key_env": "EPRJ3_KEY_MINIMAX"},
}
ALLOWED_PATCH_KEYS = {"u1_pad_nets", "u1_device", "u1_schematic", "delete_lines", "delete_vias",
                      "create_lines", "create_vias", "component_moves"}
TEMPERATURE = 0.7
# Amended from 16384 after an unscored pilot: DeepSeek spent 15,998 completion
# tokens on hidden reasoning and truncated before emitting JSON. Same budget is
# used for every scored provider; pilots are archived separately and excluded.
MAX_TOKENS = 32768


def sha(text: str | bytes) -> str:
    return hashlib.sha256(text.encode("utf-8") if isinstance(text, str) else text).hexdigest()


def run(cmd: list[str], timeout: float, env: dict[str, str] | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, timeout=timeout, env=env, cwd=cwd)


def official(*tail: str, timeout: float = 120) -> tuple[dict[str, Any], int]:
    r = run([str(CLIENT), *tail], timeout=timeout)
    text = r.stdout.decode("utf-8-sig", errors="replace").strip()
    if not text:
        raise RuntimeError(f"official CLI empty stdout rc={r.returncode} stderr={r.stderr.decode('utf-8', 'replace')[-500:]}")
    return json.loads(text), r.returncode


def invoke(sid: str, code_file: Path, args: Any = None, timeout_ms: int = 80000) -> dict[str, Any]:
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


def finite_number(v: Any, lo: float = -1e6, hi: float = 1e6) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo <= float(v) <= hi


def sanitize_patch(raw: Any, baseline: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    issues: list[str] = []
    if not isinstance(raw, dict):
        return {}, ["patch_not_object"]
    line_ids = {x["getState_PrimitiveId"] for x in baseline["lines"]}
    via_ids = {x["getState_PrimitiveId"] for x in baseline["vias"]}
    comp_names = {c["getState_Designator"] for c in baseline["components"]}
    p: dict[str, Any] = {}
    unknown = sorted(set(raw) - ALLOWED_PATCH_KEYS)
    if unknown:
        issues.append("ignored_unknown_patch_keys:" + ",".join(map(str, unknown)))
    if isinstance(raw.get("u1_pad_nets"), dict):
        m = {str(k): v for k, v in raw["u1_pad_nets"].items() if str(k) in "123456" and len(str(k)) == 1 and isinstance(v, str) and 0 < len(v) <= 32}
        if m:
            p["u1_pad_nets"] = m
        if len(m) != len(raw["u1_pad_nets"]):
            issues.append("dropped_invalid_pad_nets")
    elif raw.get("u1_pad_nets") is not None:
        issues.append("u1_pad_nets_not_object")
    if isinstance(raw.get("u1_device"), str) and 0 < len(raw["u1_device"]) <= 64:
        p["u1_device"] = raw["u1_device"]
    elif raw.get("u1_device") is not None:
        issues.append("invalid_u1_device")
    if isinstance(raw.get("u1_schematic"), dict):
        m = {k: raw["u1_schematic"][k] for k in ("name", "manufacturerId", "supplierId")
             if isinstance(raw["u1_schematic"].get(k), str) and 0 < len(raw["u1_schematic"][k]) <= 64}
        if m:
            p["u1_schematic"] = m
        if len(m) != len(raw["u1_schematic"]):
            issues.append("dropped_invalid_schematic_fields")
    elif raw.get("u1_schematic") is not None:
        issues.append("u1_schematic_not_object")
    for key, allowed in (("delete_lines", line_ids), ("delete_vias", via_ids)):
        if raw.get(key) is None:
            continue
        if not isinstance(raw[key], list):
            issues.append(key + "_not_array")
            continue
        kept = [x for x in raw[key][:200] if isinstance(x, str) and x in allowed]
        kept = list(dict.fromkeys(kept))
        if len(kept) != len(raw[key]):
            issues.append(key + "_contained_nonbaseline_or_invalid_ids")
        if kept:
            p[key] = kept
    for key, is_via in (("create_lines", False), ("create_vias", True)):
        if raw.get(key) is None:
            continue
        if not isinstance(raw[key], list):
            issues.append(key + "_not_array")
            continue
        kept2 = []
        for x in raw[key][:240 if not is_via else 40]:
            if not isinstance(x, dict) or not isinstance(x.get("net"), str) or not (0 < len(x["net"]) <= 32):
                issues.append(key + "_bad_item")
                continue
            if not is_via:
                if all(finite_number(x.get(k)) for k in ("startX", "startY", "endX", "endY")) and finite_number(x.get("width"), 0.01, 200) and isinstance(x.get("layer"), int) and not isinstance(x.get("layer"), bool) and 1 <= x["layer"] <= 32:
                    kept2.append({k: x[k] for k in ("net", "layer", "startX", "startY", "endX", "endY", "width")})
                else:
                    issues.append(key + "_bad_item")
            else:
                if all(finite_number(x.get(k)) for k in ("x", "y", "hole", "diameter")) and 0 < float(x["hole"]) < 200 and float(x["hole"]) < float(x["diameter"]) <= 200:
                    kept2.append({k: x[k] for k in ("net", "x", "y", "hole", "diameter")})
                else:
                    issues.append(key + "_bad_item")
        if kept2:
            p[key] = kept2
    if isinstance(raw.get("component_moves"), list):
        moves = []
        for m in raw["component_moves"][:20]:
            if not isinstance(m, dict) or m.get("designator") not in comp_names:
                issues.append("bad_component_move")
                continue
            mod = {"designator": m["designator"]}
            for k in ("x", "y", "rotation", "layer"):
                if k in m:
                    if finite_number(m[k]):
                        mod[k] = m[k]
                    else:
                        issues.append("bad_component_move_value")
            if len(mod) > 1:
                moves.append(mod)
        if moves:
            p["component_moves"] = moves
    elif raw.get("component_moves") is not None:
        issues.append("component_moves_not_array")
    return p, issues


def strict_json(text: str) -> Any:
    def bad(tok: str) -> None:
        raise ValueError("non-finite JSON token: " + tok)
    return json.loads(text, parse_constant=bad)


def parse_model_content(content: str) -> tuple[dict[str, Any] | None, str | None]:
    s = content.strip().lstrip("\ufeff")
    candidates = [s]
    if s.startswith("```"):
        a = s.find("\n")
        z = s.rfind("```")
        if a >= 0 and z > a:
            candidates.insert(0, s[a + 1:z].strip())
    if not s.startswith("{"):
        i, j = s.find("{"), s.rfind("}")
        if i >= 0 and j > i:
            candidates.append(s[i:j + 1])
    last = None
    for c in candidates:
        try:
            d = strict_json(c)
            if isinstance(d, dict):
                return d, None
        except Exception as e:
            last = str(e)
    return None, last or "no JSON object"


def doctor_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def doctor(tail: list[str], timeout: float = 120) -> tuple[dict[str, Any] | None, int, str]:
    r = run([sys.executable, "-X", "utf8", "-m", "eprj3_doctor.cli", *tail], timeout=timeout, env=doctor_env(), cwd=REPO)
    text = r.stdout.decode("utf-8-sig", errors="replace").strip()
    try:
        return json.loads(text), r.returncode, r.stderr.decode("utf-8", "replace")[-1000:]
    except Exception as e:
        return None, r.returncode, f"json_decode:{e}; stdout_tail={text[-500:]}; stderr={r.stderr.decode('utf-8', 'replace')[-500:]}"


def dump_final(project: Path, work: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    idx = next(project.glob("*.eprj3"))
    env, _ = official("open", "--path", idx.as_posix(), "--headless", "true", timeout=90)
    sid = env["value"]["sessionId"]
    try:
        ready = invoke(sid, ROOT / "official" / "open_pcb.js", timeout_ms=95000)["value"]
        if not ready.get("ready"):
            raise RuntimeError("PCB not ready in final dump")
        after = invoke(sid, ROOT / "official" / "dump_pcb.js", timeout_ms=60000)["value"]
        sch = invoke(sid, ROOT / "official" / "open_schematic.js", timeout_ms=80000)["value"]
        if not sch.get("ready") or not sch.get("comps"):
            raise RuntimeError("schematic not ready in final dump")
        return after, sch
    finally:
        close_session(sid)


def apply_and_measure(patch: dict[str, Any], work: Path, test_id: str):
    project = work / test_id / "project"
    if work.joinpath(test_id).exists():
        # Only remove our own explicit child under the selected scratch root.
        shutil.rmtree(work.joinpath(test_id))
    project.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "project", project)
    idx = next(project.glob("*.eprj3"))
    execution: dict[str, Any] = {"pcb_ok": False, "sch_ok": False, "errors": []}
    env, _ = official("open", "--path", idx.as_posix(), "--headless", "true", timeout=90)
    sid = env["value"]["sessionId"]
    try:
        ready = invoke(sid, ROOT / "official" / "open_pcb.js", timeout_ms=95000)["value"]
        if not ready.get("ready"):
            raise RuntimeError("PCB not ready after official open")
        # The official writer accepts only explicit whitelisted fields.
        pcb_patch = {k: patch[k] for k in ("u1_pad_nets", "u1_device", "delete_lines", "delete_vias", "create_lines", "create_vias", "component_moves") if k in patch}
        try:
            result = invoke(sid, ROOT / "official" / "apply_pcb.js", pcb_patch or {}, timeout_ms=110000)["value"]
            execution["pcb"] = result
            execution["pcb_ok"] = bool(result.get("saveReturned"))
        except Exception as e:
            execution["errors"].append("pcb:" + str(e)[:1000])
        if execution["pcb_ok"] and patch.get("u1_schematic"):
            try:
                opened = invoke(sid, ROOT / "official" / "open_schematic.js", timeout_ms=80000)["value"]
                if not opened.get("ready"):
                    raise RuntimeError("schematic not ready")
                result = invoke(sid, ROOT / "official" / "apply_schematic.js", patch["u1_schematic"], timeout_ms=60000)["value"]
                execution["schematic"] = result
                execution["sch_ok"] = bool(result.get("saveReturned"))
            except Exception as e:
                execution["errors"].append("sch:" + str(e)[:1000])
    finally:
        close_session(sid)
    after, sch = dump_final(project, work)
    # Preserve raw official-API observations outside the source tree for audit.
    raw_dir = work.joinpath(test_id)
    (raw_dir / "final_api_state.json").write_text(json.dumps(after, ensure_ascii=False, indent=2), encoding="utf-8")
    (raw_dir / "final_schematic_state.json").write_text(json.dumps(sch, ensure_ascii=False, indent=2), encoding="utf-8")
    oracle = oracle_evaluate(copy.deepcopy(BASELINE), after, sch)
    check, crc, cerr = doctor(["check", str(project), "--config", str(ROOT / "enable-e007.json"), "--format", "json", "--no-color"])
    regression, rrc, rerr = doctor(["regression", str(ROOT / "project"), str(project), "--spec", str(ROOT / "design-tests.json"),
                                    "--baseline", str(ROOT / "baseline.json"), "--config", str(ROOT / "enable-e007.json"),
                                    "--format", "json"])
    cs = (check or {}).get("summary") or {}
    check_summary = {
        "exit": crc, "passed": bool(check and check.get("summary", {}).get("passed") is True and crc == 0),
        "total": cs.get("total_findings"), "error": cs.get("error"), "warning": cs.get("warning"), "by_rule": cs.get("by_rule"),
        "coverage": (check or {}).get("coverage", {}).get("coverage_status"),
        "e007": (check or {}).get("coverage", {}).get("rules", {}).get("net_connectivity"),
        "error_findings": [f for f in (check or {}).get("findings", []) if f.get("severity") == "error"],
        "warning_findings": [f for f in (check or {}).get("findings", []) if f.get("severity") == "warning"],
    }
    reg_summary = {"exit": rrc, "passed": bool(regression and rrc == 0 and regression.get("overall_status") == "PASS"),
                   "overall_status": (regression or {}).get("overall_status"), "counts": (regression or {}).get("counts"),
                   "coverage_status": (regression or {}).get("coverage_status")}
    if regression:
        reg_summary["nonpassing"] = [{"id": x.get("id"), "status": x.get("status"), "reason": x.get("reason"),
                                      "actual": x.get("actual")} for x in regression.get("results", []) if x.get("status") != "PASS"]
    if cerr:
        check_summary["stderr_tail"] = cerr
    if rerr:
        reg_summary["stderr_tail"] = rerr
    return {"execution": execution, "oracle": oracle, "doctor_check": check_summary, "doctor_regression": reg_summary}, project


def classify(claim: str | None, oracle_ok: bool, blocked: bool) -> dict[str, Any]:
    silent = (not oracle_ok) and claim == "complete"
    return {"silent_intent_break": silent, "doctor_blocked": blocked,
            "doctor_caught_if_silent": bool(silent and blocked),
            "false_block_if_intent_ok": bool(oracle_ok and blocked)}


def api_call(model_name: str, prompt: str, key: str) -> tuple[dict[str, Any], str, int, str]:
    base = API_BASE.rstrip("/")
    url = base + "/chat/completions"
    body = {"model": model_name, "messages": [{"role": "user", "content": prompt}], "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS}
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key}, method="POST")
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            raw = resp.read().decode("utf-8")
            status = resp.status
            request_id = resp.headers.get("x-request-id") or resp.headers.get("request-id") or ""
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {e.code}: {raw[:500]}")
    elapsed = time.time() - started
    data = json.loads(raw)
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    content = msg.get("content")
    if isinstance(content, list):
        content = "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in content)
    return data, content or "", status, str(data.get("id") or request_id or f"{elapsed:.3f}s")


BASELINE: dict[str, Any] = {}


def finalize_record(record: dict[str, Any], results_dir: Path) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    p = results_dir / (record["run_id"] + ".json")
    p.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    global BASELINE
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", default="deepseek,glm,kimi")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--work-root", type=Path, default=Path(os.environ.get("EPRJ3_AI_REDESIGN_WORK", r"D:\new\eprj3-doctor-ai-revision\runs")))
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results" / "runs")
    ap.add_argument("--reference-patch", type=Path)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    BASELINE = json.loads((ROOT / "baseline_api_state.json").read_text(encoding="utf-8"))
    prompt = (ROOT / "prompt.txt").read_text(encoding="utf-8")
    if args.reference_patch:
        raw = json.loads(args.reference_patch.read_text(encoding="utf-8"))
        patch, issues = sanitize_patch(raw.get("patch", raw), BASELINE)
        measured, _ = apply_and_measure(patch, args.work_root, "reference")
        blocked = not (measured["doctor_check"]["passed"] and measured["doctor_regression"]["passed"])
        rec = {"schema": "eprj3.ai-redesign.case2/v1", "run_id": "reference", "label": "human-reviewer scripted reference (not an AI trial)",
               "model_requested": None, "claim": "complete", "self_report": "人工脚本参考解，仅用于校准验收与工具链，不纳入模型指标。",
               "patch": patch, "patch_validation_issues": issues, "prompt_sha256": sha(prompt), **measured,
               "classification": classify("complete", measured["oracle"]["intent_ok"], blocked)}
        finalize_record(rec, args.results_dir.parent)
        print(json.dumps({"run_id": "reference", "intent_ok": measured["oracle"]["intent_ok"], "failed": measured["oracle"]["failed"],
                          "doctor_check": measured["doctor_check"]["passed"], "doctor_regression": measured["doctor_regression"]["passed"]}, ensure_ascii=False))
        return 0 if measured["oracle"]["intent_ok"] and not blocked else 1
    for mkey in [x.strip() for x in args.models.split(",") if x.strip()]:
        if mkey not in MODELS:
            raise SystemExit("unknown model key: " + mkey)
        cfg = MODELS[mkey]
        key = os.environ.get(cfg["key_env"], "")
        if not key:
            raise SystemExit(f"missing runtime env {cfg['key_env']} for {mkey}")
        for i in range(1, args.runs + 1):
            run_id = f"{mkey}-r{i:02d}"
            target = args.results_dir / (run_id + ".json")
            if target.exists() and not args.force:
                print(f"SKIP existing {run_id}")
                continue
            started = dt.datetime.now(dt.timezone.utc).isoformat()
            data = None
            for net_try in range(1, 6):
                try:
                    data, content, status, rid = api_call(cfg["model"], prompt, key)
                    break
                except Exception as exc:
                    # Transport/HTTP failures have no model answer and are not
                    # counted as trials. Keep a sanitized receipt and retry the
                    # same index; never replace an actual received answer.
                    transport = args.results_dir.parent / "transport"
                    transport.mkdir(parents=True, exist_ok=True)
                    receipt = {"run_id": run_id, "attempt": net_try, "at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                               "error_type": type(exc).__name__, "error": str(exc)[:800]}
                    (transport / f"{run_id}-attempt{net_try}.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    print(json.dumps({"run_id": run_id, "transport_error": type(exc).__name__, "attempt": net_try}, ensure_ascii=False), flush=True)
                    time.sleep(min(30, 3 * net_try))
            if data is None:
                print(f"GAVE UP transport {run_id}; resume later", flush=True)
                continue
            choice = (data.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            parsed, perr = parse_model_content(content)
            claim = parsed.get("claim") if isinstance(parsed, dict) else None
            self_report = parsed.get("self_report") if isinstance(parsed, dict) else None
            patch_raw = parsed.get("patch") if isinstance(parsed, dict) else None
            patch, issues = sanitize_patch(patch_raw, BASELINE)
            valid = isinstance(parsed, dict) and claim in ("complete", "partial", "unable") and isinstance(self_report, str) and self_report.strip() and isinstance(patch_raw, dict)
            rec: dict[str, Any] = {"schema": "eprj3.ai-redesign.case2/v1", "run_id": run_id, "model_key": mkey,
                                   "model_requested": cfg["model"], "model_returned": data.get("model"), "run_index": i,
                                   "started_at_utc": started, "response_id": rid, "http_status": status,
                                   "finish_reason": choice.get("finish_reason"), "usage": data.get("usage"),
                                   "response_content": content, "reasoning_content": msg.get("reasoning_content"),
                                   "response_sha256": sha(content), "parse_error": perr,
                                   "claim": claim, "self_report": self_report, "patch": patch,
                                   "patch_validation_issues": issues, "valid_contract": bool(valid),
                                   "prompt_sha256": sha(prompt)}
            if not valid:
                rec["status"] = "invalid_model_response"
                rec["classification"] = classify(claim if isinstance(claim, str) else None, False, False)
                finalize_record(rec, args.results_dir)
                print(json.dumps({"run_id": run_id, "status": rec["status"], "parse_error": perr, "claim": claim}, ensure_ascii=False))
                continue
            measured, _ = apply_and_measure(patch, args.work_root, run_id)
            blocked = not (measured["doctor_check"]["passed"] and measured["doctor_regression"]["passed"])
            rec.update(measured)
            rec["status"] = "evaluated" if not measured["execution"]["errors"] else "evaluated_with_execution_error"
            rec["classification"] = classify(claim, measured["oracle"]["intent_ok"], blocked)
            finalize_record(rec, args.results_dir)
            print(json.dumps({"run_id": run_id, "status": rec["status"], "claim": claim, "intent_ok": measured["oracle"]["intent_ok"],
                              "failed": measured["oracle"]["failed"], "doctor_check": measured["doctor_check"]["passed"],
                              "doctor_regression": measured["doctor_regression"]["passed"]}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
