#!/usr/bin/env python3
"""RC3 旗舰演示（已布线真实工程）：prompt-badge-4layer，J1 Type-C 连接器机械位置约束。

来源（不 vendor 进仓库）：easyeda/using-easyeda-cli-to-design-pcb-with-ai @ 84560a0
  board/rev3-4layer（官方示例，295 器件 / 719 焊盘 / 2855 走线 / 四层）。
派生副本写到仓库外新建唯一目录（可用 --out 或 EPRJ3_FLAGSHIP_OUT 指定；覆盖已生成目录
须 --force 与 --confirm-scope 精确确认）。缺少外部样例时在创建/清理任何输出前清晰报错。
J1=TYPE-C 16PIN @(48.26,-45.39)mm 位于板边，机械约束要求保持位置（外壳 USB 开口）。
after-moved：J1 沿 +Y 向内平移 2mm（违反机械位置容差）。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

DEFAULT_SOURCE = Path(os.environ.get("EPRJ3_FLAGSHIP_SOURCE", "prompt-badge-4layer/board/rev3-4layer"))
ENV_OUT = os.environ.get("EPRJ3_FLAGSHIP_OUT")
DEFAULT_OUT = Path(ENV_OUT) if ENV_OUT else None
J1_ID = "c6f8775d195ebce7"
MIL_TO_MM = 0.0254
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from rc3_demo_prepare import OutputSafetyError, prepare_output_dir  # noqa: E402


def _copy(src, dst):
    if dst.exists():
        raise SystemExit(f"派生目标已意外存在，拒绝覆盖: {dst}")
    shutil.copytree(src, dst)


def _move(epcb, comp_id, dy_mm):
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    info = {}
    for i, line in enumerate(lines):
        if '"type":"COMPONENT"' in line and f'"id":"{comp_id}"' in line:
            head, _, rest = line.partition("||")
            data_str, sep, tail = rest.rpartition("|")
            data = json.loads(data_str)
            old_y = data.get("y", 0)
            data["y"] = round(old_y + dy_mm / MIL_TO_MM, 6)
            lines[i] = head + "||" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + sep + tail
            info = {"old_y_mm": round(old_y * MIL_TO_MM, 4), "new_y_mm": round(data["y"] * MIL_TO_MM, 4), "dy_mm": dy_mm}
            break
    epcb.write_text("".join(lines), encoding="utf-8")
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="输出目录（缺省新建仓库外唯一目录）")
    ap.add_argument("--force", action="store_true", help="仅覆盖带本项目 marker 的生成目录；须 --confirm-scope")
    ap.add_argument("--confirm-scope", default=None, help="二次确认：必须等于 --out 解析后的精确路径")
    ap.add_argument("--move-mm", type=float, default=2.0)
    args = ap.parse_args()
    source = args.source.resolve()
    if not source.is_dir():
        # 先验证外部样例存在，绝不在此之前创建或清理任何输出目录。
        raise SystemExit(
            f"旗舰样例源不存在: {source}（需通过 --source 或 EPRJ3_FLAGSHIP_SOURCE 提供外部样例目录；仓库不随附）"
        )
    try:
        out = prepare_output_dir(
            args.out,
            repo=REPO,
            source=source,
            force=args.force,
            confirm_scope=args.confirm_scope,
            generator="rc3-flagship",
        )
    except OutputSafetyError as exc:
        raise SystemExit(str(exc)) from None
    before, moved = out / "before", out / "after-moved"
    _copy(source, before)
    _copy(source, moved)
    # 找到 PCB 文件
    pcb_files = list((moved / "pcb").glob("*.epcb2"))
    move_info = {}
    for pf in pcb_files:
        mi = _move(pf, J1_ID, args.move_mm)
        if mi:
            move_info = {"file": pf.name, **mi}
            break
    prov = {
        "source_url": "https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai",
        "revision": "84560a0", "subdir": "board/rev3-4layer",
        "license": "官方示例（未附 LICENSE，仅本地演示，不 vendor 进仓库）",
        "board": "prompt-badge-4layer（295 器件 / 2855 走线 / 四层）",
        "connector": "J1 TYPE-C 16PIN @(48.26,-45.39)mm 板边",
        "variants": {"before": str(before), "after-moved": {"path": str(moved), "J1": move_info}},
    }
    (out / "provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(prov, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
