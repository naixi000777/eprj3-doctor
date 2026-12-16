#!/usr/bin/env python3
"""由 ACCEPTANCE.md 生成机器可核验的验收 manifest（docs/acceptance-manifest.json）。

映射：验收项编号 ↔ 类别/验收项/标准/状态 ↔ 证据（测试 dotted-path / 命令 / 文档路径）。
并校验证据中引用的 tests.* 模块真实存在、docs 路径真实存在，缺失即非零退出——
防止「验收表虚标」：表里写的每一条证据都必须可在仓库中找到。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    text = (REPO / "ACCEPTANCE.md").read_text(encoding="utf-8")
    items = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not cells[0].isdigit():
            continue
        num, category, name, criteria, status, evidence = cells[:6]
        tests = sorted(set(re.findall(r"tests\.[A-Za-z_][A-Za-z0-9_.]*", evidence)))
        docs = sorted(set(re.findall(r"docs/[A-Za-z0-9_./-]+", evidence)))
        cmds = sorted(set(re.findall(r"`([^`]+)`", evidence)) - set(tests) - set(docs))
        items.append(
            {
                "id": int(num),
                "category": category,
                "name": name,
                "criteria": criteria,
                "status": status,
                "evidence_tests": tests,
                "evidence_docs": docs,
                "evidence_commands": cmds,
            }
        )

    missing: list[str] = []
    for item in items:
        for t in item["evidence_tests"]:
            parts = t.split(".")
            mod = REPO / "tests" / (parts[1] + ".py") if len(parts) > 1 else None
            if mod is None or not mod.is_file():
                missing.append(f"item {item['id']}: test module missing {t}")
            elif len(parts) > 2:
                src = mod.read_text(encoding="utf-8")
                if parts[-1] not in src:
                    missing.append(f"item {item['id']}: test symbol missing {t}")
        for d in item["evidence_docs"]:
            if not (REPO / d).exists():
                missing.append(f"item {item['id']}: doc missing {d}")

    manifest = {
        "schema_version": "eprj3-doctor.acceptance-manifest/v1",
        "source": "ACCEPTANCE.md",
        "item_count": len(items),
        "items": items,
        "verification": {
            "all_evidence_resolvable": not missing,
            "missing": missing,
        },
    }
    out = REPO / "docs" / "acceptance-manifest.json"
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"manifest: {out} ({len(items)} items)")
    if missing:
        print("MISSING EVIDENCE:")
        for m in missing:
            print(" -", m)
        return 1
    print("all acceptance evidence resolvable: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())