#!/usr/bin/env python3
"""Ten-vendor compatibility test through Doctor's deterministic declarative-test path.

The models do not explain a report and they do not decide PASS/FAIL.  Each model receives the same
frozen natural-language task and must return candidate core assertions as JSON.  This harness merges
those assertions into the frozen baseline binding, then the actual Doctor CLI executes
``spec validate``, initial ``test`` and ``regression`` over frozen initial/benign/damaged/restored
snapshots.  Only those deterministic core outcomes are graded.  API credentials are read from named
environment variables in memory only and are never written to receipts.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

BENCH = Path(__file__).resolve().parent
REPO = BENCH.parents[1]
SRC = REPO / "src"
RESULTS = BENCH / "results"
RESPONSES = RESULTS / "responses"
CORE = RESULTS / "core"
PROMPT = BENCH / "prompt.txt"
EXAMPLE = REPO / "examples" / "declarative-acceptance"
PROJECT = EXAMPLE / "project"
BASELINE = EXAMPLE / "acceptance" / "baseline.json"
TEMPLATE_SPEC = EXAMPLE / "acceptance" / "design-tests.json"
BASE_URL = "https://uuapi.io/v1"

# Seven independent vendors, one explicitly selected model per vendor.  Only variable names live here.
MODELS = [
    {"id": "deepseek", "vendor": "DeepSeek", "model": "deepseek-v4.1-flash-1214", "key_env": "EPRJ3_KEY_DEEPSEEK"},
    {"id": "glm", "vendor": "智谱 GLM", "model": "glm-5.4", "key_env": "EPRJ3_KEY_ZHIPU"},
    {"id": "kimi", "vendor": "Moonshot Kimi", "model": "kimi-k3.1-pro", "key_env": "EPRJ3_KEY_MOONSHOT"},
    {"id": "minimax", "vendor": "MiniMax", "model": "minimax-m4", "key_env": "EPRJ3_KEY_MINIMAX"},
    {"id": "gpt", "vendor": "OpenAI", "model": "gpt-6.3-astra", "key_env": "EPRJ3_KEY_OPENAI"},
    {"id": "gemini", "vendor": "Google", "model": "gemini-3.8-flash", "key_env": "EPRJ3_KEY_GEMINI"},
    {"id": "claude", "vendor": "Anthropic", "model": "claude-sonnet-4-6", "key_env": "EPRJ3_KEY_CLAUDE"},
    {"id": "qwen", "vendor": "阿里通义 Qwen", "model": "qwen4-max", "key_env": "EPRJ3_KEY_ANTDIGITAL", "base_url": "https://maas-api.antdigital.com/v1"},
    {"id": "ling", "vendor": "蚂蚁百灵 Ling", "model": "ling-3.2-flash", "key_env": "EPRJ3_KEY_ANTDIGITAL", "base_url": "https://maas-api.antdigital.com/v1"},
    {"id": "doubao", "vendor": "字节豆包 Doubao", "model": "doubao-seed-2-2-turbo-261215", "key_env": "EPRJ3_KEY_VOLCENGINE", "base_url": "https://ark.cn-beijing.volces.com/api/v3"},
]

EXPECTED_TESTS = ("J1_POSITION", "U1_POSITION", "GND_WIDTH", "J1_VCC", "NO_NEW_FINDINGS")
RULES = {"E001", "E002", "E003", "E004", "E005", "E006", "W001", "W002", "W003", "W004"}
EXPECTED_INITIAL = {"overall": "PASS", "exit": 0, "statuses": {k: "PASS" for k in EXPECTED_TESTS}}
EXPECTED_BENIGN = EXPECTED_INITIAL
EXPECTED_RESTORED = EXPECTED_INITIAL
EXPECTED_DAMAGED = {
    "overall": "FAIL",
    "exit": 1,
    "statuses": {
        "J1_POSITION": "FAIL", "U1_POSITION": "PASS", "GND_WIDTH": "FAIL",
        "J1_VCC": "FAIL", "NO_NEW_FINDINGS": "FAIL",
    },
    "reasons": {
        "J1_POSITION": "position_out_of_tolerance",
        "U1_POSITION": "position_within_tolerance",
        "GND_WIDTH": "track_width_below_min",
        "J1_VCC": "pad_net_changed",
        "NO_NEW_FINDINGS": "new_findings",
    },
}


def sha(data: str | bytes) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def scrub(value: Any, secrets: list[str]) -> Any:
    if isinstance(value, str):
        for secret in secrets:
            if secret:
                value = value.replace(secret, "[REDACTED]")
        return value
    if isinstance(value, dict):
        return {k: scrub(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(v, secrets) for v in value]
    return value


# ---------------------------------------------------------------------------
# Live collection: core model input is identical for every vendor except the model ID.


def call_one(spec: dict[str, str], prompt: str, key: str) -> dict[str, Any]:
    request_body = {
        "model": spec["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }
    started = now_utc()
    t0 = time.monotonic()
    status: int | None = None
    raw_bytes = b""
    error: str | None = None
    req = urllib.request.Request(
        spec.get("base_url", BASE_URL).rstrip("/") + "/chat/completions",
        data=json.dumps(request_body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in (1, 2):
        try:
            with opener.open(req, timeout=240) as response:
                status = int(response.status)
                raw_bytes = response.read()
            error = None
            break
        except urllib.error.HTTPError as exc:
            status = int(exc.code)
            raw_bytes = exc.read()
            error = f"http_{exc.code}"
            if exc.code < 500 and exc.code != 429:
                break
        except Exception as exc:  # timeout/DNS/TLS: retain typed error only
            error = type(exc).__name__
        if attempt == 1:
            time.sleep(3)
    elapsed = round(time.monotonic() - t0, 3)
    text = raw_bytes.decode("utf-8", "replace")
    body: Any = None
    try:
        body = json.loads(text) if text else None
    except ValueError:
        body = text[-4000:]
    record = {
        "schema": "eprj3.model-core-compat.response/v1",
        "vendor_id": spec["id"],
        "vendor": spec["vendor"],
        "model_requested": spec["model"],
        "requested_at_utc": started,
        "elapsed_s": elapsed,
        "http_status": status,
        "error": error,
        "request": {"model": spec["model"], "temperature": 0, "messages_sha256": sha(canonical(request_body["messages"]))},
        "request_sha256": sha(canonical(request_body)),
        "response_body": body,
    }
    return scrub(record, [key])


def collect(only: list[str] | None = None) -> int:
    prompt = PROMPT.read_text(encoding="utf-8")
    RESPONSES.mkdir(parents=True, exist_ok=True)
    plan = [m for m in MODELS if not only or m["id"] in only]

    def work(spec: dict[str, str]) -> dict[str, Any]:
        key = os.environ.get(spec["key_env"], "")
        if not key:
            raise RuntimeError(f"missing credential environment variable {spec['key_env']}")
        rec = call_one(spec, prompt, key)
        write_json(RESPONSES / f"{spec['id']}.json", rec)
        body = rec.get("response_body")
        content = ""
        finish = None
        returned = None
        if isinstance(body, dict):
            returned = body.get("model")
            try:
                choice = body["choices"][0]
                finish = choice.get("finish_reason")
                content = (choice.get("message") or {}).get("content") or ""
            except Exception:
                pass
        print(f"{spec['id']:<9} http={rec['http_status']} error={rec['error']} finish={finish} chars={len(content)} elapsed={rec['elapsed_s']}s returned={returned}", flush=True)
        return rec

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(plan))) as pool:
        list(pool.map(work, plan))
    return 0


# ---------------------------------------------------------------------------
# Deterministic grading through actual Doctor CLI core execution.


def extract_response(record: dict[str, Any]) -> tuple[str, str | None]:
    body = record.get("response_body")
    if not isinstance(body, dict):
        return "", None
    try:
        choice = body["choices"][0]
        msg = choice.get("message") or {}
        return str(msg.get("content") or ""), choice.get("finish_reason")
    except Exception:
        return "", None


def parse_candidate(text: str) -> tuple[dict[str, Any] | None, str | None]:
    candidates = [text.strip()]
    if "```" in text:
        parts = text.split("```")
        for part in parts[1:]:
            cleaned = part.strip()
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].lstrip()
            if cleaned.startswith("{"):
                candidates.append(cleaned)
    for candidate in candidates:
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict) and isinstance(obj.get("tests"), list):
                return obj, None
        except ValueError:
            pass
    # Tolerate prose around one JSON object; the returned tests still go through core validation.
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            obj, _ = decoder.raw_decode(text[idx:])
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("tests"), list):
            return obj, None
    return None, "no_json_object_with_tests_array"


def _number(value: Any, expected: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and abs(float(value) - expected) <= 1e-12


def semantic_key(test: Any) -> str | None:
    if not isinstance(test, dict):
        return None
    assertion = test.get("assert")
    target = test.get("target") if isinstance(test.get("target"), dict) else {}
    if assertion == "position_unchanged":
        if target.get("designator") == "J1" and _number(test.get("tolerance_mm"), 0.05):
            return "J1_POSITION"
        if target.get("designator") == "U1" and _number(test.get("tolerance_mm"), 0.05):
            return "U1_POSITION"
    if assertion == "track_width_min" and test.get("net") == "GND" and _number(test.get("min_mm"), 0.25):
        return "GND_WIDTH"
    if assertion == "preserve_pad_net" and target.get("designator") == "J1" and str(target.get("pad")) == "1" and test.get("expected_net") == "VCC":
        return "J1_VCC"
    if assertion == "no_new_findings":
        severity = test.get("severity")
        rules = test.get("rule_ids")
        if isinstance(severity, list) and len(severity) == 2 and set(severity) == {"error", "warning"} and isinstance(rules, list) and len(rules) == 10 and set(rules) == RULES:
            return "NO_NEW_FINDINGS"
    return None


def core_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    for name in list(env):
        if name.startswith("EPRJ3_AI_"):
            env.pop(name, None)
    return env


def run_cli(argv: list[str]) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "eprj3_doctor.cli", *argv], cwd=str(REPO), env=core_env(),
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    raw: Any = None
    try:
        raw = json.loads(proc.stdout)
    except ValueError:
        pass
    return {"exit_code": proc.returncode, "parsed": raw, "stdout": proc.stdout, "stderr": proc.stderr}


def prepare_variants(root: Path) -> dict[str, Path]:
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from eprj3_doctor.demo_declarative import _apply_benign_revision, _apply_damaging_revision

    paths = {"initial": root / "initial", "benign": root / "benign", "damaged": root / "damaged", "restored": root / "restored"}
    for name, path in paths.items():
        shutil.copytree(PROJECT, path)
    _apply_benign_revision(paths["benign"])
    _apply_damaging_revision(paths["damaged"])
    return paths


def summarize_stage(run: dict[str, Any], key_by_id: dict[str, str]) -> dict[str, Any]:
    raw = run.get("parsed") if isinstance(run.get("parsed"), dict) else {}
    results = raw.get("results") if isinstance(raw.get("results"), list) else []
    rows = []
    for item in results:
        if not isinstance(item, dict):
            continue
        rows.append({
            "id": item.get("id"), "semantic": key_by_id.get(str(item.get("id"))),
            "assertion": item.get("assertion"), "status": item.get("status"), "reason": item.get("reason"),
        })
    return {
        "exit_code": run.get("exit_code"), "overall_status": raw.get("overall_status"), "counts": raw.get("counts"),
        "assertions": rows, "raw_json": run.get("parsed"), "stderr": run.get("stderr") or None,
    }


def expected_stage(stage: dict[str, Any], expected: dict[str, Any]) -> bool:
    rows = stage.get("assertions") or []
    got = {r.get("semantic"): r.get("status") for r in rows}
    if stage.get("exit_code") != expected["exit"] or stage.get("overall_status") != expected["overall"] or got != expected["statuses"]:
        return False
    if len(rows) != 5:
        return False
    reasons = expected.get("reasons") or {}
    for row in rows:
        if row.get("semantic") in reasons and row.get("reason") != reasons[row["semantic"]]:
            return False
    return True


def evaluate() -> dict[str, Any]:
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from eprj3_doctor import __version__

    prompt = PROMPT.read_text(encoding="utf-8")
    records = []
    with tempfile.TemporaryDirectory(prefix="eprj3-model-core-") as td:
        root = Path(td)
        paths = prepare_variants(root)
        shutil.copyfile(BASELINE, root / "baseline.json")
        template = json.loads(TEMPLATE_SPEC.read_text(encoding="utf-8"))
        for spec in MODELS:
            mid = spec["id"]
            response_path = RESPONSES / f"{mid}.json"
            record = json.loads(response_path.read_text(encoding="utf-8"))
            content, finish = extract_response(record)
            body = record.get("response_body") if isinstance(record.get("response_body"), dict) else {}
            returned = body.get("model")
            obj, parse_error = parse_candidate(content)
            tests = obj.get("tests") if isinstance(obj, dict) and isinstance(obj.get("tests"), list) else []
            key_by_id: dict[str, str] = {}
            key_list: list[str | None] = []
            valid_ids = True
            for test in tests:
                semantic = semantic_key(test)
                key_list.append(semantic)
                tid = test.get("id") if isinstance(test, dict) else None
                if isinstance(tid, str) and tid.strip() and tid not in key_by_id:
                    key_by_id[tid] = semantic or "UNRECOGNIZED"
                else:
                    valid_ids = False
            semantic_coverage = Counter(key_list) == Counter(EXPECTED_TESTS)
            authored = {**template, "tests": tests}
            spec_path = root / f"spec-{mid}.json"
            write_json(spec_path, authored)
            core_dir = CORE / mid
            core_dir.mkdir(parents=True, exist_ok=True)
            write_json(core_dir / "authored-spec.json", authored)
            validate = summarize_stage(run_cli(["spec", "validate", str(spec_path)]), key_by_id)
            # spec validate output is {"ok": true, "errors": []}; wrap it with its process exit.
            write_json(core_dir / "spec-validate.json", {"exit": validate["exit_code"], "raw": validate["raw_json"], "stderr": validate["stderr"]})
            schema_valid = validate["exit_code"] == 0 and isinstance(validate["raw_json"], dict) and validate["raw_json"].get("ok") is True and not validate["raw_json"].get("errors")
            stages: dict[str, Any] = {}
            if schema_valid and valid_ids and len(tests) > 0:
                commands = {
                    "initial-test": ["test", str(paths["initial"]), "--spec", str(spec_path), "--baseline", str(root / "baseline.json"), "-f", "json"],
                    "benign-regression": ["regression", str(paths["initial"]), str(paths["benign"]), "--spec", str(spec_path), "--baseline", str(root / "baseline.json"), "-f", "json"],
                    "damaged-regression": ["regression", str(paths["initial"]), str(paths["damaged"]), "--spec", str(spec_path), "--baseline", str(root / "baseline.json"), "-f", "json"],
                    "restored-regression": ["regression", str(paths["initial"]), str(paths["restored"]), "--spec", str(spec_path), "--baseline", str(root / "baseline.json"), "-f", "json"],
                }
                for name, command in commands.items():
                    run = run_cli(command)
                    stage = summarize_stage(run, key_by_id)
                    stages[name] = stage
                    write_json(core_dir / f"{name}.json", run.get("parsed") if run.get("parsed") is not None else {"exit": run.get("exit_code"), "stdout": run.get("stdout"), "stderr": run.get("stderr")})
            response_ok = bool(record.get("http_status") == 200 and not record.get("error") and finish == "stop" and content.strip())
            identity_match = bool(returned == spec["model"])
            criteria = {
                "response_complete": response_ok,
                "identity_match": identity_match,
                "valid_json_with_exactly_five_tests": bool(obj is not None and len(tests) == 5),
                "unique_ids": bool(valid_ids and len(key_by_id) == len(tests)),
                "semantic_coverage_exact": semantic_coverage,
                "core_spec_valid": bool(schema_valid),
                "initial_test_expected": False, "benign_regression_expected": False,
                "damaged_regression_discriminates": False, "restored_regression_expected": False,
            }
            if len(stages) == 4:
                criteria["initial_test_expected"] = expected_stage(stages["initial-test"], EXPECTED_INITIAL)
                criteria["benign_regression_expected"] = expected_stage(stages["benign-regression"], EXPECTED_BENIGN)
                criteria["damaged_regression_discriminates"] = expected_stage(stages["damaged-regression"], EXPECTED_DAMAGED)
                criteria["restored_regression_expected"] = expected_stage(stages["restored-regression"], EXPECTED_RESTORED)
            core_pass = all(criteria.values())
            records.append({
                "vendor_id": mid, "vendor": spec["vendor"], "requested_model": spec["model"], "returned_model": returned,
                "http_status": record.get("http_status"), "finish_reason": finish,
                "requested_at_utc": record.get("requested_at_utc"), "elapsed_s": record.get("elapsed_s"),
                "response_chars": len(content), "response_sha256": sha(content),
                "response_file_sha256": sha(response_path.read_bytes()),
                "response_file": f"results/responses/{mid}.json",
                "parse_error": parse_error, "semantic_by_id": key_by_id,
                "criteria": criteria, "core_compatibility_pass": core_pass,
                "stages": stages,
            })
    counts = {
        "vendors": len(records),
        "response_complete": sum(r["criteria"]["response_complete"] for r in records),
        "identity_match": sum(r["criteria"]["identity_match"] for r in records),
        "core_compatibility_pass": sum(r["core_compatibility_pass"] for r in records),
        "core_pass_vendors": [r["vendor_id"] for r in records if r["core_compatibility_pass"]],
        "failed_vendors": [r["vendor_id"] for r in records if not r["core_compatibility_pass"]],
    }
    summary = {
        "schema": "eprj3.model-core-compat/v1",
        "status": "live_real_model_calls_scored_only_by_core_cli",
        "tool": {"version": __version__, "entrypoint": "python -m eprj3_doctor.cli spec validate|test|regression"},
        "task": {
            "prompt_sha256": sha(prompt.encode("utf-8")),
            "project_source": "examples/declarative-acceptance/project",
            "baseline_sha256": sha(BASELINE.read_bytes()),
            "template_spec_sha256": sha(TEMPLATE_SPEC.read_bytes()),
            "revisions": ["initial", "benign: move only unprotected R4 +20mil", "damaged: move J1, thin two GND tracks, change J1.1 net", "restored: original project copy"],
            "expected_tests": list(EXPECTED_TESTS),
            "assertion_count_per_response": 5,
            "independent_variable": "vendor/model; identical prompt, temperature=0, frozen project/baseline and core CLI",
        },
        "counts": counts,
        "vendors": records,
    }
    write_json(RESULTS / "summary.json", summary)
    manifest = []
    for path in sorted(p for p in RESULTS.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt" and p.name != "evaluate.stdout.txt"):
        manifest.append(f"{sha(path.read_bytes())}  {path.relative_to(RESULTS).as_posix()}")
    (RESULTS / "SHA256SUMS.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8", newline="\n")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("collect", "evaluate", "all"))
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()] or None
    if args.action in ("collect", "all"):
        collect(only)
    if args.action in ("evaluate", "all"):
        summary = evaluate()
        for row in summary["vendors"]:
            print(f"{row['vendor_id']:<9} model={row['requested_model']:<34} returned={row['returned_model']} core_pass={row['core_compatibility_pass']} criteria={row['criteria']}")
        print(json.dumps(summary["counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
