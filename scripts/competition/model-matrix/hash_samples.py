#!/usr/bin/env python3
"""样例内容 SHA256 清单生成/校验（样例集合指纹）。

    python scripts/competition/model-matrix/hash_samples.py            # 生成 sample_hashes.json
    python scripts/competition/model-matrix/hash_samples.py --verify   # 校验现有清单与磁盘一致（漂移→非零退出）

口径：
- 计数任务 M1-M4：样例 = tests/fixtures/<fx>/project 下全部文件（递归、相对路径排序）逐文件 SHA256。
- 能力锚点 C1-C3：样例 = 基础 fixture project 文件 + 确定性派生配方（recipe）规范 JSON 的 SHA256。
  派生副本运行时生成于 lab，不作为静态文件入清单；配方哈希绑定派生过程，保证可复现。
- 每任务 sample_sha256 = SHA256(files_sha256 + recipe_sha256)；集合指纹 = SHA256(全部任务 sample_sha256 规范排序)。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matrix_lib as L


def hash_project(project_root: Path) -> tuple[list[dict], str]:
    files = []
    for p in sorted(project_root.rglob("*")):
        if p.is_file():
            rel = p.relative_to(project_root).as_posix()
            files.append({"path": rel, "sha256": L.sha256_file(p), "bytes": p.stat().st_size})
    lines = "".join(f"{f['path']}:{f['sha256']}\n" for f in files)
    return files, L.sha256_bytes(lines.encode("utf-8"))


def compute(spec: dict) -> dict:
    tasks = {}
    for t in spec["tasks"]:
        proj = L.REPO / t["project_root"]
        if not proj.is_dir():
            raise FileNotFoundError(f"样例工程缺失: {proj}")
        files, files_sha = hash_project(proj)
        recipe = t.get("recipe")
        recipe_sha = L.sha256_bytes(L.canonical_json(recipe).encode("utf-8")) if recipe else None
        sample_sha = L.sha256_bytes((files_sha + (recipe_sha or "")).encode("utf-8"))
        tasks[t["id"]] = {
            "fixture": t["fixture"], "project_root": t["project_root"],
            "tier": t["tier"], "counting": t["counting"],
            "files": files, "file_count": len(files), "files_sha256": files_sha,
            "recipe": recipe, "recipe_sha256": recipe_sha, "sample_sha256": sample_sha,
        }
    ordered = {k: tasks[k]["sample_sha256"] for k in sorted(tasks)}
    set_fp = L.sha256_bytes(L.canonical_json(ordered).encode("utf-8"))
    return {"algo": "sha256", "generated_at": L.utc_now_iso(),
            "spec_version": spec["spec_version"], "tasks": tasks,
            "sample_set_fingerprint": set_fp,
            "note": "样例集合指纹绑定全部固定输入与派生配方；最终版本重绑定时须与最终 commit/src tree 联合形成 final_fingerprint。"}


def verify(spec: dict, stored: dict) -> list[str]:
    fresh = compute(spec)
    errs: list[str] = []
    if fresh["sample_set_fingerprint"] != stored.get("sample_set_fingerprint"):
        errs.append(f"集合指纹漂移: stored={stored.get('sample_set_fingerprint')} fresh={fresh['sample_set_fingerprint']}")
    for tid, ft in fresh["tasks"].items():
        st = stored.get("tasks", {}).get(tid)
        if st is None:
            errs.append(f"缺少任务 {tid}")
            continue
        if ft["sample_sha256"] != st.get("sample_sha256"):
            errs.append(f"任务 {tid} sample_sha256 漂移")
        if ft["files_sha256"] != st.get("files_sha256"):
            errs.append(f"任务 {tid} 文件集漂移（新增/删除/内容变化）")
        if ft["recipe_sha256"] != st.get("recipe_sha256"):
            errs.append(f"任务 {tid} 派生配方漂移")
    for tid in stored.get("tasks", {}):
        if tid not in fresh["tasks"]:
            errs.append(f"清单含已移除任务 {tid}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    spec = L.load_task_spec()
    out = Path(args.out) if args.out else (L.MM_DIR / "sample_hashes.json")
    if args.verify:
        if not out.is_file():
            print(f"清单不存在: {out}")
            return 2
        stored = L.load_json(out)
        errs = verify(spec, stored)
        if errs:
            print("SAMPLE HASH DRIFT:")
            for e in errs:
                print("  -", e)
            return 1
        print(f"样例哈希校验 OK：{len(stored['tasks'])} 任务，集合指纹 {stored['sample_set_fingerprint'][:16]}…")
        return 0
    doc = compute(spec)
    L.write_json(out, doc)
    print(f"写入 {out}")
    print(f"任务数={len(doc['tasks'])} 样例集合指纹={doc['sample_set_fingerprint']}")
    for tid, t in doc["tasks"].items():
        print(f"  {tid} [{t['tier']}] files={t['file_count']} sample_sha256={t['sample_sha256'][:16]}…")
    return 0


if __name__ == "__main__":
    sys.exit(main())
