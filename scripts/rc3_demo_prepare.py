#!/usr/bin/env python3
"""RC3 旗舰演示工程准备：从公开 MIT 样本生成 before / after-moved / after-deleted 副本。

来源（不 vendor 进仓库，仅记录溯源）：
  agent-eda-flow / case1-555-typec-breath-led（MIT, Jeason Liu）
  https://github.com/easyeda/agent-eda-flow

派生副本写到仓库外的工作目录（默认 D:\\dshwork\\rc3-demo），保持原始样本只读。
- before        : 原始工程副本（基线）
- after-moved   : J1 连接器沿 +X 平移 1.2mm（违反 0.05mm 机械位置容差，常规体检无新增告警）
- after-deleted : 删除 R4（演示 no_unexpected_deletions 拦截）

用法：
  python scripts/rc3_demo_prepare.py [--source SRC] [--out OUT] [--move-mm 1.2]
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

DEFAULT_SOURCE = Path(r"D:\dshwork\real-projects-rc2\agent-eda-flow\examples\case1-555-typec-breath-led\board_eprj3")
DEFAULT_OUT = Path(r"D:\dshwork\rc3-demo")
J1_ID = "57492103ba51e62b"
R4_ID = "5184ec1b14f26999"
MIL_TO_MM = 0.0254


def _copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def _move_component(epcb: Path, comp_id: str, dx_mm: float) -> dict:
    """在 COMPONENT 记录行内就地修改 x（mil），保留其余字段。返回修改信息。"""
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    info = {}
    for i, line in enumerate(lines):
        if '"type":"COMPONENT"' not in line or f'"id":"{comp_id}"' not in line:
            continue
        head, _, rest = line.partition("||")
        data_str, sep, tail = rest.rpartition("|")
        data = json.loads(data_str)
        old_x = data.get("x", 0)
        data["x"] = round(old_x + dx_mm / MIL_TO_MM, 6)
        lines[i] = head + "||" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + sep + tail
        info = {"line": i + 1, "old_x_mil": old_x, "new_x_mil": data["x"],
                "old_x_mm": round(old_x * MIL_TO_MM, 6), "new_x_mm": round(data["x"] * MIL_TO_MM, 6)}
        break
    epcb.write_text("".join(lines), encoding="utf-8")
    return info


def _delete_component(epcb: Path, comp_id: str) -> dict:
    """删除指定 COMPONENT 记录行（其焊盘随 COMPONENT 展开而消失）。"""
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    kept, removed = [], 0
    for line in lines:
        if '"type":"COMPONENT"' in line and f'"id":"{comp_id}"' in line:
            removed += 1
            continue
        kept.append(line)
    epcb.write_text("".join(kept), encoding="utf-8")
    return {"removed_records": removed}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--move-mm", type=float, default=1.2)
    args = ap.parse_args()
    if not args.source.is_dir():
        raise SystemExit(f"样本源不存在: {args.source}")
    args.out.mkdir(parents=True, exist_ok=True)
    before = args.out / "before"
    moved = args.out / "after-moved"
    deleted = args.out / "after-deleted"
    _copy_tree(args.source, before)
    _copy_tree(args.source, moved)
    _copy_tree(args.source, deleted)
    move_info = _move_component(moved / "pcb" / "PCB1.epcb2", J1_ID, args.move_mm)
    del_info = _delete_component(deleted / "pcb" / "PCB1.epcb2", R4_ID)
    provenance = {
        "source_url": "https://github.com/easyeda/agent-eda-flow",
        "subdir": "examples/case1-555-typec-breath-led/board_eprj3",
        "license": "MIT (Jeason Liu / linxi27667)",
        "note": "第三方样本不 vendor 进仓库；派生副本位于仓库外工作目录",
        "variants": {
            "before": str(before),
            "after-moved": {"path": str(moved), "J1": move_info, "move_mm": args.move_mm},
            "after-deleted": {"path": str(deleted), "R4": del_info},
        },
    }
    (args.out / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(provenance, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())