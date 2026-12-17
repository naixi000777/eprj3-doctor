#!/usr/bin/env python3
"""假修复对照演示：删除出错器件使告警归零，Verified Fix 判 FAIL（视频核心反例）。

    python scripts/demo_fake_fix.py --out <全新或本项目生成目录>
    （省略 --out 时在仓库外系统临时区新建唯一目录，不删除任何已有用户目录）

从 sch-pcb-mismatch 副本删除 sch 侧 C3 与 pcb 侧 C99 记录 → 静态告警归零，
但语义 Diff 发现非预期器件删除与拓扑变化 → verdict=FAIL。归档 before/after 与判定。
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "src"))

from eprj3_doctor.fix_contract import verify_fix  # noqa: E402
from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402
from rc3_demo_prepare import OutputSafetyError, prepare_output_dir  # noqa: E402

SRC = REPO / "tests" / "fixtures" / "sch-pcb-mismatch" / "project"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=None, help="输出目录（缺省新建仓库外唯一目录）")
    ap.add_argument("--force", action="store_true", help="仅覆盖带本项目 marker 的生成目录；须 --confirm-scope")
    ap.add_argument("--confirm-scope", default=None, help="二次确认：必须等于 --out 解析后的精确路径")
    args = ap.parse_args()
    if not SRC.is_dir():
        raise SystemExit(f"样例源不存在: {SRC}")
    try:
        out = prepare_output_dir(
            args.out,
            repo=REPO,
            source=SRC,
            force=args.force,
            confirm_scope=args.confirm_scope,
            generator="demo-fake-fix",
        )
    except OutputSafetyError as exc:
        raise SystemExit(str(exc)) from None
    before_dir = out / "before-project"
    after_dir = out / "after-project"
    shutil.copytree(SRC, before_dir)
    shutil.copytree(SRC, after_dir)

    # 删除 sch 侧 C3 的 COMPONENT 记录与 pcb 侧 C99 的 COMPONENT 记录（按 designator ATTR 定位父 id）
    for rel, des in (("sch/Schematic1/P1.esch2", "C3"), ("pcb/PCB1.epcb2", "C99")):
        p = after_dir / rel
        lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
        parent_ids = set()
        for ln in lines:
            if '"key":"Designator"' in ln and f'"value":"{des}"' in ln:
                import re

                m = re.search(r'"parentId":"([^"]+)"', ln)
                if m:
                    parent_ids.add(m.group(1))
        kept = [ln for ln in lines if not any(f'"id":"{pid}"' in ln and '"type":"COMPONENT"' in ln for pid in parent_ids)]
        p.write_text("".join(kept), encoding="utf-8")

    before_ir = parse_eprj3_project(before_dir).to_dict()
    after_ir = parse_eprj3_project(after_dir).to_dict()
    before = run_rules(before_ir)
    after = run_rules(after_ir)
    v = verify_fix(before, after, before_ir=before_ir, after_ir=after_ir)
    result = {
        "before_summary": before["summary"],
        "after_summary": after["summary"],
        "zeroed": v["zeroed"],
        "verdict": v["verdict"],
        "deleted_objects": v.get("deleted_objects", []),
        "net_topology_equal": v.get("net_topology_equal"),
        "unexpected_changes": v.get("unexpected_changes", []),
    }
    (out / "fake-fix-log.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"before errors={before['summary']['error']} after errors={after['summary']['error']} zeroed={v['zeroed']}")
    print(f"verdict={v['verdict']} deleted={len(v.get('deleted_objects', []))} topology_equal={v.get('net_topology_equal')}")
    ok = v["verdict"] == "FAIL" and v["zeroed"]
    print("FAKE_FIX_DEMO", "PASS(=correctly FAIL)" if ok else "UNEXPECTED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
