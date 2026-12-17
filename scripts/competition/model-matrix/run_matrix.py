#!/usr/bin/env python3
"""最终多模型兼容性矩阵 runner（适配复用既有 run_compat_matrix.py 判定逻辑）。

模式（默认 dry-run，绝不默认真实调用）：
    python scripts/competition/model-matrix/run_matrix.py                 # dry-run：计划/预算/凭证存在性/门禁，不调用模型
    python scripts/competition/model-matrix/run_matrix.py --selftest      # 离线 mock 全链路自测（标 SELFTEST/MOCK，永不计入）
    python scripts/competition/model-matrix/run_matrix.py --live --confirm-budget-cny <N> ...   # 真实调用（多重门禁；本轮禁止执行）

复用：import scripts/run_compat_matrix.py 的 classify_ai_call / expected_static_exit / run_one（不重写模型网关）。
证据只写本框架输出范围；绝不写 docs/ai-runs（正式归档晋升由项目负责人统筹原 runner 下游核验后进行）。
密钥：dry-run/selftest 仅按名做存在性检查；绝不读取/打印/复制值。版本：PYTHONPATH 钉住 <repo>/src + 源身份预检。
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import matrix_lib as L
import hash_samples as H


def resolve_base(v: dict) -> str | None:
    if v.get("base_env"):
        import os
        return os.environ.get(v["base_env"], v.get("base_default"))
    return v.get("base_default")


def vendor_schedulable(v: dict, task_fixture_loopback: bool = False) -> tuple[bool, str, str]:
    """返回 (schedulable, state, reason)。仅检查凭证存在性，不读取值。"""
    if v.get("status") != "ready":
        return False, "SKIP_PENDING_CHANNEL", v.get("pending_reason", "pending_channel_confirmation")
    base = resolve_base(v)
    key_env = v.get("key_env")
    loopback = L.is_loopback_base(base)
    if v.get("adapter") == "agy":
        return True, "PENDING", "cli_adapter_no_key"   # google 走本机 CLI，无需密钥
    if key_env and not L.credential_present(key_env):
        if loopback and v.get("loopback_no_key_allowed"):
            return True, "PENDING", "loopback_no_key"
        return False, "SKIP_NO_CREDENTIAL", f"credential_env_absent:{key_env}"
    return True, "PENDING", "credential_present" if key_env else "no_key_required"


def dry_run(args) -> int:
    spec = L.load_task_spec()
    vdoc = L.load_vendors()
    vidx = L.vendor_index(vdoc)
    # 样例哈希
    hp = L.MM_DIR / "sample_hashes.json"
    hash_status = "missing"
    hash_errs: list[str] = []
    if hp.is_file():
        hash_errs = H.verify(spec, L.load_json(hp))
        hash_status = "ok" if not hash_errs else "drift"
    # 门禁
    vb = spec["version_binding"]
    gate = L.core_gate_status()
    src = L.source_identity_preflight()
    git = L.git_fingerprint()
    # 任务
    counting = [t for t in spec["tasks"] if t["counting"]]
    task_ids = [t.strip() for t in args.tasks.split(",")] if args.tasks else [t["id"] for t in counting]
    sel_tasks = [t for t in spec["tasks"] if t["id"] in task_ids]
    n_counting = sum(1 for t in sel_tasks if t["counting"])
    # 厂商
    vids = [x.strip() for x in args.vendors.split(",")] if args.vendors else [v["id"] for v in vdoc["vendors"] if v["status"] == "ready"]
    budget = L.Budget(args.max_calls, args.per_vendor_cap, args.max_retries, args.budget_cny)
    rows = []
    schedulable = []
    for vid in vids:
        v = vidx.get(vid)
        if not v:
            rows.append({"vendor": vid, "state": "ERROR", "reason": "unknown_vendor"})
            continue
        ok, state, reason = vendor_schedulable(v)
        rows.append({"vendor": vid, "canonical_vendor": v["canonical_vendor"], "status": v["status"],
                     "default_model": v.get("default_model"), "channel_type": v.get("channel_type"),
                     "key_env": v.get("key_env"), "credential_present": L.credential_present(v.get("key_env")),
                     "base_env": v.get("base_env"), "schedulable": ok, "state": state, "reason": reason})
        if ok:
            schedulable.append(vid)
    plan = budget.plan(schedulable, n_counting or len(sel_tasks))
    live_blockers = []
    if vb["phase"] != "FINAL-CANDIDATE" or vb.get("rebind_required_before_live"):
        live_blockers.append("version_not_rebound_to_final")
    if not L.gate_approved(gate):
        live_blockers.append("core_gate_not_approved")
    if hash_status != "ok":
        live_blockers.append("sample_hashes_not_verified")
    if not src.get("ok"):
        live_blockers.append("source_identity_preflight_failed")
    if args.confirm_budget_cny is None:
        live_blockers.append("budget_not_authorized")
    pending = [v["id"] for v in vdoc["vendors"] if v["status"] == "pending_channel_confirmation"]
    out = {
        "mode": "DRYRUN", "generated_at": L.utc_now_iso(), "counted": False,
        "version_binding": vb, "git_fingerprint": git, "core_gate_status": gate.get("status"),
        "source_identity": src, "sample_hash_status": hash_status, "sample_hash_errors": hash_errs,
        "sample_set_fingerprint": (L.load_json(hp).get("sample_set_fingerprint") if hp.is_file() else None),
        "selected_tasks": [t["id"] for t in sel_tasks], "counting_tasks": n_counting,
        "vendor_rows": rows, "budget_plan": plan,
        "live_blockers": live_blockers, "live_allowed": not live_blockers,
        "pending_channel_vendors": pending,
        "note": "dry-run 不发起任何模型调用；凭证仅存在性检查。历史 RC2/RC3 不计入最终。",
    }
    run_id = "dryrun-" + L.utc_now_iso().replace(":", "").replace("-", "")[:15]
    out_dir = Path(args.out) if args.out else (L.DEFAULT_OUT_ROOT / run_id)
    L.write_json(out_dir / "plan.json", out)
    # 控制台
    print(f"=== model-matrix DRY-RUN（不调用模型）===")
    print(f"phase={vb['phase']} gate={gate.get('status')} sample_hashes={hash_status} source_ok={src.get('ok')}")
    print(f"sample_set_fingerprint={out['sample_set_fingerprint']}")
    print(f"selected_tasks={out['selected_tasks']} counting={n_counting}")
    for r in rows:
        print(f"  [{r['state']}] {r['vendor']} ({r.get('canonical_vendor')}) model={r.get('default_model')} "
              f"cred={'present' if r.get('credential_present') else 'absent'} sched={r.get('schedulable')} {r.get('reason')}")
    print(f"budget: groups={plan['groups']} nominal={plan['planned_calls_nominal']} worst={plan['planned_calls_worst_case']} "
          f"max_calls={plan['max_calls']} within_total={plan['within_total_cap']} within_per_vendor={plan['within_per_vendor_cap']}")
    print(f"live_allowed={out['live_allowed']} blockers={live_blockers}")
    print(f"pending_channel_vendors={pending}")
    print(f"plan saved: {out_dir / 'plan.json'}")
    return 0


def live_run(args) -> int:
    """真实调用（多重门禁）。本轮禁止执行；实现备妥待最终版本+授权后使用。"""
    spec = L.load_task_spec()
    vdoc = L.load_vendors()
    vidx = L.vendor_index(vdoc)
    vb = spec["version_binding"]
    gate = L.core_gate_status()
    blockers = []
    if vb["phase"] != "FINAL-CANDIDATE" or vb.get("rebind_required_before_live") or not vb.get("final_commit"):
        blockers.append("version_not_rebound_to_final")
    if not L.gate_approved(gate):
        blockers.append("core_gate_not_approved")
    if args.confirm_budget_cny is None:
        blockers.append("budget_not_authorized(--confirm-budget-cny)")
    hp = L.MM_DIR / "sample_hashes.json"
    if not hp.is_file() or H.verify(spec, L.load_json(hp)):
        blockers.append("sample_hashes_not_verified")
    src = L.source_identity_preflight()
    if not src.get("ok"):
        blockers.append("source_identity_preflight_failed")
    if blockers:
        print("LIVE 拒绝执行，门禁未满足：")
        for b in blockers:
            print("  -", b)
        return 3
    import os
    orig = L.orig_runner()
    budget = L.Budget(args.max_calls, args.per_vendor_cap, args.max_retries, args.confirm_budget_cny)
    counting = [t for t in spec["tasks"] if t["counting"]]
    task_ids = [t.strip() for t in args.tasks.split(",")] if args.tasks else [t["id"] for t in counting]
    sel = [t for t in counting if t["id"] in task_ids]
    vids = [x.strip() for x in args.vendors.split(",")] if args.vendors else [v["id"] for v in vdoc["vendors"] if v["status"] == "ready"]
    run_id = "live-" + L.utc_now_iso().replace(":", "").replace("-", "")[:15]
    out_dir = Path(args.out) if args.out else (L.DEFAULT_OUT_ROOT / run_id)
    arch_dir = out_dir / "archives"
    arch_dir.mkdir(parents=True, exist_ok=True)
    env_base = {**os.environ, "EPRJ3_AI_TEMPERATURE": "0",
                "PYTHONPATH": str(L.REPO / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""),
                "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    env_base.pop("EPRJ3_AI_PROVIDER", None)
    results = []
    for vid in vids:
        v = vidx.get(vid)
        if not v:
            continue
        ok, state, reason = vendor_schedulable(v)
        if not ok:
            results.append(L.run_record(task_id="*", vendor=vid, model=v.get("default_model") or "?",
                                        channel=v.get("channel") or "?", channel_type=v.get("channel_type") or "?",
                                        requested_at=L.utc_now_iso(), status=state, reason=reason, mode="LIVE",
                                        static_check_pass=None, ai_call_pass=None, response_model=None,
                                        request_id=None, evidence_path=None, evidence_sha256=None))
            continue
        models = [v["default_model"]] + (v.get("extra_models", []) if args.include_extra_models else [])
        base = resolve_base(v)
        loopback = L.is_loopback_base(base)
        key_env = v.get("key_env")
        # 真实调用路径：密钥值仅在此处进入子进程 env（与既有 runner 一致），绝不日志/落盘。
        key = os.environ.get(key_env) if key_env else None
        if not key and loopback and v.get("loopback_no_key_allowed"):
            key = ""
            env_base["EPRJ3_AI_LOCAL_NO_KEY"] = "1"
        for model in models:
            for t in sel:
                fx = t["fixture"]
                retry = 0
                while True:
                    can, why = budget.can_call(vid)
                    if not can:
                        results.append(L.run_record(task_id=t["id"], vendor=vid, model=model,
                                                    channel=v.get("channel") or "?", channel_type=v.get("channel_type") or "?",
                                                    requested_at=L.utc_now_iso(), status="BLOCKED_BUDGET", reason=why, mode="LIVE",
                                                    static_check_pass=None, ai_call_pass=None, response_model=None,
                                                    request_id=None, evidence_path=None, evidence_sha256=None, retry_count=retry))
                        break
                    budget.record_call(vid)
                    vv = {"model": model, "base": base, "key_env": key_env, "channel": v.get("channel")}
                    rec = orig.run_one(vid, vv, fx, env_base, key, arch_dir)
                    tmp = rec["tmp_json"]
                    ev_sha = L.sha256_file(tmp) if tmp.is_file() else None
                    resp_model = None
                    rid = None
                    tokens = None
                    if tmp.is_file():
                        d = L.load_json(tmp)
                        rb = d.get("response_body") or {}
                        if isinstance(rb, str):
                            import json
                            try:
                                rb = json.loads(rb)
                            except ValueError:
                                rb = {}
                        resp_model = rb.get("model") if isinstance(rb, dict) else None
                        rid = d.get("request_id") or (rb.get("id") if isinstance(rb, dict) else None)
                        usage = (rb.get("usage") or {}) if isinstance(rb, dict) else {}
                        tokens = usage.get("total_tokens")
                    status = rec["status"]
                    reason = rec["reason"]
                    # 重试：仅瞬时失败且未超预算
                    if status == "FAIL" and reason in L.RETRYABLE_REASONS and retry < budget.max_retries:
                        retry += 1
                        continue
                    results.append(L.run_record(task_id=t["id"], vendor=vid, model=model,
                                                channel=v.get("channel") or "?", channel_type=v.get("channel_type") or "?",
                                                requested_at=L.utc_now_iso(), status=status, reason=reason, mode="LIVE",
                                                static_check_pass=rec["static_check_pass"], ai_call_pass=rec["ai_call_pass"],
                                                response_model=resp_model, request_id=rid,
                                                evidence_path=str(tmp.relative_to(out_dir)) if tmp.is_file() else None,
                                                evidence_sha256=ev_sha, retry_count=retry, tokens=tokens, exit_code=rec["exit"]))
                    break
    # 汇总 + 去重（仅 PASS 计入；最终计数仍须下游事实核验，runner 不自动翻 STATUS）
    passing = [r for r in results if r["status"] == "PASS"]
    for r in results:
        r["canonical_vendor"] = L.canonical_vendor(r["vendor"], vdoc)
    dedup = L.dedup_vendor_count(passing, vdoc)
    summary = {
        "mode": "LIVE", "generated_at": L.utc_now_iso(), "run_id": run_id,
        "version_binding": vb, "sample_set_fingerprint": L.load_json(hp)["sample_set_fingerprint"],
        "results": results, "provisional_vendor_coverage": dedup,
        "provisional_vendors": len(dedup), "provisional_pass_runs": len(passing),
        "budget_used": {"calls": budget.calls_used, "per_vendor": budget.per_vendor_used, "budget_cny": budget.budget_cny},
        "downstream_required": "正式计数须把 PASS 归档经项目负责人统筹晋升 docs/ai-runs 并通过 validate_ai_runs.py + build_compat_manifest.py 下游核验；runner 不自动翻 STATUS.json。",
        "final_status_unchanged": "NOT_RUN_FINAL_VERSION",
    }
    L.write_json(out_dir / "results.json", summary)
    L.write_json(out_dir / "manifest.json", L.build_manifest(out_dir))
    print(f"LIVE 完成（ provisional ）：vendors={len(dedup)} pass_runs={len(passing)} calls={budget.calls_used}")
    print(f"证据：{out_dir}（正式计数待下游核验，STATUS 仍 NOT_RUN_FINAL_VERSION）")
    return 0 if not any(r["status"] in ("FAIL", "ERROR") for r in results) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true", help="离线 mock 全链路自测（永不计入）")
    ap.add_argument("--live", action="store_true", help="真实调用（多重门禁；本轮禁止）")
    ap.add_argument("--vendors", default=None)
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--include-extra-models", action="store_true")
    ap.add_argument("--max-calls", type=int, default=40)
    ap.add_argument("--per-vendor-cap", type=int, default=12)
    ap.add_argument("--max-retries", type=int, default=2)
    ap.add_argument("--budget-cny", type=float, default=None)
    ap.add_argument("--confirm-budget-cny", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.selftest:
        import selftest
        return selftest.run(args)
    if args.live:
        return live_run(args)
    return dry_run(args)


if __name__ == "__main__":
    sys.exit(main())
