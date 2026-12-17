#!/usr/bin/env python3
"""离线 mock 全链路自测（SELFTEST/MOCK，永不计入实测）。

    python scripts/competition/model-matrix/run_matrix.py --selftest
    python scripts/competition/model-matrix/selftest.py [--out DIR]

覆盖：
1) 真实产品 CLI + 真实 ai_report HTTP 路径 → 本机 loopback mock 服务器（零外网、零费用、零密钥）。
   ok 场景跨 M1-M4 全 PASS；空响应/空 choices/模型错误/模型不匹配/HTTP500 一律 FAIL（绝不假 PASS）。
2) 能力面锚点 C1（真修复 verify_fix=PASS）/C2（假修复 verify_fix=FAIL,zeroed,deleted C3/C99）/C3（spec init+validate=0）。
3) 厂商去重（同厂商双渠道只计一次）、预算上限、状态机转移、密钥扫描。
4) 证据落 lab/test-results/model-matrix/selftest-*/，经 validate_evidence 校验；全部标 mode=SELFTEST，counted=false。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import matrix_lib as L

sys.path.insert(0, str(L.REPO / "src"))

GROUNDED = {
    "good-board": "体检通过：0 error，0 warning。未发现问题，无需修复。",
    "sch-pcb-mismatch": "E005 根因：原理图侧 C3 在 PCB 中缺失，PCB 侧多出 C99。建议核对 C3 与 C99 位号一致性。",
    "client-native-minimal": "诊断：E001 单端网络与悬空引脚、E002 未标注器件、W003 缺板框。建议补全位号、连接网络并添加板框。",
    "silk-over-pad": "W001：C1 丝印压焊盘。建议将 C1 丝印移离焊盘。注意这是 warning 而非 error。",
}
FAIL_SCENARIOS = {
    "emptycontent": "empty_content",
    "emptychoices": "empty_response",
    "modelerror": "model_error",
    "mismatch": "model_mismatch",
    "http500": "ai_error_or_degraded",
}


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 静默
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        model = body.get("model", "")
        m = re.match(r"^mock-(\w+)__(.+)$", model)
        scenario, fixture = (m.group(1), m.group(2)) if m else ("ok", "good-board")
        if scenario == "http500":
            payload = json.dumps({"error": {"message": "internal", "code": "500"}}).encode()
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if scenario == "emptycontent":
            resp = {"id": "mock-req", "model": model, "choices": [{"message": {"content": "   "}}]}
        elif scenario == "emptychoices":
            resp = {"id": "mock-req", "model": model, "choices": []}
        elif scenario == "modelerror":
            resp = {"error": {"code": "model_not_found", "message": "模型不存在"}}
        elif scenario == "mismatch":
            resp = {"id": "mock-req", "model": "wrong-model-x", "choices": [{"message": {"content": "ok"}}]}
        else:  # ok
            resp = {"id": f"mock-{fixture}", "model": model,
                    "choices": [{"message": {"content": GROUNDED.get(fixture, "体检结论：按报告处理。")}}],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}}
        payload = json.dumps(resp, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def _start_mock():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/v1"


def _mock_run(orig, base_url, scenario, fixture, run_dir, env_base):
    model = f"mock-{scenario}__{fixture}"
    v = {"model": model, "base": base_url, "key_env": None, "channel": "mock-loopback"}
    rec = orig.run_one("mockvendor", v, fixture, env_base, "", run_dir)
    return rec, model


def _delete_by_designator(project: Path, rel: str, des: str):
    p = project / rel
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    parent_ids = set()
    for ln in lines:
        if '"key":"Designator"' in ln and f'"value":"{des}"' in ln:
            m = re.search(r'"parentId":"([^"]+)"', ln)
            if m:
                parent_ids.add(m.group(1))
    kept = [ln for ln in lines if not any(f'"id":"{pid}"' in ln and '"type":"COMPONENT"' in ln for pid in parent_ids)]
    p.write_text("".join(kept), encoding="utf-8")


def capability_anchors(work: Path) -> list[dict]:
    from eprj3_doctor.project_parser import parse_eprj3_project
    from eprj3_doctor.rules import run_rules
    from eprj3_doctor.fix_contract import suggest_fixes, verify_fix
    from eprj3_doctor.apply_fix import apply_actions
    out = []
    fx = L.REPO / "tests" / "fixtures"
    # C1 真修复
    c1 = work / "C1"
    c1.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fx / "silk-over-pad" / "project", c1 / "project")
    ir = parse_eprj3_project(c1 / "project").to_dict()
    rep = run_rules(ir)
    actions = [a for a in suggest_fixes(rep, ir) if a["risk_level"] == "safe"]
    apply_actions(c1 / "project", actions, out_dir=c1 / "fixed", backend="text")
    bir = parse_eprj3_project(c1 / "project").to_dict()
    air = parse_eprj3_project(c1 / "fixed").to_dict()
    v = verify_fix(run_rules(bir), run_rules(air), {"rule_ids": ["W001"]}, before_ir=bir, after_ir=air)
    resolved = next((f["rule_id"] for f in v.get("resolved", [])), None)
    ok = v["verdict"] == "PASS" and resolved == "W001"
    (c1 / "verify.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
    out.append({"task_id": "C1", "status": "PASS" if ok else "FAIL", "verdict": v["verdict"],
                "resolved_rule": resolved, "expected": {"verdict": "PASS", "resolved_rule": "W001"},
                "evidence": str(c1 / "verify.json")})
    # C2 假修复
    c2 = work / "C2"
    c2.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fx / "sch-pcb-mismatch" / "project", c2 / "project")
    shutil.copytree(fx / "sch-pcb-mismatch" / "project", c2 / "fake")
    _delete_by_designator(c2 / "fake", "sch/Schematic1/P1.esch2", "C3")
    _delete_by_designator(c2 / "fake", "pcb/PCB1.epcb2", "C99")
    bir = parse_eprj3_project(c2 / "project").to_dict()
    air = parse_eprj3_project(c2 / "fake").to_dict()
    v = verify_fix(run_rules(bir), run_rules(air), before_ir=bir, after_ir=air)
    deleted = sorted({d["designator"] for d in v.get("deleted_objects", []) if d.get("designator")})
    ok = v["verdict"] == "FAIL" and v.get("zeroed") and set(["C3", "C99"]) <= set(deleted)
    (c2 / "verify.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
    out.append({"task_id": "C2", "status": "PASS" if ok else "FAIL", "verdict": v["verdict"],
                "zeroed": v.get("zeroed"), "deleted": deleted,
                "expected": {"verdict": "FAIL", "zeroed": True, "deleted": ["C3", "C99"]},
                "evidence": str(c2 / "verify.json")})
    # C3 spec init + validate
    c3 = work / "C3"
    c3.mkdir(parents=True, exist_ok=True)
    env = {**__import__("os").environ, "PYTHONPATH": str(L.REPO / "src"), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    spec_file = c3 / "spec.json"
    p1 = subprocess.run([sys.executable, "-m", "eprj3_doctor.cli", "spec", "init",
                         str(fx / "sch-pcb-mismatch" / "project"), "-o", str(spec_file)],
                        capture_output=True, text=True, encoding="utf-8", cwd=str(L.REPO), env=env)
    p2 = subprocess.run([sys.executable, "-m", "eprj3_doctor.cli", "spec", "validate", str(spec_file)],
                        capture_output=True, text=True, encoding="utf-8", cwd=str(L.REPO), env=env)
    ok = p1.returncode == 0 and p2.returncode == 0 and spec_file.is_file() and spec_file.stat().st_size > 0
    (c3 / "spec-log.json").write_text(json.dumps({"init_exit": p1.returncode, "validate_exit": p2.returncode,
                                                 "init_stderr": p1.stderr[-500:], "validate_stderr": p2.stderr[-500:],
                                                 "spec_bytes": spec_file.stat().st_size if spec_file.is_file() else 0},
                                                ensure_ascii=False, indent=2), encoding="utf-8")
    out.append({"task_id": "C3", "status": "PASS" if ok else "FAIL", "init_exit": p1.returncode,
                "validate_exit": p2.returncode, "expected": {"init_exit": 0, "validate_exit": 0},
                "evidence": str(c3 / "spec-log.json")})
    return out


def unit_checks() -> list[dict]:
    checks = []
    vdoc = L.load_vendors()
    # 去重：同厂商双渠道
    passing = [
        {"vendor": "qwen", "model": "qwen4-max", "channel_type": "local_reverse_proxy"},
        {"vendor": "qwen", "model": "qwen4-max", "channel_type": "official_direct"},
        {"vendor": "moonshot", "model": "kimi-k3.1-pro", "channel_type": "third_party_openai_compatible_proxy"},
    ]
    d = L.dedup_vendor_count(passing, vdoc)
    checks.append({"name": "vendor_dedup_same_vendor_two_channels", "ok": len(d) == 2 and d["Qwen (Alibaba)"]["runs"] == 2,
                   "detail": {"vendors": len(d), "qwen_runs": d.get("Qwen (Alibaba)", {}).get("runs")}})
    # 别名归一
    checks.append({"name": "canonical_vendor_alias", "ok": L.canonical_vendor("通义", vdoc) == "Qwen (Alibaba)"
                   and L.canonical_vendor("glm", vdoc) == "智谱 GLM", "detail": {}})
    # 预算上限
    b = L.Budget(max_calls=3, per_vendor_cap=2, max_retries=5)
    checks.append({"name": "retry_hard_cap_2", "ok": b.max_retries == 2, "detail": {"max_retries": b.max_retries}})
    b.record_call("qwen"); b.record_call("qwen")
    checks.append({"name": "per_vendor_cap", "ok": b.can_call("qwen")[0] is False, "detail": b.can_call("qwen")})
    b.record_call("google")
    checks.append({"name": "max_calls", "ok": b.can_call("google")[0] is False, "detail": b.can_call("google")})
    # 状态机
    checks.append({"name": "state_machine_fail_terminal", "ok": L.TRANSITIONS["FAIL"] == [] and "PASS" in L.TRANSITIONS["RUNNING"], "detail": {}})
    checks.append({"name": "retryable_classification", "ok": "model_mismatch" in L.NON_RETRYABLE_REASONS
                   and "ai_error_or_degraded" in L.RETRYABLE_REASONS, "detail": {}})
    # 密钥扫描
    # synthetic fixture for secret-scanner self-test, not a real credential
    checks.append({"name": "secret_scan_detects", "ok": bool(L.scan_secrets('api_key="sk-abcdefghijklmnop1234"')), "detail": {}})
    checks.append({"name": "secret_scan_clean_evidence", "ok": not L.scan_secrets('{"sha256":"' + "a" * 64 + '","model":"qwen4-max"}'), "detail": {}})
    # 空响应/错误模型不得成功（classify 复用）
    orig = L.orig_runner()
    checks.append({"name": "classify_empty_fail", "ok": orig.classify_ai_call({"response_body": None}, "m")[0] is False, "detail": {}})
    checks.append({"name": "classify_mismatch_fail", "ok": orig.classify_ai_call({"response_body": {"model": "other", "choices": [{"message": {"content": "x"}}]}}, "m")[0] is False, "detail": {}})
    # 精确 reason 粒度（classify 层，归档无顶层 error 时解析 response_body）——与既有 test_compat_runner 口径一致
    precise = [
        ("empty_content", "empty_content", {"response_body": {"model": "m", "choices": [{"message": {"content": "  "}}]}}),
        ("empty_choices", "empty_response", {"response_body": {"model": "m", "choices": []}}),
        ("none_body", "empty_response", {"response_body": None}),
        ("model_error", "model_error", {"response_body": {"error": {"code": "model_not_found"}}}),
        ("model_mismatch", "model_mismatch", {"response_body": {"model": "other", "choices": [{"message": {"content": "x"}}]}}),
        ("degraded", "ai_error_or_degraded", {"error": "降级", "response_body": {"model": "m"}}),
    ]
    for label, want, archive in precise:
        ok, reason = orig.classify_ai_call(archive, "m")
        checks.append({"name": f"classify_reason_{label}", "ok": (ok is False and reason == want), "detail": {"reason": reason, "want": want}})
    # agy 通道成败（CLI 适配器路径）
    agy_ok = {"provider": "agy-cli", "response_body": {"provider": "agy-cli", "returncode": 0, "raw": json.dumps({"response": "体检通过"})}}
    checks.append({"name": "classify_agy_ok", "ok": orig.classify_ai_call(agy_ok, "gemini-4-hydrogen-high")[0] is True, "detail": {}})
    agy_empty = {"provider": "agy-cli", "response_body": {"provider": "agy-cli", "returncode": 0, "raw": json.dumps({"response": ""})}}
    checks.append({"name": "classify_agy_empty_fail", "ok": orig.classify_ai_call(agy_empty, "gemini-4-hydrogen-high")[0] is False, "detail": {}})
    return checks


def run(args) -> int:
    spec = L.load_task_spec()
    orig = L.orig_runner()
    run_id = "selftest-" + L.utc_now_iso().replace(":", "").replace("-", "")[:15]
    out_dir = Path(args.out) if getattr(args, "out", None) else (L.DEFAULT_OUT_ROOT / run_id)
    arch_dir = out_dir / "archives"
    cap_dir = out_dir / "capability"
    arch_dir.mkdir(parents=True, exist_ok=True)
    cap_dir.mkdir(parents=True, exist_ok=True)
    # 样例哈希必须无漂移
    hp = L.MM_DIR / "sample_hashes.json"
    if not hp.is_file():
        print("自测前置：生成样例哈希清单")
        import hash_samples as H
        L.write_json(hp, H.compute(spec))
    import hash_samples as H
    herrs = H.verify(spec, L.load_json(hp))
    if herrs:
        print("自测拒绝：样例哈希漂移", herrs)
        return 2
    src = L.source_identity_preflight()
    srv, base_url = _start_mock()
    env_base = {**__import__("os").environ, "EPRJ3_AI_TEMPERATURE": "0", "EPRJ3_AI_LOCAL_NO_KEY": "1",
                "PYTHONPATH": str(L.REPO / "src"), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    env_base.pop("EPRJ3_AI_PROVIDER", None)
    env_base.pop("EPRJ3_AI_API_KEY", None)
    results = []
    expectations = []
    try:
        # 1) ok 跨 M1-M4
        for t in [x for x in spec["tasks"] if x["counting"]]:
            fx = t["fixture"]
            rec, model = _mock_run(orig, base_url, "ok", fx, arch_dir, env_base)
            ev = rec["tmp_json"]
            sha = L.sha256_file(ev) if ev.is_file() else None
            resp_model = None
            if ev.is_file():
                rb = L.load_json(ev).get("response_body") or {}
                resp_model = rb.get("model") if isinstance(rb, dict) else None
            r = L.run_record(task_id=t["id"], vendor="mockvendor", model=model, channel="mock-loopback",
                             channel_type="mock_loopback", requested_at=L.utc_now_iso(), status=rec["status"],
                             reason=rec["reason"], mode="SELFTEST", static_check_pass=rec["static_check_pass"],
                             ai_call_pass=rec["ai_call_pass"], response_model=resp_model,
                             request_id=f"mock-{fx}", evidence_path=str(ev.relative_to(out_dir)) if ev.is_file() else None,
                             evidence_sha256=sha, exit_code=rec["exit"], tokens=150,
                             extra={"mock": True, "scenario": "ok"})
            r["canonical_vendor"] = "MOCK（不计入）"
            results.append(r)
            expectations.append({"name": f"ok_{t['id']}_pass", "ok": rec["status"] == "PASS" and rec["ai_call_pass"], "detail": rec["reason"]})
        # 2) 失败场景（good-board，静态期望 0）
        for scen, want_reason in FAIL_SCENARIOS.items():
            rec, model = _mock_run(orig, base_url, scen, "good-board", arch_dir, env_base)
            ev = rec["tmp_json"]
            sha = L.sha256_file(ev) if ev.is_file() else None
            r = L.run_record(task_id="M1", vendor="mockvendor", model=model, channel="mock-loopback",
                             channel_type="mock_loopback", requested_at=L.utc_now_iso(), status=rec["status"],
                             reason=rec["reason"], mode="SELFTEST", static_check_pass=rec["static_check_pass"],
                             ai_call_pass=rec["ai_call_pass"], response_model=None, request_id=None,
                             evidence_path=str(ev.relative_to(out_dir)) if ev.is_file() else None,
                             evidence_sha256=sha, exit_code=rec["exit"], extra={"mock": True, "scenario": scen})
            r["canonical_vendor"] = "MOCK（不计入）"
            results.append(r)
            # 全链路：产品 CLI 对空/错误响应自行降级（archive.error → ai_error_or_degraded），
            # 模型不匹配则透传 response_body → model_mismatch。关键保证：一律 FAIL，绝不假 PASS。
            ok = rec["status"] == "FAIL" and rec["ai_call_pass"] is False
            ok = ok and rec["reason"] in (want_reason, "ai_error_or_degraded", "no_archive")
            expectations.append({"name": f"fail_{scen}_not_pass", "ok": ok, "detail": {"reason": rec["reason"], "want": want_reason}})
    finally:
        srv.shutdown()
        srv.server_close()
    # 3) 能力锚点
    caps = capability_anchors(cap_dir)
    for c in caps:
        expectations.append({"name": f"anchor_{c['task_id']}", "ok": c["status"] == "PASS", "detail": c})
    # 4) 单元检查
    units = unit_checks()
    expectations.extend(units)
    # 5) 汇总
    all_ok = all(e["ok"] for e in expectations)
    passing = [r for r in results if r["status"] == "PASS"]
    summary = {
        "mode": "SELFTEST", "generated_at": L.utc_now_iso(), "run_id": run_id,
        "counted": False, "counts_toward_final": False,
        "version_binding_phase": spec["version_binding"]["phase"],
        "sample_set_fingerprint": L.load_json(hp)["sample_set_fingerprint"],
        "source_identity": src,
        "matrix_results": results, "capability_anchors": caps, "unit_checks": units,
        "expectations": expectations, "expectations_total": len(expectations),
        "expectations_passed": sum(1 for e in expectations if e["ok"]),
        "selftest_status": "PASS" if all_ok else "FAIL",
        "mock_pass_runs": len(passing),
        "note": "全部 mock/SELFTEST，永不计入实测；真实最终状态 NOT_RUN_FINAL_VERSION。空响应/错误模型/模型不匹配均判 FAIL。",
    }
    L.write_json(out_dir / "results.json", summary)
    L.write_json(out_dir / "manifest.json", L.build_manifest(out_dir))
    # 6) 证据校验器
    import validate_evidence as V
    verrs = V.validate_dir(out_dir)
    L.write_json(out_dir / "validation.json", {"errors": verrs, "ok": not verrs})
    print(f"=== model-matrix SELFTEST ===")
    print(f"expectations: {summary['expectations_passed']}/{summary['expectations_total']} passed")
    for e in expectations:
        if not e["ok"]:
            print(f"  [FAIL] {e['name']}: {e['detail']}")
    print(f"capability anchors: " + ", ".join(f"{c['task_id']}={c['status']}" for c in caps))
    print(f"evidence validation errors: {verrs}")
    print(f"selftest_status={summary['selftest_status']} counted=False")
    print(f"evidence: {out_dir}")
    return 0 if (all_ok and not verrs) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
