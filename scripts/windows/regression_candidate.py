# -*- coding: utf-8 -*-
"""第二阶段：app.js full_sha256 十项适配 + v2 基线信任锚 GUI 回归（对统一候选包，真实 WebView2 DOM）。

覆盖十项：①v2新建规格携带full ②自动生成不丢full ③手动锁定不丢full ④草稿不污染正式规格
⑤取消编辑保持null ⑥外层校验无副作用 ⑦载入受信任规格不重写外锚 ⑧旧规格不静默升级
⑨真实迁移未决提示 ⑩HTML/JSON准确反映绑定状态。另含 v2 完整基线信任核验（匹配/替换阻断）。
运行：python scripts/windows/regression_candidate.py（EPRJ3_WIN_PKG 指向候选包）
"""
from __future__ import annotations
import json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acceptance_run as A          # noqa: E402
import regression_win2 as R2        # noqa: E402

REPO, PKG, DATA, CLI = A.REPO, A.PKG, A.DATA, A.CLI
EVID = A.EVID_ROOT / "regression-candidate-evidence"
SHOTS = EVID / "screenshots"
FIX = EVID / "fixtures"
RESULTS = []
PROJ = REPO / "tests" / "fixtures" / "typec-breath-led"


def rec(item, name, ok, detail="", evidence=None):
    RESULTS.append({"item": item, "name": name, "status": "PASS" if ok else "FAIL",
                    "detail": detail, "evidence": evidence or [], "at": time.strftime("%H:%M:%S")})
    print(f"  [{'✓' if ok else '✗'}] {item} {name} — {detail[:180]}", flush=True)


def spec_of(port):
    return json.loads(R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())"))


def cli(args):
    return subprocess.run([str(CLI)] + args, env=A.clean_env(), capture_output=True,
                          text=True, encoding="utf-8", cwd=str(PKG))


def main():
    EVID.mkdir(parents=True, exist_ok=True); SHOTS.mkdir(parents=True, exist_ok=True); FIX.mkdir(parents=True, exist_ok=True)
    A.SHOTS = SHOTS
    # v2 基线（合并核心 create_baseline 产 v2，含 full_semantic_sha256）
    bl = FIX / "baseline-v2.json"
    p = cli(["baseline", "create", str(PROJ), "-o", str(bl)])
    blj = json.loads(bl.read_text(encoding="utf-8"))
    full = blj.get("full_semantic_sha256"); legacy = blj.get("semantic_sha256")
    rec("setup", "v2基线含full_semantic_sha256", bool(full) and blj.get("schema_version", "").endswith("/v2"),
        f"schema={blj.get('schema_version')} full={str(full)[:16]} legacy={str(legacy)[:16]}")

    # ①②③ 新建/自动/手动锁定携带并保留 full
    proc, port = R2.launch([str(PROJ), "--baseline", str(bl), "--view", "studio"])
    time.sleep(2.5)
    R2.dom(port, "window.EPRJ3Studio.generateAll()"); time.sleep(2.5)
    s1 = spec_of(port)
    f1 = (s1 or {}).get("baseline", {}).get("full_sha256")
    rec("①②", "v2新建/自动生成规格携带full_sha256", f1 == full, f"spec.full={str(f1)[:16]} == baseline.full={str(full)[:16]}")
    R2.dom(port, "window.EPRJ3Studio.addLocks(['R1'],['position'])"); time.sleep(1.8)
    s2 = spec_of(port)
    f2 = (s2 or {}).get("baseline", {}).get("full_sha256")
    rec("③", "手动锁定后full_sha256不丢", f2 == full, f"full={str(f2)[:16]} tests={len(s2.get('tests', []))}")
    ev = A.shot("cand-01-new-spec-full.png", proc.pid)
    # ⑩ HTML/JSON 绑定状态（导出当前已应用规格 s2，含 full；与前端 btn-export 同源）
    s, exp = A.api(port, "POST", "/launch/api/report/export", {"spec": s2})
    html = Path(exp["path"]).read_text(encoding="utf-8")
    pay = R2.embedded(html)
    comp = json.loads(Path(exp["path"]).with_suffix(".json").read_text(encoding="utf-8"))
    ok10 = ("基线绑定与信任状态" in html and full in html and comp == pay
            and (pay.get("spec") or {}).get("baseline", {}).get("full_sha256") == full)
    rec("⑩", "HTML/JSON准确反映绑定状态(full可见+伴随一致)", ok10,
        f"绑定段={'基线绑定与信任状态' in html} full可见={full in html} 伴随==内嵌={comp == pay}", [ev, exp["path"]])
    A.exit_app(port, proc.pid)

    # ④⑤⑥ 草稿不污染 / 取消保持null / 外层校验无副作用（无规格工程）
    proc, port = R2.launch([str(PROJ), "--baseline", str(bl), "--view", "studio"])
    time.sleep(2.5)
    n0 = spec_of(port)
    R2.dom(port, "document.getElementById('btn-spec-json').click()"); time.sleep(0.5)
    n1 = spec_of(port)
    R2.dom(port, "document.querySelector('#modal-spec .modal-close').click()"); time.sleep(0.5)
    n2 = spec_of(port)
    R2.dom(port, "document.getElementById('btn-spec-validate').click()"); time.sleep(0.8)
    n3 = spec_of(port)
    rec("④⑤⑥", "草稿不污染/取消保持null/外层校验无副作用",
        n0 is None and n1 is None and n2 is None and n3 is None,
        f"spec initial/modal/cancel/validate={n0}/{n1}/{n2}/{n3}")
    A.exit_app(port, proc.pid)

    # ⑦ 载入受信任规格（外锚 full=c*64，不同于当前基线）→ addLocks 不得重写外锚
    trusted = FIX / "trusted-spec.json"
    trusted.write_text(json.dumps({"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "R1 位置", "assert": "position_unchanged", "target": {"designator": "R1"}, "tolerance_mm": 0.05}],
        "baseline": {"file": "baseline.json", "sha256": legacy, "full_sha256": "c" * 64}}, ensure_ascii=False), encoding="utf-8")
    proc, port = R2.launch([str(PROJ), "--baseline", str(bl), "--spec", str(trusted), "--view", "studio"])
    time.sleep(2.5)
    t0 = spec_of(port)
    R2.dom(port, "window.EPRJ3Studio.addLocks(['R2'],['position'])"); time.sleep(1.8)
    t1 = spec_of(port)
    rec("⑦", "载入受信任规格外锚不被当前基线重写",
        t0.get("baseline", {}).get("full_sha256") == "c" * 64 and t1.get("baseline", {}).get("full_sha256") == "c" * 64,
        f"before={str(t0.get('baseline', {}).get('full_sha256'))[:16]} after={str(t1.get('baseline', {}).get('full_sha256'))[:16]}（须保持 c*64）")
    A.exit_app(port, proc.pid)

    # ⑧ 旧规格（仅legacy锚，无full）→ addLocks 不静默注入full
    old = FIX / "old-spec.json"
    old.write_text(json.dumps({"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "R1 采购值锁定", "assert": "component_unchanged", "target": {"designator": "R1"}, "fields": ["value"]}],
        "baseline": {"file": "baseline.json", "sha256": legacy}}, ensure_ascii=False), encoding="utf-8")
    proc, port = R2.launch([str(PROJ), "--baseline", str(bl), "--spec", str(old), "--view", "studio"])
    time.sleep(2.5)
    o0 = spec_of(port)
    R2.dom(port, "window.EPRJ3Studio.addLocks(['R2'],['position'])"); time.sleep(1.8)
    o1 = spec_of(port)
    rec("⑧", "旧规格不静默升级为信任错误基线(不注入full)",
        "full_sha256" not in o0.get("baseline", {}) and "full_sha256" not in o1.get("baseline", {}),
        f"before_full={'full_sha256' in o0.get('baseline', {})} after_full={'full_sha256' in o1.get('baseline', {})}")
    # ⑨ 真实迁移未决提示（旧规格+v2基线采购锁定 → baseline_full_anchor_required）
    R2.dom(port, "document.getElementById('btn-run').click()"); time.sleep(2.5)
    rl = R2.dom(port, "document.getElementById('result-list').innerText")
    # 选中迁移未决测试 T001 → 检查详情面板中文 reason
    R2.dom(port, "const e=document.querySelector('[data-test=\"T001\"]'); if(e) e.click();"); time.sleep(0.8)
    insp = R2.dom(port, "document.getElementById('inspector').innerText")
    res = A.api(port, "GET", "/api/state")[1].get("results") or {}
    reasons = [r.get("reason") for r in res.get("results", [])]
    has_mig = "baseline_full_anchor_required" in reasons or "baseline_migration_required" in reasons
    rec("⑨", "真实迁移未决提示(reason+中文横幅/详情)", has_mig and ("迁移未决" in rl or "迁移未决" in insp),
        f"reasons={reasons}  result-list横幅={'迁移未决' in rl}  详情中文={'迁移未决' in insp}")
    ev = A.shot("cand-09-migration-pending.png", proc.pid)
    RESULTS[-1]["evidence"] = [ev]
    A.exit_app(port, proc.pid)

    # v2 完整基线信任核验：正确full→采购锁定可判；替换full→阻断(full_binding_sha256_mismatch)
    good = FIX / "good-full-spec.json"
    good.write_text(json.dumps({"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "R1 采购值锁定", "assert": "component_unchanged", "target": {"designator": "R1"}, "fields": ["value"]}],
        "baseline": {"file": "baseline.json", "sha256": legacy, "full_sha256": full}}, ensure_ascii=False), encoding="utf-8")
    p = cli(["test", str(PROJ), "--spec", str(good), "--baseline", str(bl), "--format", "json"])
    gj = json.loads(p.stdout)
    good_ok = gj.get("overall_status") in ("PASS", "FAIL") and not gj.get("baseline_trust_errors")
    rec("信任", "正确full锚→采购锁定可判定(非阻断)", good_ok, f"overall={gj.get('overall_status')} exit={p.returncode}")
    bad = FIX / "bad-full-spec.json"
    bad.write_text(json.dumps({"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "R1 采购值锁定", "assert": "component_unchanged", "target": {"designator": "R1"}, "fields": ["value"]}],
        "baseline": {"file": "baseline.json", "sha256": legacy, "full_sha256": "d" * 64}}, ensure_ascii=False), encoding="utf-8")
    p = cli(["test", str(PROJ), "--spec", str(bad), "--baseline", str(bl), "--format", "json"])
    bj = json.loads(p.stdout)
    bad_blocked = bj.get("overall_status") == "ERROR" and "full_binding_sha256_mismatch" in (bj.get("baseline_trust_errors") or [])
    rec("信任", "替换full锚→阻断(full_binding_sha256_mismatch)", bad_blocked,
        f"overall={bj.get('overall_status')} errors={bj.get('baseline_trust_errors')} exit={p.returncode}")

    out = {"results": RESULTS, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "note": "对统一候选包真实 WebView2 DOM 驱动；十项适配逐条证据 + v2 信任锚匹配/替换阻断。"}
    (EVID / "regression-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    print(f"\n== 候选适配回归: {len(RESULTS)} 项, FAIL {len(fails)} ==\n证据: {EVID}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
