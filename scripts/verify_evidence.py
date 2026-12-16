#!/usr/bin/env python3
"""归档证据完整性校验：sha256 清单生成与核对。

    python scripts/verify_evidence.py --write   # 生成 evidence/checksums.sha256
    python scripts/verify_evidence.py           # 核对；缺失/篡改 → 非零退出

注意：sha256 只能证明文件未变化，不能单独证明来自真实运行；真实性由原始命令、
客户端输出、版本、CI 记录与视频共同支撑（见 docs/VERIFICATION.md）。
冻结候选版本后若重跑矩阵/闭环，需重新 --write 并在 commit 中说明。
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

TARGETS = [
    "docs/verify-evidence",
    "docs/ai-runs",
    "docs/eda-evidence",
    "docs/closed-loop/run-log.json",
    "docs/closed-loop/REPLAY.md",
    "docs/closed-loop/after-project.apply-manifest.json",
]


def iter_files():
    for t in TARGETS:
        p = REPO / t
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

    # 1. 每个登记 run 文件存在，且 sha256 与 evidence/checksums.sha256 一致。
    for r in runs:
        rel = r["file"]
        p = REPO / rel
        if not p.is_file():
            bad.append(f"MATRIX MISSING {rel}")
        elif rel not in checksums:
            bad.append(f"MATRIX UNCHECKSUMMED {rel}")
        elif sha256(p) != checksums[rel]:
            bad.append(f"MATRIX MISMATCH {rel}")

    # 2. 归档有而 manifest 无 → 未登记运行；manifest 有而归档无 → 幻影运行。
    archive = {p.relative_to(REPO).as_posix() for p in AI_RUNS.glob("*.json")}
    for rel in sorted(archive - registered):
        bad.append(f"MATRIX UNREGISTERED_RUN {rel}")
    for rel in sorted(registered - archive):
        bad.append(f"MATRIX PHANTOM_RUN {rel}")

    # 3. 共同基准：每厂商必须覆盖全部 fixture（5 厂商 × 4 fixture 无缺格）。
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
        lines = [f"{sha256(f)}  {f.relative_to(REPO).as_posix()}" for f in iter_files()]
        MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {MANIFEST} ({len(lines)} files)")
        return 0

    if not MANIFEST.is_file():
        print("checksums manifest absent; run --write first")
        return 2
    bad: list[str] = []
    seen: set[str] = set()
    checksums: dict[str, str] = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        seen.add(rel)
        checksums[rel] = digest
        p = REPO / rel
        if not p.is_file():
            bad.append(f"MISSING {rel}")
        elif sha256(p) != digest:
            bad.append(f"MISMATCH {rel}")
    for f in iter_files():
        rel = f.relative_to(REPO).as_posix()
        if rel not in seen:
            bad.append(f"UNTRACKED {rel}")
    check_matrix(checksums, bad)
    if bad:
        print("\n".join(bad))
        return 1
    print(f"evidence integrity OK ({len(seen)} files; compat matrix complete)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
