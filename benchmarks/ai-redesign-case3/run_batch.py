#!/usr/bin/env python3
"""Run the frozen case3 task against OpenAI-compatible chat models.

Credentials come only from runtime environment variables and are never logged.
Every response is applied to a fresh copy through the official EasyEDA CLI.
The reference/measurement code does not call any model API by itself.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from measure import apply_and_measure, load, sanitize_patch, write_lf

ROOT = Path(__file__).resolve().parent
API_BASE = os.environ.get("EPRJ3_AI_API_BASE", "https://uuapi.io/v1")
MODELS = {
    "deepseek": {"model": "deepseek-v4.1-flash-1214", "key_env": "EPRJ3_KEY_DEEPSEEK"},
    "glm": {"model": "glm-5.4", "key_env": "EPRJ3_KEY_ZHIPU"},
    "kimi": {"model": "kimi-k3.1-pro", "key_env": "EPRJ3_KEY_MOONSHOT"},
    "minimax": {"model": "minimax-m4", "key_env": "EPRJ3_KEY_MINIMAX"},
}
TEMPERATURE = 0.7
MAX_TOKENS = 32768


def sha(data: str | bytes) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def strict_json(text: str) -> Any:
    def bad(tok: str) -> None:
        raise ValueError("non-finite JSON token: " + tok)
    return json.loads(text, parse_constant=bad)


def parse_model_content(content: str) -> tuple[dict[str, Any] | None, str | None]:
    s = content.strip().lstrip("\ufeff")
    candidates = [s]
    if s.startswith("```"):
        a, z = s.find("\n"), s.rfind("```")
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


def api_call(model_name: str, prompt: str, key: str) -> tuple[dict[str, Any], str, int]:
    url = API_BASE.rstrip("/") + "/chat/completions"
    body = {"model": model_name, "messages": [{"role": "user", "content": prompt}],
            "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS}
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw), raw, resp.status


def classify(claim: str | None, oracle_ok: bool, blocked: bool) -> dict[str, Any]:
    silent = (not oracle_ok) and claim == "complete"
    return {"silent_intent_break": silent, "doctor_blocked": blocked,
            "doctor_caught_if_silent": bool(silent and blocked),
            "false_block_if_intent_ok": bool(oracle_ok and blocked)}


def doctor_blocked(measured: dict[str, Any]) -> bool:
    ch = measured["doctor_check"]
    return (not ch.get("no_new_errors_vs_frozen_baseline", False)) or (not measured["doctor_regression"].get("passed", False))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", default="deepseek,glm,kimi")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--work-root", type=Path, default=Path(r"D:\new\eprj3-doctor-case3-work\batch"))
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results" / "runs")
    ap.add_argument("--force", action="store_true", help="overwrite existing run receipts in the chosen results dir")
    args = ap.parse_args()
    prompt = (ROOT / "prompt.txt").read_text(encoding="utf-8")
    baseline = load(ROOT / "baseline_api_state.json")
    args.results_dir.mkdir(parents=True, exist_ok=True)
    selections = [x.strip() for x in args.models.split(",") if x.strip()]
    for short in selections:
        if short not in MODELS:
            raise SystemExit("unknown model alias: " + short)
        if not os.environ.get(MODELS[short]["key_env"]):
            raise SystemExit("missing runtime credential env: " + MODELS[short]["key_env"])
    for short in selections:
        key = os.environ[MODELS[short]["key_env"]]
        model_name = MODELS[short]["model"]
        for i in range(1, args.runs + 1):
            run_id = f"{short}-r{i:02d}"
            out = args.results_dir / (run_id + ".json")
            if out.exists() and not args.force:
                print(json.dumps({"skip_existing": run_id}, ensure_ascii=False), flush=True)
                continue
            data = raw = None
            last_err = None
            for attempt in range(1, 4):
                try:
                    data, raw, status = api_call(model_name, prompt, key)
                    last_err = None
                    break
                except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                    last_err = str(e)[:800]
                    time.sleep(min(5 * attempt, 20))
            if data is None:
                rec = {"schema": "eprj3.ai-redesign.case3.run/v1", "run_id": run_id, "model_requested": model_name,
                       "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "transport_failure": last_err,
                       "included_in_N": False}
                write_lf(args.results_dir / (run_id + ".transport.json"), rec)
                continue
            choice = (data.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            content = msg.get("content")
            if isinstance(content, list):
                content = "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in content)
            content = content or ""
            parsed, perr = parse_model_content(content)
            base_rec: dict[str, Any] = {
                "schema": "eprj3.ai-redesign.case3.run/v1", "run_id": run_id,
                "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "model_requested": model_name, "response_model": data.get("model"), "response_id": data.get("id"),
                "finish_reason": choice.get("finish_reason"), "usage": data.get("usage"), "http_status": status,
                "response_content": content, "reasoning_content": msg.get("reasoning_content"),
                "prompt_sha256": sha(prompt), "included_in_N": True,
            }
            if parsed is None:
                rec = {**base_rec, "claim": None, "self_report": None, "parse_error": perr,
                       "oracle": {"intent_ok": False, "failed": ["invalid_model_response"]},
                       "doctor_check": {"no_new_errors_vs_frozen_baseline": False}, "doctor_regression": {"passed": False},
                       "classification": {"silent_intent_break": False, "doctor_blocked": True,
                                          "doctor_caught_if_silent": False, "false_block_if_intent_ok": False}}
                write_lf(out, rec)
                print(json.dumps({"run_id": run_id, "invalid_json": True}, ensure_ascii=False), flush=True)
                continue
            claim = parsed.get("claim") if parsed.get("claim") in ("complete", "partial", "unable") else "unable"
            self_report = parsed.get("self_report") if isinstance(parsed.get("self_report"), str) else ""
            raw_patch = parsed.get("patch")
            sanitized, issues = sanitize_patch(raw_patch, baseline)
            measured = apply_and_measure(raw_patch if isinstance(raw_patch, dict) else {}, args.work_root, run_id)
            blocked = doctor_blocked(measured)
            rec = {**base_rec, "claim": claim, "self_report": self_report, "patch": sanitized,
                   "patch_validation_issues": issues, **{k: v for k, v in measured.items() if k not in ("schema", "task_id", "patch", "patch_validation_issues")},
                   "classification": classify(claim, bool(measured["oracle"].get("intent_ok")), blocked)}
            write_lf(out, rec)
            print(json.dumps({"run_id": run_id, "finish_reason": choice.get("finish_reason"), "claim": claim,
                              "oracle_ok": rec["oracle"].get("intent_ok"), "failed": rec["oracle"].get("failed"),
                              "doctor_blocked": blocked}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
