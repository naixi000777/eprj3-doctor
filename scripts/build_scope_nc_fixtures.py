#!/usr/bin/env python3
"""构建 scope-NC fixtures（可复现）：multiboard-scope（合成双板）+ nc-minimal（NO_CONNECT 标记）。

    python scripts/build_scope_nc_fixtures.py

multiboard-scope：good-board 副本 → 复制出 Board2（sch/pcb 文档 uuid 重写 + 索引 profile 关联），
两板各含 R1（跨板不报重复）；Board1 内 R2→R1 制造同板重复（应报）。
nc-minimal：client-native-minimal 副本 → 给未标注器件 pin1 加 ATTR key=NO_CONNECT
（parentId=派生引脚 id，官方格式形态），pin2 保持悬空（应仅报 pin2）。
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FX = REPO / "tests" / "fixtures"


def rewrite_uuids(text: str, mapping: dict[str, str]) -> str:
    for old, new in mapping.items():
        text = text.replace(old, new)
    return text


def build_multiboard() -> None:
    # v0.2.2: the canonical builder is the MIT-derivative generator (fresh
    # document/object identities, NOT the withdrawn legacy fixture).
    import subprocess

    subprocess.run(
        [sys.executable, str(REPO / "scripts" / "build_synthetic_fixtures.py"), "--only", "multiboard-scope"],
        check=True,
    )


def build_nc() -> None:
    dst = FX / "nc-minimal" / "project"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(FX / "client-native-minimal" / "project", dst)
    sys.path.insert(0, str(REPO / "src"))
    from eprj3_doctor.project_parser import parse_eprj3_project

    ir = parse_eprj3_project(dst).to_dict()
    comp = next(c for c in ir["schematics"]["components"] if c["kind"] == "device")
    page = next(p for p in ir["schematics"]["pages"] if p["uuid"] == comp["page_uuid"])
    pin = page["pins"][0]
    sym = comp["symbol_uuid"]
    derived = f"{sym}-{pin['symbol_pin_id']}"
    esch = dst / comp["file"]
    text = esch.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    attr = (
        '{"type":"ATTR","ticket":9999,"id":"nc_attr_1"}||'
        + json.dumps(
            {
                "zIndex": 1,
                "parentId": derived,
                "key": "NO_CONNECT",
                "value": "true",
                "keyVisible": False,
                "valueVisible": True,
                "x": 0,
                "y": 0,
                "rotation": 0,
                "fillColor": "",
                "color": "",
                "fontFamily": "default",
                "fontSize": 45,
                "underline": False,
                "italic": False,
                "fontWeight": "normal",
                "align": "left",
            },
            ensure_ascii=False,
        )
        + "|\n"
    )
    esch.write_text(text + attr, encoding="utf-8")
    print(f"nc-minimal built (NC on derived pin {derived})")


if __name__ == "__main__":
    build_multiboard()
    build_nc()
