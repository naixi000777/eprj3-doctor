#!/usr/bin/env python3
"""TS/Python 双端一致性对照 —— Python（RC3）端。

对 tests/cases.json 的同一组用例调用 RC3 已校验函数，输出 JSON 判定：
- 物料：material_snapshot.evaluate_material_spec（加载冻结快照 lcsc-resistors.json）
- 电气比较：electrical_value.compare_electrical
- 标称值一致性：component_review._norm_status
- 身份字段：复刻 component_review.review_component 内嵌 _simple_status（strip 精确比较）

运行：PYTHONPATH=<repo>/src python tests/consistency_py.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
LCEDA = TESTS.parent
REPO = LCEDA.parent.parent  # extensions/lceda -> extensions -> repo
sys.path.insert(0, str(REPO / "src"))

from eprj3_doctor.electrical_value import compare_electrical  # noqa: E402
from eprj3_doctor.material_snapshot import (  # noqa: E402
    evaluate_material_spec,
    load_snapshot,
    lookup_part,
)
from eprj3_doctor.component_review import _norm_status  # noqa: E402

SNAP_PATH = REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"
_SNAP = load_snapshot(SNAP_PATH)


def _simple_status(a, b):
    """逐字复刻 component_review.review_component 内嵌 _simple_status。"""
    if a is None and b is None:
        return "missing"
    if a is None or b is None:
        return "missing"
    return "consistent" if str(a).strip() == str(b).strip() else "confirmed_inconsistent"


def run(c: dict) -> dict:
    base = {"id": c["id"], "kind": c["kind"]}
    kind = c["kind"]
    if kind == "material":
        supplier = c.get("supplier")
        part = lookup_part(_SNAP, supplier)
        v = evaluate_material_spec(supplier, c.get("manufacturer"), c.get("design"), part)
        return {
            **base,
            "overall": v["overall"],
            "reason": v["reason"],
            "correspondence": v["correspondence"],
            "valueMatch": v["value_match"],
            "compareStatus": v.get("compare_status"),
        }
    if kind == "compare":
        cmp = compare_electrical(
            c.get("a"), c.get("b"),
            rel_tol=c.get("relTol"), context_category=c.get("context"),
        )
        return {**base, "status": cmp["status"]}
    if kind == "norm":
        status, detail = _norm_status(c.get("a"), c.get("b"))
        return {**base, "status": status, "compare": detail.get("compare")}
    # simple
    return {**base, "status": _simple_status(c.get("a"), c.get("b"))}


def main() -> int:
    cases = json.loads((TESTS / "cases.json").read_text(encoding="utf-8"))
    results = [run(c) for c in cases]
    sys.stdout.write(json.dumps({"side": "py", "count": len(results), "cases": results}, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())