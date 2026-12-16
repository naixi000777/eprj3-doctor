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
    dst = FX / "multiboard-scope" / "project"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(FX / "good-board" / "project", dst)
    idx_path = next(dst.glob("*.eprj3"))
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    prof = idx["profile"]
    old_board = next(iter(prof["boards"]))
    old_sch = next(iter(prof["schematics"]))
    old_pcb = next(iter(prof["pcbs"]))
    old_sheets = list(prof["sheets"])
    new_board, new_sch, new_pcb = "board2uuid0000001", "sch2uuid00000001", "pcb2uuid00000001"
    sheet_map = {u: f"sheet2uuid{i:07d}" for i, u in enumerate(old_sheets)}
    mapping = {old_board: new_board, old_sch: new_sch, old_pcb: new_pcb}
    mapping.update(sheet_map)
    # 复制 sch 目录与 pcb 文件并重写 uuid
    sch_src = dst / "sch" / "Schematic1"
    sch_dst = dst / "sch" / "Schematic2"
    shutil.copytree(sch_src, sch_dst)
    for p in sch_dst.rglob("*"):
        if p.is_file():
            p.write_text(rewrite_uuids(p.read_text(encoding="utf-8"), mapping), encoding="utf-8")
    pcb_src = dst / "pcb" / "PCB1.epcb2"
    pcb_dst = dst / "pcb" / "PCB2.epcb2"
    pcb_text = rewrite_uuids(pcb_src.read_text(encoding="utf-8"), mapping)
    pcb_text = pcb_text.replace('"title":"PCB1"', '"title":"PCB2"')
    pcb_dst.write_text(pcb_text, encoding="utf-8")
    # 索引 profile 增加 Board2 关联
    prof["boards"][new_board] = {"uuid": new_board, "title": "Board2", "zIndex": 2}
    prof["schematics"][new_sch] = {**prof["schematics"][old_sch], "uuid": new_sch, "name": "Schematic2", "board": new_board}
    for old_u, new_u in sheet_map.items():
        prof["sheets"][new_u] = {**prof["sheets"][old_u], "uuid": new_u, "schematic_uuid": new_sch}
    prof["pcbs"][new_pcb] = {**prof["pcbs"][old_pcb], "uuid": new_pcb, "title": "PCB2", "board": new_board}
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    # Board1 内同板重复：P1 的 R2 → R1
    p1 = dst / "sch" / "Schematic1" / "P1.esch2"
    text = p1.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    lines = [
        ln.replace('"value":"R2"', '"value":"R1"')
        if '"key":"Designator"' in ln and '"value":"R2"' in ln
        else ln
        for ln in lines
    ]
    text = "".join(lines)
    p1.write_text(text, encoding="utf-8")
    print("multiboard-scope built")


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
