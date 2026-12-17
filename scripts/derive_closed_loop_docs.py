#!/usr/bin/env python3
"""Re-derive the historical closed-loop engineering copies in a temporary dir.

v0.2.2 removes the checked-in before/after project copies because they were
derived from the withdrawn no-license easyeda/eprj3-format sample.  This script
replays the same minimal safe action against the authorized MIT-derived
``tests/fixtures/silk-over-pad/project`` fixture and keeps only input/output
hashes in the repository.  No project files are written under ``docs/``.

    python scripts/derive_closed_loop_docs.py --group closed-loop \
        --hash-report docs/closed-loop/derivation-hashes.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "tests" / "fixtures" / "silk-over-pad" / "project"
SILK_ID = "1de0f43175bc7d3ee18"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _manifest(root: Path) -> dict[str, Any]:
    files: dict[str, dict[str, Any]] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            files[p.relative_to(root).as_posix()] = {"bytes": p.stat().st_size, "sha256": _sha(p)}
    return {"file_count": len(files), "files": files}


def _apply_safe_silk_move(project: Path) -> dict[str, Any]:
    """Move C1 silk from the colliding position back above its pads (text edit)."""
    pcb = project / "pcb" / "PCB1.epcb2"
    lines = pcb.read_text(encoding="utf-8").splitlines(keepends=True)
    changed = 0
    for i, line in enumerate(lines):
        if not line.startswith("{") or "||" not in line:
            continue
        head_s, _, rest = line.partition("||")
        head = json.loads(head_s)
        if head.get("type") != "ATTR" or head.get("id") != SILK_ID:
            continue
        body_s = rest[:-2] if rest.endswith("|\n") else rest.rstrip("\n").rstrip("|")
        body = json.loads(body_s)
        if body.get("key") != "Designator" or body.get("value") != "C1":
            continue
        before = {"x": body.get("x"), "y": body.get("y")}
        body["x"], body["y"] = 860, 620
        lines[i] = head_s + "||" + json.dumps(body, ensure_ascii=False, separators=(",", ":")) + "|\n"
        changed += 1
        return {"object_id": SILK_ID, "before": before, "after": {"x": 860, "y": 620}, "changed_lines": changed}
    raise RuntimeError("C1 silk ATTR not found in authorized fixture")


def derive(group: str) -> dict[str, Any]:
    if group not in ("closed-loop", "rc2-closed-loop"):
        raise ValueError(f"unknown closed-loop group: {group}")
    input_manifest = _manifest(SOURCE)
    with tempfile.TemporaryDirectory(prefix=f"eprj3-{group}-") as td:
        tmp = Path(td)
        before = tmp / "before-project"
        after = tmp / "after-project"
        shutil.copytree(SOURCE, before)
        shutil.copytree(SOURCE, after)
        action = _apply_safe_silk_move(after)
        return {
            "schema_version": "eprj3-doctor.closed-loop-derivation/v1",
            "group": group,
            "generated_in": "system temporary directory (removed on exit)",
            "repository_project_copies": False,
            "input_fixture": "tests/fixtures/silk-over-pad/project",
            "input_license": "MIT authorized derivative of tests/fixtures/mit-example; upstream Jeason Liu / linxi27667 @ fb441236815e7c0d1c26ed79307064250c25a8cc",
            "action": action,
            "before_project": input_manifest,
            "after_project": _manifest(after),
        }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--group", choices=("closed-loop", "rc2-closed-loop"), default="closed-loop")
    ap.add_argument("--hash-report", default=None, help="optional repository report path for hashes only")
    args = ap.parse_args()
    report = derive(args.group)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.hash_report:
        out = Path(args.hash_report)
        if not out.is_absolute():
            out = REPO / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"[PASS] {args.group}: derived in temporary dir; hashes -> {out.relative_to(REPO).as_posix()}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
