#!/usr/bin/env python3
"""真实工程来源固定与哈希清单：按 pinned commit 克隆到临时区，生成可复现 manifest。

    python scripts/fetch_real_projects.py [--dest D:/dshwork/tmp-realscan]

输出 docs/real-projects-manifest.json：source_url / source_revision / license /
retrieved_at / project_tree_sha256 / reproduction_command / expected_summary。
第三方工程不 vendor 进 MIT 仓库；评委按 manifest 自行克隆并核对哈希后复现。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

CASES = [
    {
        "name": "RealPassKeyBand",
        "url": "https://github.com/dfsmhfj/RealPassKeyBand",
        "revision": "a60aec0",
        "subdir": ".",
        "license": "未声明",
        "type": "双层 MCU 板",
        "expected_summary": {"schematic_pages": 1, "schematic_device_components": 50, "pcb_pads": 219, "pcb_tracks": 734, "pcb_nets": 42},
    },
    {
        "name": "prompt-badge-4layer",
        "url": "https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai",
        "revision": "84560a0",
        "subdir": "board/rev3-4layer",
        "license": "官方示例未附 LICENSE",
        "type": "四层高速/电源板",
        "expected_summary": {"schematic_pages": 1, "schematic_device_components": 294, "pcb_pads": 719, "pcb_tracks": 2855, "pcb_nets": 75},
    },
    {
        "name": "STM32Ruler",
        "url": "https://github.com/klxf/STM32Ruler_Demo.eprj3",
        "revision": "b8485fc",
        "subdir": ".",
        "license": "未声明",
        "type": "异形板框",
        "expected_summary": {"schematic_pages": 1, "schematic_device_components": 32, "pcb_pads": 181, "pcb_tracks": 509, "pcb_nets": 50},
    },
    {
        "name": "case1-555",
        "url": "https://github.com/linxi27667/agent-eda-flow",
        "revision": "fb44123",
        "subdir": "examples/case1-555-typec-breath-led/board_eprj3",
        "license": "MIT",
        "type": "纯模块小板",
        "expected_summary": {"schematic_pages": 1, "schematic_device_components": 10, "pcb_pads": 26, "pcb_tracks": 0, "pcb_nets": 8},
    },
    {
        "name": "KicadConv",
        "url": "https://github.com/easyeda/kicad-to-easyeda-eprj3",
        "revision": "c9ee416",
        "subdir": "example/easyeda/easyeda-eprj3-project",
        "license": "Apache-2.0",
        "type": "多文档 CBB",
        "expected_summary": {"schematic_pages": 3, "schematic_device_components": 17, "pcb_pads": 12, "pcb_tracks": 18, "pcb_nets": 4},
    },
]


def tree_sha256(root: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(root.rglob("*")):
        if f.is_file():
            h.update(f.relative_to(root).as_posix().encode())
            h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dest", default=str(REPO.parent / "tmp-realscan"))
    args = ap.parse_args()
    dest = Path(args.dest)
    dest.mkdir(parents=True, exist_ok=True)
    entries = []
    for case in CASES:
        clone = dest / case["name"]
        if not (clone / ".git").exists():
            r = subprocess.run(["git", "clone", case["url"], str(clone)], capture_output=True, text=True)
            if r.returncode:
                print(f"CLONE FAIL {case['name']}: {r.stderr.strip()[-200:]}")
                continue
        r = subprocess.run(["git", "-C", str(clone), "checkout", case["revision"]], capture_output=True, text=True)
        head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        proj = clone / case["subdir"] if case["subdir"] != "." else clone
        entries.append(
            {
                **{k: case[k] for k in ("name", "url", "revision", "license", "type", "expected_summary")},
                "source_revision_full": head,
                "subdir": case["subdir"],
                "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "project_tree_sha256": tree_sha256(proj) if proj.is_dir() else None,
                "reproduction_command": f"git clone {case['url']} && git -C {case['name']} checkout {case['revision']} && eprj3-doctor check {case['name']}/{case['subdir']}",
            }
        )
        print(f"OK {case['name']} head={head[:7]} sha={entries[-1]['project_tree_sha256'][:12] if entries[-1]['project_tree_sha256'] else '-'}")
    out = REPO / "docs" / "real-projects-manifest.json"
    out.write_text(json.dumps({"schema_version": "eprj3-doctor.real-projects/v1", "cases": entries}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"manifest: {out} ({len(entries)} cases)")
    return 0 if len(entries) == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())