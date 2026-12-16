"""RC2 真实误报修复回归：W002 合并元件实例级 Supplier Part ATTR。

来源：P1-5 真实工程验证发现 agent-eda-flow 把 LCSC C 号写在元件实例级 ATTR
（parentId=元件 id），而 W002 仅读器件库 META.attributes → 带 C 号器件被误报缺号（W002×38 已确认误报）。
修复：解析器捕获实例级 supplier_part/add_into_bom；W002 实例级优先于器件库 META。
不变量：good-board / eprj3-example 在 standard 档 0 findings 不回归。
"""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"


def _ir(components: list[dict[str, Any]], devices: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "eprj3-doctor.ir/v1",
        "project": {"name": "w002-test", "format": "folder"},
        "schematics": {"components": components, "pages": []},
        "pcb": {"components": [], "pads": [], "tracks": [], "silkscreens": [], "documents": [], "board_outlines": []},
        "devices": devices,
        "nets": [],
        "parse_stats": {"documents_discovered": 1, "documents_parsed": 1, "records_recognized": len(components)},
    }


def _comp(cid: str, des: str, dev: str, **kw: Any) -> dict[str, Any]:
    base = {"id": cid, "kind": "device", "designator": des, "device_uuid": dev,
            "file": "sch/Schematic1/P1.esch2", "line": 1, "x_mm": 0.0, "y_mm": 0.0}
    base.update(kw)
    return base


def _w002(ir: dict[str, Any]) -> list[dict[str, Any]]:
    rep = run_rules(ir)
    return [f for f in rep["findings"] if f["rule_id"] == "W002"]


class W002InstanceAttrTest(unittest.TestCase):
    def test_instance_supplier_part_no_false_positive(self) -> None:
        # 器件库 META 无 Supplier Part，实例级 ATTR 有 C 号 → 不得报缺号。
        ir = _ir(
            [_comp("c1", "R1", "d1", supplier_part="C25803")],
            {"d1": {"title": "RES", "attributes": {}}},
        )
        self.assertEqual(_w002(ir), [])

    def test_no_supplier_part_anywhere_reports(self) -> None:
        ir = _ir([_comp("c1", "R1", "d1")], {"d1": {"title": "RES", "attributes": {}}})
        w = _w002(ir)
        self.assertEqual(len(w), 1)
        self.assertEqual((w[0].get("location") or {}).get("designator"), "R1")

    def test_device_meta_supplier_part_still_works(self) -> None:
        # 器件库 META 有 C 号（官方示例形态），实例级无 → 仍正常不报。
        ir = _ir([_comp("c1", "R1", "d1")], {"d1": {"title": "RES", "attributes": {"Supplier Part": "C2107912"}}})
        self.assertEqual(_w002(ir), [])

    def test_instance_overrides_device_meta(self) -> None:
        # 实例级优先：device META=C111（有效），实例=X（无效）→ 按实例判缺号。
        ir = _ir(
            [_comp("c1", "R1", "d1", supplier_part="X")],
            {"d1": {"title": "RES", "attributes": {"Supplier Part": "C111"}}},
        )
        self.assertEqual(len(_w002(ir)), 1)
        # 实例=C222（有效），device META 无 → 不报。
        ir2 = _ir(
            [_comp("c1", "R1", "d1", supplier_part="C222")],
            {"d1": {"title": "RES", "attributes": {}}},
        )
        self.assertEqual(_w002(ir2), [])

    def test_instance_add_into_bom_no_excludes(self) -> None:
        # 实例级 Add into BOM=no → 即使无 C 号也不报（不入库）。
        ir = _ir(
            [_comp("c1", "R1", "d1", add_into_bom="no")],
            {"d1": {"title": "RES", "attributes": {}}},
        )
        self.assertEqual(_w002(ir), [])

    def test_good_board_invariant(self) -> None:
        rep = run_rules(parse_eprj3_project(FIXTURES / "good-board" / "project").to_dict())
        self.assertEqual(rep["summary"]["total_findings"], 0)

    def test_eprj3_example_invariant(self) -> None:
        rep = run_rules(parse_eprj3_project(FIXTURES / "eprj3-example").to_dict())
        self.assertEqual(rep["summary"]["error"], 0)
        self.assertEqual(rep["summary"]["warning"], 0)


if __name__ == "__main__":
    unittest.main()