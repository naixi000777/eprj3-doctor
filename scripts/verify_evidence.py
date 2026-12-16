#!/usr/bin/env python3
"""归档证据完整性校验：sha256 清单生成与核对（RC2 P0-2 扩展受管范围）。

    python scripts/verify_evidence.py --write   # 生成 evidence/checksums.sha256
    python scripts/verify_evidence.py           # 核对；缺失/篡改/未登记/重复 → 非零退出

受管证据分两类（见 evidence/README.md）：
- 原始证据（固定哈希，不得篡改）：RC1 verify-evidence/ai-runs/eda-evidence/closed-loop；
  RC2 rc2-closed-loop 运行日志、rc2-drc-crosscheck 原始 DRC、rc2-inspector-* 宿主输出、
  benchmarks/agent_blind/results 真实 Agent 记录与评分。
- 可再生成产物（哈希跟踪，重生成后需 --write 更新并说明）：rc2-html-sample、rc2-real-projects、
  script_simulation 汇总。

注意：sha256 只能证明文件未变化，不能单独证明来自真实运行；真实性由原始命令、
客户端输出、版本、CI 记录与视频共同支撑（见 docs/VERIFICATION.md）。
RC1 历史证据保留，不覆盖历史真实结果。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "evidence" / "checksums.sha256"
COMPAT_MANIFEST = REPO / "docs" / "compat-manifest.json"
AI_RUNS = REPO / "docs" / "ai-runs"

# 受管证据目标（RC1 历史 + RC2 新增）。
TARGETS = [
    # --- RC1 历史证据（保留） ---
    "docs/verify-evidence",
    "docs/ai-runs",
    "docs/eda-evidence",
    "docs/closed-loop/run-log.json",
    "docs/closed-loop/REPLAY.md",
    "docs/closed-loop/after-project.apply-manifest.json",
    # --- RC2 原始证据（固定哈希） ---
    "docs/rc2-closed-loop/run-log.json",
    "docs/rc2-closed-loop/REPLAY.md",
    "docs/rc2-drc-crosscheck",
    "docs/rc2-inspector-tools-list.txt",
    "docs/rc2-inspector-check-compact.txt",
    "docs/rc2-inspector-verify-compare.txt",
    "benchmarks/agent_blind/results",
    # --- RC2 可再生成产物（哈希跟踪） ---
    "docs/rc2-html-sample",
    "docs/rc2-real-projects",
]

# 可再生成产物前缀（重生成后哈希会变，需 --write 更新；区别于不可篡改的原始证据）。
REGENERABLE_PREFIXES = (
    "docs/rc2-html-sample/",
    "docs/rc2-real-projects/",
    "benchmarks/agent_blind/results/script_simulation/",
)


def is_regenerable(rel: str) -> bool:
    return any(rel.startswith(p) for p in REGENERABLE_PREFIXES)


def iter_files(repo: Path = REPO, targets: list[str] | None = None):
    for t in (targets if targets is not None else TARGETS):
        p = repo / t
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    yield f


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_duplicate_paths(rels: list[str]) -> list[str]:
    """重复路径检测：同一路径登记多次 → 报告（避免清单歧义/覆盖）。"""
    seen: set[str] = set()
    dups: set[str] = set()
    for r in rels:
        if r in seen:
            dups.add(r)
        seen.add(r)
    return [f"DUPLICATE_PATH {r}" for r in sorted(dups)]


def evaluate(repo: Path, manifest: Path, targets: list[str] | None = None) -> list[str]:
    """文件级完整性核对：MISSING/MISMATCH/UNTRACKED/DUPLICATE_PATH。返回问题列表（空=OK）。"""
    bad: list[str] = []
    if not manifest.is_file():
        return ["MANIFEST_ABSENT"]
    seen: set[str] = set()
    checksums: dict[str, str] = {}
    rels: list[str] = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        rels.append(rel)
        seen.add(rel)
        checksums[rel] = digest
        p = repo / rel
        if not p.is_file():
            bad.append(f"MISSING {rel}")
        elif sha256(p) != digest:
            bad.append(f"MISMATCH {rel}")
    bad.extend(detect_duplicate_paths(rels))
    for f in iter_files(repo, targets):
        rel = f.relative_to(repo).as_posix()
        if rel not in seen:
            bad.append(f"UNTRACKED {rel}")
    return bad


def check_matrix(checksums: dict[str, str], bad: list[str]) -> None:
    """兼容矩阵完整性（评审 P0.1）：登记 run 可溯源、共同基准无缺格、无未登记运行。"""
    if not COMPAT_MANIFEST.is_file():
        bad.append("MATRIX manifest absent: docs/compat-manifest.json (run scripts/build_compat_manifest.py)")
        return
    try:
        m = json.loads(COMPAT_MANIFEST.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        bad.append(f"MATRIX manifest unreadable: {exc}")
        return
    vendors = m.get("vendors", [])
    runs = [r for v in vendors for r in v.get("runs", [])]
    registered = {r["file"] for r in runs}

    for r in runs:
        rel = r["file"]
        p = REPO / rel
        if not p.is_file():
            bad.append(f"MATRIX MISSING {rel}")
        elif rel not in checksums:
            bad.append(f"MATRIX UNCHECKSUMMED {rel}")
        elif sha256(p) != checksums[rel]:
            bad.append(f"MATRIX MISMATCH {rel}")

    archive = {p.relative_to(REPO).as_posix() for p in AI_RUNS.glob("*.json")}
    for rel in sorted(archive - registered):
        bad.append(f"MATRIX UNREGISTERED_RUN {rel}")
    for rel in sorted(registered - archive):
        bad.append(f"MATRIX PHANTOM_RUN {rel}")

    fixtures = set(m.get("fixtures", []))
    totals = m.get("totals", {})
    if not fixtures or not vendors:
        bad.append("MATRIX empty fixtures/vendors")
        return
    for v in vendors:
        cov = {r["fixture"] for r in v.get("runs", [])}
        gap = fixtures - cov
        if gap:
            bad.append(f"MATRIX GRID_GAP vendor={v['name']} missing={sorted(gap)}")
    expected_common = len(vendors) * len(fixtures)
    if totals.get("common_benchmark_runs") != expected_common:
        bad.append(
            f"MATRIX COMMON_COUNT {totals.get('common_benchmark_runs')} != "
            f"{len(vendors)}x{len(fixtures)}={expected_common}"
        )
    if totals.get("total_runs") != len(runs):
        bad.append(f"MATRIX TOTAL_COUNT {totals.get('total_runs')} != {len(runs)}")
    if len(runs) != len(archive):
        bad.append(f"MATRIX RUN_COUNT {len(runs)} != archive {len(archive)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    if args.write:
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        files = list(iter_files())
        rels = [f.relative_to(REPO).as_posix() for f in files]
        dups = detect_duplicate_paths(rels)
        if dups:
            print("\n".join(dups))
            return 1
        lines = [f"{sha256(f)}  {rel}" for f, rel in zip(files, rels)]
        MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
        raw = sum(1 for r in rels if not is_regenerable(r))
        print(f"wrote {MANIFEST} ({len(lines)} files; raw={raw} regenerable={len(lines) - raw})")
        return 0

    if not MANIFEST.is_file():
        print("checksums manifest absent; run --write first")
        return 2
    bad = evaluate(REPO, MANIFEST)
    checksums: dict[str, str] = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, rel = line.split("  ", 1)
            checksums[rel] = digest
    check_matrix(checksums, bad)
    if bad:
        print("\n".join(bad))
        return 1
    print(f"evidence integrity OK ({len(checksums)} files; compat matrix complete)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())