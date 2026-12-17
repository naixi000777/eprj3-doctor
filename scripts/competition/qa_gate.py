# -*- coding: utf-8 -*-
"""质量门编排：阶段裁决 / 分组调度 / JSON 报告 / 控制台汇总 / 退出码。

不在模块加载期 import scripts/competition/model-matrix/（整合协调决定）；
模型矩阵由其归属 Agent 独立运行，本门不触发任何付费模型调用。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .qa_common import (
    BOUNDARIES, CANDIDATE_ID, Check, GROUPS, QaContext, REQUIRED_FINAL_CANDIDATE,
    REQUIRED_PRE_INTEGRATION, aggregate_group_status, capture_environment,
    compute_verdict, now_iso, product_fingerprint, read_json, run_check,
    sha256_file, status_counts,
)
from . import qa_artifacts, qa_compat, qa_docs, qa_install, qa_integration, qa_source

SCHEMA_VERSION = "eprj3-doctor.competition-qa/v1"


def parse_groups(text: str) -> list[str]:
    if text.strip().lower() == "all":
        return list(GROUPS)
    out = []
    for tok in text.split(","):
        tok = tok.strip().lower()
        if not tok:
            continue
        if tok not in GROUPS:
            raise ValueError(f"未知分组 {tok!r}；可选: {','.join(GROUPS)} 或 all")
        if tok not in out:
            out.append(tok)
    if not out:
        raise ValueError("--groups 为空")
    return out


def load_core_gate(lab: Path) -> dict:
    p = lab / "integration" / "CORE_GATE.json"
    if not p.is_file():
        return {"status": "MISSING", "note": f"{p} 不存在；按门禁关闭处理（fail-safe）"}
    try:
        return read_json(p)
    except (json.JSONDecodeError, OSError) as exc:
        return {"status": "UNREADABLE", "note": str(exc)}


def gate_approved(gate: dict) -> bool:  # noqa: F811 — 兼容入口，实现见 qa_common
    from .qa_common import gate_approved as _ga
    return _ga(gate)


def _dispatch(ctx: QaContext, group: str) -> list[Check]:
    if group == "offline":
        checks = qa_source.run(ctx)
        checks.extend(qa_install.run(ctx))
        checks.extend(qa_compat.run(ctx))
        if ctx.phase == "final-candidate" and gate_approved(ctx.core_gate):
            def merge_check():
                import hashlib
                gate = ctx.core_gate
                problems = []
                notes = []
                patch = Path(gate.get("approved_snapshot", ""))
                if patch.is_file():
                    h = sha256_file(patch)
                    if h != (gate.get("approved_patch_sha256") or "").lower():
                        problems.append(f"批准补丁 SHA256 不一致: {h}")
                    else:
                        notes.append("批准补丁 SHA256 独立重算一致")
                else:
                    problems.append(f"批准补丁文件不可读: {patch}")
                try:
                    manifest = read_json(gate["external_manifest"])
                    core = [f for f in manifest["files"]
                            if f["path"].startswith(("src/", "tests/"))
                            and f["path"] != "src/eprj3_doctor/studio.py"]
                    mismatch, missing = [], []
                    for f in core:
                        p = ctx.repo / f["path"]
                        if not p.is_file():
                            missing.append(f["path"])
                            continue
                        raw = sha256_file(p)
                        lf = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                        if f.get("sha256_delivered_lf") not in (raw, lf):
                            mismatch.append(f["path"])
                    if missing:
                        problems.append(f"批准核心文件缺失: {missing}")
                    if mismatch:
                        problems.append(f"批准核心文件哈希不一致: {mismatch}")
                    if not missing and not mismatch:
                        notes.append(f"批准核心 src/tests {len(core)} 文件哈希逐项一致（LF 口径）")
                except (OSError, KeyError, json.JSONDecodeError) as exc:
                    problems.append(f"外部 MANIFEST 不可读: {exc}")
                try:
                    rep = read_json(ctx.lab / "integration" / "core-merge-report.json")
                    studio = ctx.repo / "src" / "eprj3_doctor" / "studio.py"
                    raw = sha256_file(studio)
                    lf = hashlib.sha256(studio.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                    exp = rep.get("studio_merged_sha256")
                    if exp in (raw, lf) and rep.get("studio_merged_matches_gpt_preview"):
                        notes.append("studio.py 三方合并结果与独立预演字节级一致")
                    else:
                        problems.append("studio.py 合并结果与独立预演不一致")
                except (OSError, json.JSONDecodeError) as exc:
                    problems.append(f"合并报告不可读: {exc}")
                return Check("A6", "", "FAIL" if problems else "PASS",
                             "; ".join(problems) if problems else "；".join(notes),
                             reproduce=f"Get-FileHash {patch} -Algorithm SHA256")
            run_check(ctx, checks, "A6", "核心合入身份核验（补丁哈希+批准清单+合并预演）", merge_check)
        return checks
    if group == "integration":
        return qa_integration.run(ctx)
    if group == "windows":
        return qa_artifacts.run_windows(ctx)
    if group == "extension":
        return qa_artifacts.run_extension(ctx)
    if group == "real":
        return qa_artifacts.run_real(ctx)
    if group == "documentation":
        return qa_docs.run(ctx)
    if group == "release-artifacts":
        return qa_artifacts.run_release(ctx)
    raise ValueError(group)


def _blocked_report(ctx: QaContext, selected: list[str], reason: str) -> dict:
    group_results = {}
    for g in selected:
        c = Check(f"{g.upper()}-GATE", f"{g} 组（阶段门禁）", "BLOCKED", reason)
        c.started_at = c.ended_at = now_iso()
        group_results[g] = {"status": "BLOCKED", "required": g in REQUIRED_FINAL_CANDIDATE,
                            "counts": status_counts([c]), "checks": [c.to_dict()],
                            "started_at": c.started_at, "ended_at": c.ended_at}
    overall, code, notes = "BLOCKED", 2, [reason]
    return _assemble(ctx, group_results, overall, code, notes)


def _assemble(ctx: QaContext, group_results: dict, overall: str, code: int, notes: list[str]) -> dict:
    all_checks = [c for g in group_results.values() for c in g["checks"]]
    by_status = {s: sum(1 for c in all_checks if c["status"] == s)
                 for s in ("PASS", "FAIL", "SKIP", "NOT_RUN", "INCONCLUSIVE", "BLOCKED")}
    boundaries = list(BOUNDARIES)
    if ctx.phase == "final-candidate" and gate_approved(ctx.core_gate):
        boundaries[2] = ("核心可靠性门禁已开（APPROVED_FOR_INTEGRATION）：real 组已用批准核心实际执行"
                         "可信度反例与 REAL 冻结交付回归，并与独立技术复验证据逐项核对。")
    return {
        "schema_version": SCHEMA_VERSION,
        "candidate_id": CANDIDATE_ID,
        "phase": ctx.phase,
        "run_id": ctx.run_id,
        "started_at": ctx.facts.get("started_at"),
        "ended_at": now_iso(),
        "repo": str(ctx.repo),
        "lab_dir": str(ctx.lab),
        "core_gate": ctx.core_gate,
        "environment": capture_environment(ctx),
        "groups": group_results,
        "summary": {
            "total_checks": len(all_checks),
            "by_status": by_status,
            "fail_ids": [c["id"] for c in all_checks if c["status"] == "FAIL"],
            "blocked_ids": [c["id"] for c in all_checks if c["status"] == "BLOCKED"],
            "not_run_ids": [c["id"] for c in all_checks if c["status"] == "NOT_RUN"],
            "inconclusive_ids": [c["id"] for c in all_checks if c["status"] == "INCONCLUSIVE"],
            "skip_ids": [c["id"] for c in all_checks if c["status"] == "SKIP"],
        },
        "verdict": {"overall": overall, "exit_code": code, "notes": notes},
        "boundaries": boundaries,
        "facts": {k: v for k, v in ctx.facts.items()
                  if k in ("product_source_fingerprint", "build_inputs_fingerprint",
                           "verification_samples_fingerprint", "wheel_name", "wheel_sha256",
                           "node_version", "validator_script", "venv_import_path")},
        "reproduce": {
            "command": f"python scripts/verify_competition_release.py --phase {ctx.phase} "
                       f"--groups {','.join(group_results)} --lab-dir {ctx.lab}",
            "evidence_dir": str(ctx.evidence_dir),
            "work_dir": str(ctx.work_dir),
        },
    }


def run_gate(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="verify_competition_release.py",
        description="Project FINAL 竞赛发行统一质量门（PRE-INTEGRATION / FINAL-CANDIDATE）")
    ap.add_argument("--phase", choices=("pre-integration", "final-candidate"), default="pre-integration")
    ap.add_argument("--groups", default="all", help="逗号分隔: offline,integration,windows,extension,real,documentation,release-artifacts 或 all")
    ap.add_argument("--json", dest="json_path", default=None, help="机器可读 JSON 输出路径（默认 lab/test-results/qa/qa-<phase>-<runid>.json）")
    ap.add_argument("--lab-dir", default=None,
                    help="整合实验目录（默认：env EPRJ3_LAB_DIR，否则仓库父目录推导 final-integration-lab；不随仓库分发）")
    ap.add_argument("--repo", default=None, help="整合工作树（默认：入口脚本所在仓库）")
    args = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass

    repo = Path(args.repo).resolve() if args.repo else Path(__file__).resolve().parents[2]
    if args.lab_dir:
        lab = Path(args.lab_dir).resolve()
    elif os.environ.get("EPRJ3_LAB_DIR"):
        lab = Path(os.environ["EPRJ3_LAB_DIR"]).resolve()
    else:
        lab = (repo.parent / "final-integration-lab").resolve()
    if not (repo / "pyproject.toml").is_file():
        print(f"[qa] 仓库无效（缺 pyproject.toml）: {repo}", flush=True)
        return 3
    try:
        selected = parse_groups(args.groups)
    except ValueError as exc:
        print(f"[qa] {exc}", flush=True)
        return 3

    run_id = now_iso().replace(":", "").replace("-", "")[:15]
    evidence_dir = lab / "test-results" / "qa" / f"evidence-{run_id}"
    work_dir = lab / "test-results" / "qa" / f"work-{run_id}"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    core_gate = load_core_gate(lab)
    ctx = QaContext(repo=repo, lab=lab, phase=args.phase, run_id=run_id,
                    evidence_dir=evidence_dir, work_dir=work_dir, core_gate=core_gate)
    ctx.facts["started_at"] = now_iso()

    print(f"EPRJ3-DOCTOR COMPETITION RELEASE QUALITY GATE", flush=True)
    print(f"phase={args.phase} candidate={CANDIDATE_ID} repo={repo}", flush=True)
    print(f"core_gate.status={core_gate.get('status')} groups={','.join(selected)}", flush=True)
    print(f"evidence={evidence_dir}\n", flush=True)

    if args.phase == "final-candidate" and not gate_approved(core_gate):
        reason = (f"FINAL-CANDIDATE 拒绝裁决：核心门禁 status={core_gate.get('status')}，"
                  "需用户转交独立验收通过结论（APPROVED + approved_snapshot/approved_fingerprint）且实际合入后方可裁决")
        print(f"[BLOCKED] {reason}", flush=True)
        report = _blocked_report(ctx, selected, reason)
        json_path = Path(args.json_path) if args.json_path else lab / "test-results" / "qa" / f"qa-{args.phase}-{run_id}.json"
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nJSON: {json_path}\nVERDICT: BLOCKED  EXIT: 2", flush=True)
        return 2

    required = REQUIRED_PRE_INTEGRATION if args.phase == "pre-integration" else REQUIRED_FINAL_CANDIDATE
    group_results: dict = {}
    for g in selected:
        print(f"== GROUP {g} {'(required)' if g in required else '(optional)'} ==", flush=True)
        started = now_iso()
        checks = _dispatch(ctx, g)
        ended = now_iso()
        group_results[g] = {
            "status": aggregate_group_status(checks),
            "required": g in required,
            "counts": status_counts(checks),
            "checks": [c.to_dict() for c in checks],
            "started_at": started, "ended_at": ended,
        }
        print(f"== GROUP {g} → {group_results[g]['status']} {group_results[g]['counts']}\n", flush=True)

    overall, code, notes = compute_verdict(args.phase, group_results, set(selected) == set(GROUPS))
    report = _assemble(ctx, group_results, overall, code, notes)
    json_path = Path(args.json_path) if args.json_path else lab / "test-results" / "qa" / f"qa-{args.phase}-{run_id}.json"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("===== SUMMARY =====", flush=True)
    for g, r in group_results.items():
        cnt = r["counts"]
        line = " ".join(f"{k}={v}" for k, v in cnt.items() if v)
        print(f"  {g:<20} {r['status']:<13} {'REQ' if r['required'] else 'opt'}  {line}", flush=True)
    s = report["summary"]
    print(f"  total={s['total_checks']} by_status={s['by_status']}", flush=True)
    fails = [c for g in group_results.values() for c in g["checks"] if c["status"] == "FAIL"]
    if fails:
        print("\n----- FAIL 详情 -----", flush=True)
        for c in fails:
            print(f"[FAIL] {c['id']} {c['name']}\n  {c['detail']}", flush=True)
            if c["evidence"]:
                print(f"  证据: {', '.join(c['evidence'])}", flush=True)
            if c["reproduce"]:
                print(f"  复现: {c['reproduce']}", flush=True)
    gaps = [c for g in group_results.values() for c in g["checks"]
            if c["status"] in ("BLOCKED", "NOT_RUN", "INCONCLUSIVE", "SKIP")]
    if gaps:
        print("\n----- BLOCKED / NOT_RUN / INCONCLUSIVE / SKIP -----", flush=True)
        for c in gaps:
            print(f"[{c['status']}] {c['id']} {c['name']} — {c['detail'][:160]}", flush=True)
    print("\n----- 环境边界 -----", flush=True)
    for b in report["boundaries"]:
        print(f"  - {b}", flush=True)
    for n in notes:
        print(f"  note: {n}", flush=True)
    print(f"\nJSON: {json_path}", flush=True)
    print(f"VERDICT: {overall}  EXIT: {code}", flush=True)
    return code