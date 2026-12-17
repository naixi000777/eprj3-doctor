#!/usr/bin/env python3
"""TS/Python 双端一致性对照编排器。

流程：esbuild bundle TS 入口 → node 运行 TS 端 → python 运行 RC3 端 → 逐用例对照 →
写出 docs/evidence/consistency-result.json / .md，并打印 PASS/FAIL 汇总。

用法：
  python tests/compare.py                 # 构建 + 双端运行 + 对照（最终证据）
  python tests/compare.py --label before  # 标记本轮（修正前基线）
  python tests/compare.py --skip-build    # 复用已构建的 CJS
退出码：0=全部一致，1=存在不一致。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

TESTS = Path(__file__).resolve().parent
LCEDA = TESTS.parent
REPO = LCEDA.parent.parent
SRC = REPO / "src"
EVIDENCE = LCEDA / "docs" / "evidence"
BUILD = TESTS / "build"
ENTRY = TESTS / "consistency_ts.ts"
OUT_CJS = BUILD / "consistency_ts.cjs"

FIELDS = {
    "material": ["overall", "reason", "correspondence", "valueMatch", "compareStatus"],
    "compare": ["status"],
    "norm": ["status", "compare"],
    "simple": ["status"],
}


def _run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", **kw)
    if p.returncode != 0:
        raise RuntimeError(f"命令失败 {cmd}\nstdout:{p.stdout}\nstderr:{p.stderr}")
    return p.stdout


def build_ts(node: str) -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    opts = {
        "entryPoints": [str(ENTRY)],
        "outfile": str(OUT_CJS),
        "bundle": True,
        "platform": "node",
        "format": "cjs",
        "target": "node18",
        "absWorkingDir": str(LCEDA),
        "logLevel": "warning",
    }
    js = "const es=require('esbuild');es.buildSync(" + json.dumps(opts) + ");console.log('esbuild ok');"
    _run([node, "-e", js], cwd=str(LCEDA))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="final")
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()

    node = shutil.which("node")
    if not node:
        print("找不到 node", file=sys.stderr)
        return 2
    if not args.skip_build:
        build_ts(node)

    ts_out = _run([node, str(OUT_CJS)], cwd=str(LCEDA))
    env = dict(os.environ, PYTHONPATH=str(SRC))
    py_out = _run([sys.executable, str(TESTS / "consistency_py.py")], env=env, cwd=str(LCEDA))
    ts = json.loads(ts_out)
    py = json.loads(py_out)
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "ts_output.json").write_text(ts_out, encoding="utf-8")
    (BUILD / "py_output.json").write_text(py_out, encoding="utf-8")

    ts_by = {c["id"]: c for c in ts["cases"]}
    py_by = {c["id"]: c for c in py["cases"]}
    cases_meta = json.loads((TESTS / "cases.json").read_text(encoding="utf-8"))

    rows, mismatches = [], []
    for meta in cases_meta:
        cid, kind = meta["id"], meta["kind"]
        t, p = ts_by.get(cid, {}), py_by.get(cid, {})
        keys = FIELDS[kind]
        diffs = {k: {"ts": t.get(k), "py": p.get(k)} for k in keys if t.get(k) != p.get(k)}
        match = not diffs
        rows.append({"id": cid, "kind": kind, "nominal": meta.get("nominal"), "note": meta.get("note"),
                     "ts": {k: t.get(k) for k in keys}, "py": {k: p.get(k) for k in keys},
                     "match": match, "diffs": diffs})
        if not match:
            mismatches.append({"id": cid, "kind": kind, "diffs": diffs})

    total = len(rows)
    consistent = sum(1 for r in rows if r["match"])
    all_ok = consistent == total

    esbuild_ver = json.loads((LCEDA / "node_modules" / "esbuild" / "package.json").read_text(encoding="utf-8"))["version"]
    snap = json.loads((REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json").read_text(encoding="utf-8"))
    fixes = json.loads((TESTS / "fixes.json").read_text(encoding="utf-8")) if (TESTS / "fixes.json").exists() else []
    before = json.loads((BUILD / "before-result.json").read_text(encoding="utf-8")) if (BUILD / "before-result.json").exists() else None

    # Record what was actually compared. The earlier hardcoded rc3 label made a
    # fresh run against a newer Python core look like the old frozen baseline.
    try:
        head_proc = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
        status_proc = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"], capture_output=True, text=True, check=True)
        repo_head = head_proc.stdout.strip()
        if status_proc.stdout.strip():
            repo_head += " (working tree dirty)"
    except (OSError, subprocess.CalledProcessError):
        repo_head = "unknown (not a git checkout)"
    repo_head = os.environ.get("EPRJ3_COMPARE_HEAD_LABEL", repo_head)
    result = {
        "schema": "eprj3-doctor.lceda-consistency/v1",
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "label": args.label,
        "repoHead": repo_head,
        "comparisonScope": "TypeScript extension src/doctor against the Python core src/eprj3_doctor at repoHead; nominal expectations in tests/cases.json are historical RC3 probes",
        "environment": {"node": _run([node, "--version"]).strip(), "python": sys.version.split()[0], "esbuild": esbuild_ver},
        "snapshotSha256": snap["snapshot_sha256"],
        "total": total, "consistent": consistent, "mismatchCount": len(mismatches),
        "allConsistent": all_ok,
        "fixes": fixes,
        "beforeSummary": ({"total": before["total"], "consistent": before["consistent"], "mismatchCount": before["mismatchCount"]} if before else None),
        "mismatches": mismatches,
        "cases": rows,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "consistency-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (BUILD / "history").mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (BUILD / "history" / f"{stamp}-{args.label}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # Markdown 报告
    md = []
    md.append("# TS / Python 双端一致性对照结果\n")
    md.append(f"- 生成时间：{result['generatedAt']}（轮次：{args.label}）")
    md.append(f"- 仓库 HEAD：{result['repoHead']}")
    env = result["environment"]
    md.append(f"- 环境：node {env['node']} / Python {env['python']} / esbuild {env['esbuild']}")
    md.append(f"- 物料快照内容哈希：`{result['snapshotSha256']}`")
    md.append(f"- **用例总数：{total}；一致：{consistent}；不一致：{len(mismatches)}；全部一致：{'是' if all_ok else '否'}**\n")
    if before:
        md.append(f"## 修正前基线（before）\n\n用例 {before['total']}，一致 {before['consistent']}，不一致 {before['mismatchCount']}。修正后本轮不一致 {len(mismatches)}。\n")
    if fixes:
        md.append("## TS 模块修正记录\n")
        for f in fixes:
            md.append(f"### {f['id']}：{f['title']}\n")
            md.append(f"- 文件：`{f['file']}`")
            md.append(f"- 差异：{f['divergence']}")
            md.append(f"- 修正：{f['fix']}")
            md.append(f"- 影响用例：{', '.join(f['cases'])}\n")
    md.append("## 逐用例对照\n")
    md.append("| 用例 | 类型 | 名义期望 | TS 判定 | Python 判定 | 一致 |")
    md.append("|---|---|---|---|---|---|")
    for r in rows:
        def fmt(d):
            if r["kind"] == "material":
                return f"{d.get('overall')}/{d.get('reason')} (vm={d.get('valueMatch')},cs={d.get('compareStatus')})"
            if r["kind"] == "norm":
                return f"{d.get('status')}" + (f"/{d.get('compare')}" if d.get('compare') else "")
            return str(d.get("status"))
        md.append(f"| {r['id']} | {r['kind']} | {r.get('nominal') or ''} | {fmt(r['ts'])} | {fmt(r['py'])} | {'✅' if r['match'] else '❌'} |")
    md.append("")
    if mismatches:
        md.append("## 不一致明细\n")
        for m in mismatches:
            md.append(f"- **{m['id']}**（{m['kind']}）：" + json.dumps(m["diffs"], ensure_ascii=False))
        md.append("")
    md.append("## 用例说明\n")
    for r in rows:
        if r.get("note"):
            md.append(f"- {r['id']}：{r['note']}")
    md.append("\n## 复现\n\n```powershell\n$env:PATH = $env:PATH -replace '\"',''\npython extensions/lceda/tests/compare.py\n```\n")
    (EVIDENCE / "consistency-result.md").write_text("\n".join(md), encoding="utf-8")

    print(f"[consistency] total={total} consistent={consistent} mismatch={len(mismatches)} allConsistent={all_ok}")
    for m in mismatches:
        print(f"  MISMATCH {m['id']}: {json.dumps(m['diffs'], ensure_ascii=False)}")
    print(f"evidence: {EVIDENCE / 'consistency-result.json'}")
    print(f"evidence: {EVIDENCE / 'consistency-result.md'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())