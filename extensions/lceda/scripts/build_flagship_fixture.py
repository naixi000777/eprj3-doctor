#!/usr/bin/env python3
"""构造旗舰物料不一致测试工程（受控副本，不改动仓库 fixture）。

来源：tests/fixtures/typec-breath-led（MIT, Jeason Liu / easyeda agent-eda-flow）。
变体 flagship-material：R1 设计值改为 10kΩ，保留 Supplier Part=C23189（官方 5.6kΩ）
与 Manufacturer Part=0603WAF5101T5E（官方 5.1kΩ）→ 三方不一致（用户旗舰规格）。
同时保留原始副本 typec-original（R1=5.1kΩ，供应商/制造商错配）。

输出到仓库外 scratch 目录，供嘉立创客户端 open 使用。
"""
import json
import shutil
import sys
from pathlib import Path

WORKTREE = Path(__file__).resolve().parents[3]
SRC = WORKTREE / "tests" / "fixtures" / "typec-breath-led"
OUT_ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("tmp-eprj3-ext/projects")

R1_PCB_PARENT = "699b6f3504f08517"
R1_SCH_PARENT = "eb1ae846ee83c62c"


def set_r1_value(project: Path, new_value: str) -> int:
    changed = 0
    targets = [
        (project / "pcb" / "PCB1.epcb2", R1_PCB_PARENT),
        (project / "sch" / "Schematic1" / "P1.esch2", R1_SCH_PARENT),
    ]
    for path, parent in targets:
        if not path.exists():
            print("missing:", path)
            continue
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        out = []
        for line in lines:
            if "||" in line and '"key":"Value"' in line and parent in line:
                outer, inner = line.split("||", 1)
                inner_stripped = inner.rstrip("\n").rstrip("|")
                try:
                    obj = json.loads(inner_stripped)
                except json.JSONDecodeError:
                    out.append(line)
                    continue
                if obj.get("parentId") == parent and obj.get("key") == "Value":
                    obj["value"] = new_value
                    tail = "\n" if line.endswith("\n") else ""
                    line = outer + "||" + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "|" + tail
                    changed += 1
            out.append(line)
        path.write_text("".join(out), encoding="utf-8")
    return changed


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    original = OUT_ROOT / "typec-original"
    flagship = OUT_ROOT / "flagship-material"
    for dst in (original, flagship):
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(SRC, dst)
    n = set_r1_value(flagship, "10kΩ")
    print("flagship R1 Value -> 10kΩ, changed records:", n)
    print("original:", original)
    print("flagship:", flagship)


if __name__ == "__main__":
    main()