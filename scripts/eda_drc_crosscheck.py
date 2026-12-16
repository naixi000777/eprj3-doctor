#!/usr/bin/env python3
"""官方 DRC × 离线 E006 对象级交叉验证（评审 §3.3/§3.4 双参考策略的客户端参照侧）。

    python scripts/eda_drc_crosscheck.py <工程目录> --out docs/drc-crosscheck/<name>

流程：副本 headless 打开 → 官方 pcb_Drc.checkDetailed 真实检查 → 违规 obj1/obj2 映射到
离线 E006 的 pair_ids → 支持范围内 TP/FP/FN → 归档原始结果与对照表。
state=incomplete 或 failedItems>0 → INCONCLUSIVE，绝不把空列表当通过。
需要本机嘉立创EDA专业版客户端；无客户端时退出码 2 并说明。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402

SCRIPT = REPO / "scripts" / "eda" / "drc-check.js"


def find_violations(node, depth=0):
    if depth > 6:
        return None
    if isinstance(node, list):
        cand = [x for x in node if isinstance(x, dict) and "obj1" in x and "obj2" in x]
        if cand:
            return cand
        for x in node:
            r = find_violations(x, depth + 1)
            if r is not None:
                return r
    elif isinstance(node, dict):
        for v in node.values():
            r = find_violations(v, depth + 1)
            if r is not None:
                return r
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    exe = shutil.which("lceda-pro") or shutil.which("easyeda-pro")
    if not exe:
        print("SKIP: 本机无嘉立创EDA客户端")
        return 2
    src = Path(args.project).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="drc-xcheck-"))
    work = tmp / "project"
    shutil.copytree(src, work)
    index = sorted(work.glob("*.eprj3"))[0]

    def cli(a, t=180):
        return subprocess.run([exe, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=t, check=False)

    opened = cli(["open", "--path", str(index), "--headless", "true"], 120)
    payload = json.loads(opened.stdout or "{}")
    sid = payload.get("session") or payload.get("sessionId") or payload.get("id")
    for wrapper in ("value", "data"):
        if not sid and isinstance(payload.get(wrapper), dict):
            sid = payload[wrapper].get("session") or payload[wrapper].get("sessionId") or payload[wrapper].get("id")
    if not sid:
        print(f"FAIL open: {(opened.stdout or opened.stderr)[:200]}")
        return 1
    try:
        inv = cli(["invoke", "--session", sid, "--code-file", str(SCRIPT)], 240)
        raw = json.loads(inv.stdout or "{}")
        if isinstance(raw, dict) and "value" in raw:
            raw = raw["value"]
    finally:
        cli(["session", "close", "--session", sid, "--destroy", "true"], 60)
    (out / "drc-raw.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    result = raw.get("result") or {}
    state = result.get("state")
    failed_items = result.get("failedItems", 0)
    violations = find_violations(result) or []
    ir = parse_eprj3_project(src).to_dict()
    report = run_rules(ir)
    track_ids = {t["id"] for t in ir["pcb"]["tracks"]}
    ours = {tuple(sorted(f["extra"]["pair_ids"])) for f in report["findings"] if f["rule_id"] == "E006" and f.get("extra", {}).get("pair_ids")}
    drc_all = {tuple(sorted((v["obj1"], v["obj2"]))) for v in violations}
    drc_scope = {p for p in drc_all if p[0] in track_ids and p[1] in track_ids}
    tp = ours & drc_scope
    fp = ours - drc_scope
    fn = drc_scope - ours
    inconclusive = state == "incomplete" or (failed_items or 0) > 0
    verdict = "INCONCLUSIVE" if inconclusive else ("PASS" if not fp and not fn else "DIFF")
    summary = {
        "schema_version": "eprj3-doctor.drc-crosscheck/v1",
        "project": str(src),
        "client_state": state,
        "failed_items": failed_items,
        "drc_violations_total": len(drc_all),
        "drc_in_supported_scope": len(drc_scope),
        "offline_e006_pairs": len(ours),
        "TP": len(tp),
        "FP": len(fp),
        "FN": len(fn),
        "fp_pairs": sorted(fp),
        "fn_pairs": sorted(fn),
        "verdict": verdict,
        "note": "支持范围=双方均为 IR 内 LINE 走线；范围外官方违规不计 FN（显式披露覆盖边界）",
    }
    (out / "crosscheck.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if verdict in ("PASS", "DIFF") else 1


if __name__ == "__main__":
    raise SystemExit(main())
