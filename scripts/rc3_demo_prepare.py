#!/usr/bin/env python3
"""RC3 一键演示入口：从仓库内署名 MIT fixture 生成完整可复现演示（无需 EDA/模型 API/外部工程/开发机路径）。

默认样例输入：tests/fixtures/typec-breath-led（MIT, Jeason Liu / agent-eda-flow）。
输出到独立新建演示工作目录（默认仓库外 ../rc3-demo），不覆盖/删除用户已有工程（需 --force 才覆盖）。

生成：
- before / after-moved（J1 +X 平移，默认 1.2mm）/ after-deleted（删 R4）
- baseline.json（before 语义基线）
- design-tests.json（position_unchanged J1 容差 0.05mm + no_new_findings error，绑定基线）
- provenance.json（溯源）

用法：
  python scripts/rc3_demo_prepare.py                       # 一键生成到 ../rc3-demo
  python scripts/rc3_demo_prepare.py --out ../review-demo  # 指定独立输出目录
  python scripts/rc3_demo_prepare.py --studio              # 生成后自动启动 Studio（before vs after-moved）
  python scripts/rc3_demo_prepare.py --move-mm 2.0         # 自定义偏移
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPO / "tests" / "fixtures" / "typec-breath-led"
DEFAULT_OUT = REPO.parent / "rc3-demo"
MIL_TO_MM = 0.0254


def _resolve_ids(source: Path) -> tuple[str, str]:
    from eprj3_doctor.project_parser import parse_eprj3_project
    ir = parse_eprj3_project(source).to_dict()
    comps = {c.get("designator"): c["id"] for c in ir["pcb"]["components"]}
    if "J1" not in comps or "R4" not in comps:
        raise SystemExit("样例工程缺少 J1 或 R4 器件")
    return comps["J1"], comps["R4"]


def _copy_tree(src: Path, dst: Path) -> None:
    shutil.copytree(src, dst)


def _move_component(epcb: Path, comp_id: str, dx_mm: float) -> dict:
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
        info = {"line": i + 1, "old_x_mm": round(old_x * MIL_TO_MM, 6),
                "new_x_mm": round(data["x"] * MIL_TO_MM, 6), "displacement_mm": dx_mm}
        break
    epcb.write_text("".join(lines), encoding="utf-8")
    return info


def _delete_component(epcb: Path, comp_id: str) -> dict:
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
    ap = argparse.ArgumentParser(description="RC3 一键演示入口（自包含，无需外部工程）")
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="样例工程（默认仓库内 MIT fixture）")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="独立演示工作目录（默认仓库外 ../rc3-demo）")
    ap.add_argument("--move-mm", type=float, default=1.2)
    ap.add_argument("--force", action="store_true", help="允许覆盖已存在的输出目录（默认拒绝以保护用户文件）")
    ap.add_argument("--studio", action="store_true", help="生成后自动启动 Studio（before vs after-moved）")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    if not args.source.is_dir():
        raise SystemExit(f"样例源不存在: {args.source}")
    out = args.out.resolve()
    if out.exists() and any(out.iterdir()):
        if not args.force:
            raise SystemExit(f"输出目录已存在且非空: {out}\n为保护用户文件，请用新目录或加 --force 显式覆盖。")
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    j1_id, r4_id = _resolve_ids(args.source)
    before, moved, deleted = out / "before", out / "after-moved", out / "after-deleted"
    _copy_tree(args.source, before)
    _copy_tree(args.source, moved)
    _copy_tree(args.source, deleted)
    move_info = _move_component(moved / "pcb" / "PCB1.epcb2", j1_id, args.move_mm)
    del_info = _delete_component(deleted / "pcb" / "PCB1.epcb2", r4_id)

    # 自动生成 baseline.json + design-tests.json（一键，无需手动命令链）
    from eprj3_doctor.baseline import create_baseline
    bl = create_baseline(before)
    (out / "baseline.json").write_text(json.dumps(bl, ensure_ascii=False, indent=2), encoding="utf-8")
    spec = {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "J1 连接器位置保持不变", "assert": "position_unchanged",
         "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "无新增错误级问题", "assert": "no_new_findings", "severity": ["error"]},
    ], "baseline": {"file": "baseline.json", "sha256": bl["semantic_sha256"]}}
    (out / "design-tests.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    provenance = {
        "source": str(args.source),
        "source_url": "https://github.com/easyeda/agent-eda-flow",
        "license": "MIT (Jeason Liu / linxi27667)",
        "note": "默认从仓库内署名 MIT fixture 派生；副本位于独立工作目录，原始 fixture 只读",
        "experimental": "after-moved/after-deleted 为受控脚本构造的错误案例（实验性质）",
        "variants": {
            "before": str(before),
            "after-moved": {"path": str(moved), "J1": move_info, "move_mm": args.move_mm},
            "after-deleted": {"path": str(deleted), "R4": del_info},
        },
        "generated": ["baseline.json", "design-tests.json"],
        "next_commands": {
            "test_pass": f"eprj3-doctor test {before} --spec {out / 'design-tests.json'} --baseline {out / 'baseline.json'}",
            "test_fail": f"eprj3-doctor test {moved} --spec {out / 'design-tests.json'} --baseline {out / 'baseline.json'}",
            "studio": f"eprj3-doctor studio {before} --compare {moved} --spec {out / 'design-tests.json'} --baseline {out / 'baseline.json'}",
        },
    }
    (out / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(provenance, ensure_ascii=False, indent=2))
    if args.studio:
        cli = shutil.which("eprj3-doctor") or str(REPO / ".venv" / "Scripts" / "eprj3-doctor.exe")
        print(f"\n启动 Studio: http://127.0.0.1:{args.port}")
        subprocess.run([cli, "studio", str(before), "--compare", str(moved),
                        "--spec", str(out / "design-tests.json"), "--baseline", str(out / "baseline.json"),
                        "--port", str(args.port)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())