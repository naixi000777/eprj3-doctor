#!/usr/bin/env python3
"""版本指纹绑定：PRE-INTEGRATION 占位 → INTERIM（核心合入后验证）→ FINAL（项目负责人冻结指纹）。

    # 查看当前绑定与历史
    python scripts/competition/model-matrix/bind_version.py --show

    # 仅刷新 PRE-INTEGRATION 占位基线（不解锁 --live）
    python scripts/competition/model-matrix/bind_version.py --allow-preintegration

    # INTERIM 绑定（核心门禁批准后，以当前 post-core-merge 工作树源码指纹验证绑定路径可用；不解锁 --live）
    python scripts/competition/model-matrix/bind_version.py --interim \
        --fingerprint-file <LAB_DIR>/test-results/model-matrix/fingerprint-post-core-merge.json

    # FINAL 绑定（项目负责人冻结最终指纹后通知重绑；解锁 --live 的版本门禁）
    python scripts/competition/model-matrix/bind_version.py --final \
        --final-fingerprint <FROZEN_FP> [--final-commit <C>] [--final-src-tree <T>] [--approved-snapshot <S>]

门禁与纪律：
- 任何绑定前样例哈希须无漂移（hash_samples --verify）。
- INTERIM/FINAL 须核心门禁已批准（APPROVED / APPROVED_FOR_INTEGRATION 且 approved_snapshot/approved_fingerprint 非空）。
- 核心合入为工作树未提交变更：git HEAD:src 仍旧值，故 INTERIM 用工作树源码指纹（compute_fingerprint），不用 git HEAD:src。
- INTERIM 保持 rebind_required_before_live=true、final=null；只有 FINAL（项目负责人冻结指纹）才置 rebind_required_before_live=false。
- binding_history 记录 interim→final 轨迹。本轮禁止 commit/push/付费。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matrix_lib as L
import hash_samples as H


def _verify_samples(spec: dict) -> str:
    hp = L.MM_DIR / "sample_hashes.json"
    if not hp.is_file():
        raise SystemExit("拒绝：sample_hashes.json 不存在，先运行 hash_samples.py")
    errs = H.verify(spec, L.load_json(hp))
    if errs:
        print("拒绝：样例哈希漂移：")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)
    return L.load_json(hp)["sample_set_fingerprint"]


def _append_history(vb: dict, phase: str, fingerprint: str | None, note: str) -> None:
    hist = vb.setdefault("binding_history", [])
    hist.append({"phase": phase, "at": L.utc_now_iso(), "fingerprint": fingerprint, "note": note})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--allow-preintegration", action="store_true")
    ap.add_argument("--interim", action="store_true")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--fingerprint-file", help="compute_fingerprint.py 输出 JSON（INTERIM 用）")
    ap.add_argument("--final-fingerprint", help="项目负责人冻结的最终指纹（FINAL 用）")
    ap.add_argument("--final-commit")
    ap.add_argument("--final-src-tree")
    ap.add_argument("--approved-snapshot")
    args = ap.parse_args()

    spec = L.load_task_spec()
    vb = spec["version_binding"]
    if args.show:
        print(L.canonical_json(vb))
        return 0

    sample_fp = _verify_samples(spec)
    git = L.git_fingerprint()
    gate = L.core_gate_status()

    if args.allow_preintegration:
        vb["phase"] = "PRE-INTEGRATION"
        vb["baseline_commit"] = git["head_commit"] or vb["baseline_commit"]
        vb["baseline_src_tree"] = git["src_tree"] or vb["baseline_src_tree"]
        vb["core_gate_status_at_build"] = gate.get("status")
        vb["final_commit"] = None
        vb["final_src_tree"] = None
        vb["final_fingerprint"] = None
        vb["rebind_required_before_live"] = True
        _append_history(vb, "PRE-INTEGRATION", None, "占位基线刷新（live 仍锁定）")
        spec["version_binding"] = vb
        L.write_json(L.MM_DIR / "task_spec.json", spec)
        print(f"PRE-INTEGRATION 占位已刷新：baseline={vb['baseline_commit'][:12]}（live 仍锁定）")
        return 0

    if args.interim:
        if not L.gate_approved(gate):
            print(f"拒绝：核心门禁未批准（status={gate.get('status')}）。INTERIM 须门禁批准。")
            return 1
        if not args.fingerprint_file:
            print("拒绝：INTERIM 需 --fingerprint-file（compute_fingerprint.py 输出）")
            return 2
        fp = L.load_json(Path(args.fingerprint_file))
        prod = fp.get("product_source_fingerprint")
        if not prod:
            print("拒绝：fingerprint-file 缺 product_source_fingerprint")
            return 2
        interim_fp = L.sha256_bytes(L.canonical_json({
            "product_source_fingerprint": prod, "sample_set_fingerprint": sample_fp,
            "approved_snapshot": gate.get("approved_snapshot"), "label": fp.get("label", "POST-CORE-MERGE"),
        }).encode("utf-8"))
        vb["phase"] = "INTERIM-POST-CORE-MERGE"
        vb["core_gate_status_at_bind"] = gate.get("status")
        vb["interim"] = {
            "label": fp.get("label", "POST-CORE-MERGE"),
            "bound_at": L.utc_now_iso(),
            "git_head": fp.get("git_head"),
            "working_tree_product_source_fingerprint": prod,
            "working_tree_build_inputs_fingerprint": fp.get("build_inputs_fingerprint"),
            "working_tree_verification_samples_fingerprint": fp.get("verification_samples_fingerprint"),
            "sample_set_fingerprint": sample_fp,
            "interim_fingerprint": interim_fp,
            "approved_snapshot": gate.get("approved_snapshot"),
            "approved_fingerprint": gate.get("approved_fingerprint"),
            "fingerprint_file": args.fingerprint_file,
            "note": "核心合入后 interim 验证绑定路径可用；工作树未提交，git HEAD:src 仍旧值；非最终指纹，live 仍锁定。",
        }
        vb["final_commit"] = None
        vb["final_src_tree"] = None
        vb["final_fingerprint"] = None
        vb["rebind_required_before_live"] = True
        _append_history(vb, "INTERIM-POST-CORE-MERGE", interim_fp, "核心门禁批准，post-core-merge 工作树指纹 interim 绑定")
        spec["version_binding"] = vb
        L.write_json(L.MM_DIR / "task_spec.json", spec)
        print(f"INTERIM 绑定完成：interim_fingerprint={interim_fp}")
        print(f"  product_source_fingerprint={prod}")
        print(f"  phase=INTERIM-POST-CORE-MERGE rebind_required_before_live=True（final 仍 null，live 仍锁定）")
        return 0

    if args.final:
        if not L.gate_approved(gate):
            print(f"拒绝：核心门禁未批准（status={gate.get('status')}）。")
            return 1
        if not args.final_fingerprint:
            print("拒绝：FINAL 需 --final-fingerprint（项目负责人冻结的最终指纹）")
            return 2
        # 可选：读取最终指纹文件核对并记录 build_inputs/samples（未指定时尝试标准位置）
        ffile = args.fingerprint_file or str(L.LAB / "integration" / "fingerprint-final-candidate.json")
        final_meta = {}
        if Path(ffile).is_file():
            fp = L.load_json(Path(ffile))
            if fp.get("product_source_fingerprint") != args.final_fingerprint:
                print(f"拒绝：fingerprint-file 的 product_source_fingerprint 与 --final-fingerprint 不一致。")
                return 1
            final_meta = {
                "label": fp.get("label"),
                "working_tree_product_source_fingerprint": fp.get("product_source_fingerprint"),
                "working_tree_build_inputs_fingerprint": fp.get("build_inputs_fingerprint"),
                "working_tree_verification_samples_fingerprint": fp.get("verification_samples_fingerprint"),
                "git_head": fp.get("git_head"),
                "uncommitted_entries": fp.get("uncommitted_entries"),
                "counts": fp.get("counts"),
                "fingerprint_file": "<LAB_DIR>/integration/fingerprint-final-candidate.json",
            }
        vb["phase"] = "FINAL-CANDIDATE"
        vb["final_fingerprint"] = args.final_fingerprint
        vb["final_fingerprint_type"] = "product_source_fingerprint (working-tree, uncommitted)"
        vb["final_commit"] = args.final_commit or git["head_commit"]
        # 核心合入为未提交变更，git HEAD:src 仍旧值、不适用于最终工作树；仅在显式给出时记录 final_src_tree。
        vb["final_src_tree"] = args.final_src_tree
        vb["final_working_tree_note"] = (
            "最终统一源码位于工作树（未提交）；git HEAD 仍 0270307，HEAD:src 为旧基线 799e7b03 不适用；"
            "final_fingerprint 取 compute_fingerprint 的 product_source_fingerprint（工作树原始字节）。"
        )
        vb["final"] = final_meta
        vb["approved_snapshot"] = args.approved_snapshot or gate.get("approved_snapshot")
        vb["core_gate_status_at_bind"] = gate.get("status")
        vb["rebind_required_before_live"] = False
        vb["bound_at"] = L.utc_now_iso()
        vb["bound_by"] = "bind_version.py --final"
        _append_history(vb, "FINAL-CANDIDATE", args.final_fingerprint, "项目负责人冻结最终指纹，正式绑定（解锁 live 版本门禁）")
        spec["version_binding"] = vb
        L.write_json(L.MM_DIR / "task_spec.json", spec)
        print(f"FINAL 绑定完成：final_fingerprint={args.final_fingerprint}")
        print(f"  final_commit={vb['final_commit']} final_src_tree={vb['final_src_tree']}（未提交工作树，src_tree 不适用）")
        print("  rebind_required_before_live=False；--live 仍需预算授权与可用渠道；最终计数仍须下游事实核验。")
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
