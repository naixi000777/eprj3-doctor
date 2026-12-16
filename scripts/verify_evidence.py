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
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "evidence" / "checksums.sha256"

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
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        seen.add(rel)
        p = REPO / rel
        if not p.is_file():
            bad.append(f"MISSING {rel}")
        elif sha256(p) != digest:
            bad.append(f"MISMATCH {rel}")
    for f in iter_files():
        rel = f.relative_to(REPO).as_posix()
        if rel not in seen:
            bad.append(f"UNTRACKED {rel}")
    if bad:
        print("\n".join(bad))
        return 1
    print(f"evidence integrity OK ({len(seen)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())