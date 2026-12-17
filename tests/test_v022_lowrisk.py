"""v0.2.2 §3 low-risk regressions.

- R-02: board_uuid/raw_board_uuid logical ownership is compared even when the
  physical document scope (pcb_uuid/page_uuid) is unchanged.
- Non-finite numeric values in direct, nested, sequence and outline fields are
  recorded as differences and cannot be verified as PASS.
- Material snapshot category/value dimension contradictions are inconclusive
  instead of PASS/authoritative FAIL; valid notation and hashes stay intact.
- Unitless BOM notation without a provable category stays conservatively split.
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor import fix_contract
from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.material_snapshot import (
    build_snapshot,
    evaluate_material_spec,
    load_snapshot,
    snapshot_sha256,
)
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
GOOD_BOARD = FIXTURES / "good-board" / "project"
MULTIBOARD = FIXTURES / "multiboard-scope" / "project"
MPN = "V022-MPN"

_IR_CACHE: dict[str, dict] = {}


def _parsed(project: Path) -> dict:
    key = str(project)
    if key not in _IR_CACHE:
        _IR_CACHE[key] = parse_eprj3_project(project).to_dict()
    return copy.deepcopy(_IR_CACHE[key])


def _good_ir() -> dict:
    return _parsed(GOOD_BOARD)


def _clean_report() -> dict:
    return {
        "findings": [],
        "summary": {"total_findings": 0, "error": 0, "warning": 0, "info": 0},
    }


class BoardOwnershipProjectionTest(unittest.TestCase):
    """pcb_uuid/page_uuid 不变时，逻辑板归属变化仍须进入 Diff 与验收。"""

    def test_pcb_collections_ownership_changes_detected_with_fixed_pcb_uuid(self) -> None:
        category_by_collection = {
            "components": "components",
            "pads": "pads",
            "tracks": "tracks",
            "silkscreens": "silkscreens",
            "board_outlines": "outlines",
        }
        base = _good_ir()
        report = run_rules(base)
        for collection, category in category_by_collection.items():
            for field in ("board_uuid", "raw_board_uuid"):
                with self.subTest(collection=collection, field=field):
                    after = copy.deepcopy(base)
                    target = after["pcb"][collection][0]
                    original = target[field]
                    new_value = f"v022-reassigned-{field}"
                    target[field] = new_value
                    key = f"pcb:{target['pcb_uuid']}:{category}:{target['id']}"
                    self.assertEqual(target["pcb_uuid"], base["pcb"][collection][0]["pcb_uuid"])

                    diff = fix_contract.semantic_diff(base, after)
                    rows = [
                        row for row in diff["changes"]
                        if row.get("semantic_key") == key and row.get("field") == field
                    ]
                    self.assertEqual(len(rows), 1, diff["changes"])
                    row = rows[0]
                    self.assertEqual(row["category"], category)
                    self.assertEqual(row["object_id"], target["id"])
                    self.assertEqual(row["before"], original)
                    self.assertEqual(row["after"], new_value)
                    self.assertEqual(row["scope"]["scope_id"], target["pcb_uuid"])
                    self.assertEqual(diff["deleted_objects"], [])
                    self.assertEqual(diff["added_objects"], [])
                    self.assertEqual(
                        {(c["category"], c["semantic_key"], c["field"]) for c in diff["unexpected_changes"]},
                        {(category, key, field)},
                    )

                    v = fix_contract.verify_fix(
                        report, report, None, before_ir=base, after_ir=after,
                    )
                    self.assertEqual(v["verdict"], "FAIL")
                    self.assertEqual(v["verdict_reason"], "unexpected_changes")
                    self.assertTrue(any(
                        c.get("semantic_key") == key and c.get("field") == field
                        for c in v["unexpected_changes"]
                    ))

    def test_document_and_page_ownership_changes_are_projected(self) -> None:
        base = _parsed(MULTIBOARD)
        report = run_rules(base)
        for field in ("board_uuid", "raw_board_uuid"):
            with self.subTest(target="pcb_document", field=field):
                after = copy.deepcopy(base)
                doc = after["pcb"]["documents"][0]
                original = doc[field]
                doc[field] = f"v022-doc-{field}"
                key = f"pcb:{doc['uuid']}:documents:{doc['uuid']}"
                diff = fix_contract.semantic_diff(base, after)
                self.assertEqual(diff["deleted_objects"], [])
                self.assertEqual(diff["added_objects"], [])
                row = next(
                    c for c in diff["changes"]
                    if c.get("semantic_key") == key and c.get("field") == field
                )
                self.assertEqual(row["category"], "documents")
                self.assertEqual(row["before"], original)
                self.assertEqual(row["after"], doc[field])
                self.assertIn(row, diff["unexpected_changes"])
                v = fix_contract.verify_fix(report, report, None, before_ir=base, after_ir=after)
                self.assertEqual((v["verdict"], v["verdict_reason"]), ("FAIL", "unexpected_changes"))

        for field in ("board_uuid", "raw_board_uuid"):
            with self.subTest(target="schematic_page", field=field):
                after = copy.deepcopy(base)
                page = after["schematics"]["pages"][0]
                original = page[field]
                page[field] = f"v022-page-{field}"
                key = f"schematic:{page['uuid']}:documents:{page['uuid']}"
                diff = fix_contract.semantic_diff(base, after)
                self.assertEqual(diff["deleted_objects"], [])
                self.assertEqual(diff["added_objects"], [])
                row = next(
                    c for c in diff["changes"]
                    if c.get("semantic_key") == key and c.get("field") == field
                )
                self.assertEqual(row["category"], "documents")
                self.assertEqual((row["before"], row["after"]), (original, page[field]))
                self.assertIn(row, diff["unexpected_changes"])
                v = fix_contract.verify_fix(report, report, None, before_ir=base, after_ir=after)
                self.assertEqual((v["verdict"], v["verdict_reason"]), ("FAIL", "unexpected_changes"))

        for field in ("board_uuid", "raw_board_uuid"):
            with self.subTest(target="schematic_component", field=field):
                after = copy.deepcopy(base)
                comp = after["schematics"]["components"][0]
                original = comp[field]
                comp[field] = f"v022-schcomp-{field}"
                key = f"schematic:{comp['page_uuid']}:components:{comp['id']}"
                diff = fix_contract.semantic_diff(base, after)
                row = next(
                    c for c in diff["changes"]
                    if c.get("semantic_key") == key and c.get("field") == field
                )
                self.assertEqual(row["category"], "components")
                self.assertEqual((row["before"], row["after"]), (original, comp[field]))
                self.assertIn(row, diff["unexpected_changes"])
                v = fix_contract.verify_fix(report, report, None, before_ir=base, after_ir=after)
                self.assertEqual((v["verdict"], v["verdict_reason"]), ("FAIL", "unexpected_changes"))

    def test_ownership_normalization_ignores_only_outer_whitespace(self) -> None:
        base = _good_ir()
        after = copy.deepcopy(base)
        comp = after["pcb"]["components"][0]
        comp["board_uuid"] = f"  {comp['board_uuid']}  "
        comp["raw_board_uuid"] = f"\t{comp['raw_board_uuid']}\n"
        diff = fix_contract.semantic_diff(base, after)
        self.assertEqual(diff["changes"], [])
        self.assertEqual(diff["unexpected_changes"], [])

        blanked = copy.deepcopy(base)
        target = blanked["pcb"]["components"][0]
        target["raw_board_uuid"] = "   "
        diff2 = fix_contract.semantic_diff(base, blanked)
        self.assertTrue(any(
            c.get("field") == "raw_board_uuid"
            and c.get("semantic_key") == f"pcb:{target['pcb_uuid']}:components:{target['id']}"
            for c in diff2["unexpected_changes"]
        ))

    def test_geometry_whitelist_does_not_exempt_outline_ownership_change(self) -> None:
        base = _good_ir()
        after = copy.deepcopy(base)
        outline = after["pcb"]["board_outlines"][0]
        outline["board_uuid"] = "v022-other-board"
        key = f"pcb:{outline['pcb_uuid']}:outlines:{outline['id']}"
        geometry_only = [{"semantic_key": key, "fields": ["geometry"]}]
        diff = fix_contract.semantic_diff(base, after, allowed_changes=geometry_only)
        self.assertEqual(
            {(c["semantic_key"], c["field"]) for c in diff["unexpected_changes"]},
            {(key, "board_uuid")},
        )
        v = fix_contract.verify_fix(
            run_rules(base), run_rules(base), None,
            before_ir=base, after_ir=after, allowed_changes=geometry_only,
        )
        self.assertEqual((v["verdict"], v["verdict_reason"]), ("FAIL", "unexpected_changes"))

        explicit = fix_contract.semantic_diff(
            base, after, allowed_changes=[{"semantic_key": key, "fields": ["board_uuid"]}],
        )
        self.assertEqual(explicit["unexpected_changes"], [])
        self.assertEqual(
            {(c["semantic_key"], c["field"]) for c in explicit["changes"]},
            {(key, "board_uuid")},
        )


class NonFiniteNumericTest(unittest.TestCase):
    """非有限坐标/嵌套数值必须记录差异，verify_fix 明确 INCONCLUSIVE。"""

    def _assert_nonfinite_case(
        self, after: dict, category: str, field: str, description: str
    ) -> None:
        base = _good_ir()
        report = run_rules(base)
        diff = fix_contract.semantic_diff(base, after)
        rows = [
            c for c in diff["changes"]
            if c.get("category") == category and c.get("field") == field and c.get("non_finite") is True
        ]
        self.assertTrue(rows, f"{description}: non-finite field change not recorded: {diff['changes']}")
        self.assertTrue(
            any(c.get("non_finite") for c in diff["unexpected_changes"]),
            f"{description}: non-finite change must be reported as unexpected",
        )
        self.assertTrue(diff["non_finite_inputs"], f"{description}: no non-finite input diagnostics")
        self.assertTrue(
            any(x["side"] == "after" and isinstance(x.get("path"), str) for x in diff["non_finite_inputs"])
        )

        v = fix_contract.verify_fix(report, report, None, before_ir=base, after_ir=after)
        self.assertEqual(v["verdict"], "INCONCLUSIVE", description)
        self.assertEqual(v["verdict_reason"], "non_finite_numeric", description)
        self.assertEqual(v["verification_error"], "non_finite_numeric", description)
        self.assertNotIn(v["verdict"], ("PASS", "PASS_WITH_REMAINING"))
        self.assertTrue(v["non_finite_inputs"])
        self.assertTrue(any(
            c.get("category") == category and c.get("field") == field and c.get("non_finite") is True
            for c in v["semantic_changes"]
        ))
        self.assertTrue(v["non_finite_changes"])

    def test_non_finite_direct_and_nested_fields(self) -> None:
        nan, inf = float("nan"), float("inf")
        cases = []

        after = _good_ir()
        after["pcb"]["components"][0]["x_mm"] = nan
        cases.append(("component_x_nan", after, "components", "x_mm"))

        after = _good_ir()
        after["pcb"]["components"][0]["angle"] = nan
        cases.append(("component_angle_nan", after, "components", "angle"))

        after = _good_ir()
        after["pcb"]["pads"][0]["center_x_mm"] = inf
        cases.append(("pad_center_inf", after, "pads", "center_x_mm"))

        after = _good_ir()
        after["pcb"]["tracks"][0]["width_mm"] = -inf
        cases.append(("track_width_neg_inf", after, "tracks", "width_mm"))

        after = _good_ir()
        after["pcb"]["silkscreens"][0]["x_mm"] = nan
        cases.append(("silkscreen_x_nan", after, "silkscreens", "x_mm"))

        after = _good_ir()
        after["pcb"]["components"][0]["attrs"]["__v022_probe__"] = [1.0, {"deep": (nan, inf)}]
        cases.append(("component_attrs_nested", after, "components", "attrs"))

        after = _good_ir()
        after["schematics"]["components"][0]["rotation"] = nan
        cases.append(("schematic_rotation_nan", after, "components", "rotation"))

        after = _good_ir()
        after["pcb"]["board_outlines"][0]["geometry"]["points_mm"][1][1] = nan
        cases.append(("outline_geometry_nested", after, "outlines", "geometry"))

        for description, after, category, field in cases:
            with self.subTest(case=description):
                self._assert_nonfinite_case(after, category, field, description)

    def test_field_differ_handles_non_finite_without_relying_on_nan_truthiness(self) -> None:
        nan, inf = float("nan"), float("inf")
        self.assertTrue(fix_contract._field_differ("x_mm", nan, nan))
        self.assertTrue(fix_contract._field_differ("x_mm", inf, inf))
        self.assertTrue(fix_contract._field_differ("x_mm", -inf, 0.0))
        self.assertTrue(fix_contract._field_differ("angle", nan, nan))
        self.assertTrue(fix_contract._field_differ("x_mm", "NaN", 0.0))
        self.assertTrue(fix_contract._field_differ("x_mm", "inf", 0.0))
        shared = {"points": [nan, {"v": -inf}]}
        # 同一对象引用时 Python 容器相等会短路；非有限检测仍须递归发现并返回 True。
        self.assertTrue(fix_contract._field_differ("attrs", shared, shared))
        self.assertFalse(fix_contract._field_differ("x_mm", 1.0, 1.0 + fix_contract.GEOM_TOL_MM / 2))

    def test_same_non_finite_payload_on_both_sides_is_inconclusive(self) -> None:
        base = _good_ir()
        base["pcb"]["components"][0]["attrs"]["__v022_nan__"] = [float("nan"), {"v": float("inf")}]
        after = copy.deepcopy(base)
        diff = fix_contract.semantic_diff(base, after)
        self.assertTrue(any(c.get("field") == "attrs" and c.get("non_finite") for c in diff["changes"]))
        self.assertEqual({x["side"] for x in diff["non_finite_inputs"]}, {"before", "after"})
        v = fix_contract.verify_fix(
            _clean_report(), _clean_report(), None, before_ir=base, after_ir=after,
        )
        self.assertEqual((v["verdict"], v["verdict_reason"]), ("INCONCLUSIVE", "non_finite_numeric"))
        self.assertEqual(v["verification_error"], "non_finite_numeric")

    def test_whitelist_cannot_turn_non_finite_input_into_pass(self) -> None:
        base = _good_ir()
        after = copy.deepcopy(base)
        comp = after["pcb"]["components"][0]
        comp["x_mm"] = float("nan")
        key = f"pcb:{comp['pcb_uuid']}:components:{comp['id']}"
        allowed = [{"semantic_key": key, "fields": ["x_mm"]}]
        diff = fix_contract.semantic_diff(base, after, allowed_changes=allowed)
        self.assertEqual(diff["unexpected_changes"], [])
        self.assertTrue(any(c.get("field") == "x_mm" and c.get("non_finite") for c in diff["changes"]))
        v = fix_contract.verify_fix(
            run_rules(base), run_rules(base), None,
            before_ir=base, after_ir=after, allowed_changes=allowed,
        )
        self.assertEqual((v["verdict"], v["verdict_reason"]), ("INCONCLUSIVE", "non_finite_numeric"))
        self.assertEqual(v["verification_error"], "non_finite_numeric")
        self.assertEqual(v["unexpected_changes"], [])

        after_string = copy.deepcopy(base)
        after_string["pcb"]["components"][0]["x_mm"] = "NaN"
        diff_string = fix_contract.semantic_diff(base, after_string, allowed_changes=allowed)
        self.assertTrue(any(c.get("non_finite") for c in diff_string["changes"]))
        v_string = fix_contract.verify_fix(
            run_rules(base), run_rules(base), None,
            before_ir=base, after_ir=after_string, allowed_changes=allowed,
        )
        self.assertEqual((v_string["verdict"], v_string["verdict_reason"]),
                         ("INCONCLUSIVE", "non_finite_numeric"))


def _part(category: str, value: str, *, manufacturer_part: str = MPN, **extra) -> dict:
    part = {
        "category": category,
        "value": value,
        "manufacturer_part": manufacturer_part,
        "source_url": "https://example.invalid/v022",
        "queried_at": "2026-12-18",
    }
    part.update(extra)
    return part


def _material_ir(*, value: str = "10F", supplier: str = "C1", designator: str = "R1") -> dict:
    def comp(cid: str) -> dict:
        return {
            "id": cid, "kind": "device", "designator": designator, "board_uuid": "b1",
            "device_uuid": "d1", "value": value, "supplier_part": supplier,
            "manufacturer_part": MPN, "attrs": {}, "embedded_attrs": {},
            "footprint_uuid": "fp1", "footprint_title": "R0603", "pcb": "PCB1",
        }

    return {
        "schematics": {"components": [comp("s1")], "pages": []},
        "pcb": {
            "components": [comp("p1")], "pads": [],
            "documents": [{"uuid": "doc1", "title": "PCB1", "board_uuid": "b1"}],
        },
        "devices": {"d1": {"attributes": {}}},
        "nets": [],
    }


class MaterialSnapshotCategoryDimensionTest(unittest.TestCase):
    """category 与显式单位矛盾 = 快照语义不可信；合法记法/哈希保持。"""

    def test_category_with_conflicting_explicit_unit_is_inconclusive(self) -> None:
        cases = [
            ("resistor", "10F", "10F"),
            ("resistor", "10 farad", "10 ohm"),
            ("capacitor", "10H", "10H"),
            ("capacitor", "10Ω", "10Ω"),
            ("capacitor", "10 ohm", "10 ohm"),
            ("inductor", "10F", "10F"),
            ("inductor", "10 farad", "10 ohm"),
        ]
        for category, material_value, design_value in cases:
            with self.subTest(category=category, material=material_value, design=design_value):
                result = evaluate_material_spec(
                    "C1", MPN, design_value, _part(category, material_value),
                )
                self.assertEqual(result["overall"], "inconclusive")
                self.assertEqual(result["reason"], "snapshot_semantic_inconsistency")
                self.assertEqual(result["value_match"], "uninterpretable")
                self.assertNotEqual(result["value_match"], "match")
                self.assertEqual(result["correspondence"], "match")

    def test_valid_notation_keeps_passing(self) -> None:
        cases = [
            ("resistor", "4.7k", "4.7kΩ", "resistance"),
            ("resistor", "4K7", "4700Ω", "resistance"),
            ("resistor", "4700Ω", "4.7kΩ", "resistance"),
            ("capacitor", "100nF", "0.1uF", "capacitance"),
            ("inductor", "10uH", "10000nH", "inductance"),
        ]
        for category, material_value, design_value, dimension in cases:
            with self.subTest(category=category, material=material_value, design=design_value):
                result = evaluate_material_spec(
                    "C1", MPN, design_value, _part(category, material_value),
                )
                self.assertEqual(result["overall"], "pass")
                self.assertEqual(result["reason"], "procurement_spec_matches_design")
                self.assertEqual(result["value_match"], "match")
                self.assertEqual(result["material_dimension"], dimension)
                self.assertEqual(result["design_dimension"], dimension)

    def test_unknown_dimensions_remain_conservative(self) -> None:
        for category in ("resistor", "capacitor", "inductor"):
            with self.subTest(category=category):
                result = evaluate_material_spec(
                    "C1", MPN, "10Ω", _part(category, "10V"),
                )
                self.assertEqual(result["overall"], "inconclusive")
                self.assertEqual(result["reason"], "value_uninterpretable")
                self.assertEqual(result["value_match"], "uninterpretable")
        unknown_category = evaluate_material_spec(
            "C1", MPN, "10000", _part("integrated_circuit", "10k"),
        )
        self.assertEqual(unknown_category["overall"], "inconclusive")
        self.assertEqual(unknown_category["reason"], "material_dimension_unverified")

    def test_snapshot_roundtrip_hash_and_repeated_evaluation_are_consistent(self) -> None:
        parts = {
            "C1": _part("resistor", "10F"),
            "C2": _part("resistor", "4K7"),
        }
        sources = [{"url": "https://example.invalid/v022", "queried_at": "2026-12-18"}]
        snap = build_snapshot(parts, sources)
        self.assertEqual(snap["snapshot_sha256"], snapshot_sha256(parts, sources))
        self.assertEqual(build_snapshot(copy.deepcopy(parts), copy.deepcopy(sources)), snap)
        raw_parts = copy.deepcopy(snap["parts"])

        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "snapshot.json"
            path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
            loaded = load_snapshot(path, expected_sha256=snap["snapshot_sha256"])
            self.assertEqual(loaded["snapshot_sha256"], snap["snapshot_sha256"])
            self.assertEqual(loaded["_verified_sha256"], snap["snapshot_sha256"])
            self.assertEqual(loaded["parts"], raw_parts)

            bad = evaluate_material_spec("C1", MPN, "10F", loaded["parts"]["C1"])
            self.assertEqual((bad["overall"], bad["reason"]),
                             ("inconclusive", "snapshot_semantic_inconsistency"))
            self.assertEqual(loaded["parts"], raw_parts)
            self.assertEqual(loaded["snapshot_sha256"], snap["snapshot_sha256"])
            again = evaluate_material_spec("C1", MPN, "10F", loaded["parts"]["C1"])
            self.assertEqual(again, bad)

            good = evaluate_material_spec("C2", MPN, "4700Ω", loaded["parts"]["C2"])
            self.assertEqual((good["overall"], good["value_match"]), ("pass", "match"))

    def test_design_test_entry_reports_snapshot_semantic_inconsistency(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            snap = build_snapshot(
                {"C1": _part("resistor", "10F")},
                [{"url": "https://example.invalid/v022", "queried_at": "2026-12-18"}],
            )
            path = Path(td) / "snapshot.json"
            path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
            spec = {"schema_version": "1.0", "tests": [{
                "id": "M1", "assert": "procurement_spec_matches_design",
                "target": {"designator": "R1"}, "material_snapshot": str(path),
            }]}
            run = run_design_tests(spec, _material_ir())
            result = run["results"][0]
            self.assertEqual(result["status"], "INCONCLUSIVE")
            self.assertEqual(result["reason"], "snapshot_semantic_inconsistency")
            self.assertEqual(result["actual"]["value_match"], "uninterpretable")
            self.assertNotEqual(run["exit_code"], 0)


def _bom_ir(components: list[dict]) -> dict:
    return {
        "schema_version": "eprj3-doctor.ir/v1",
        "project": {"name": "v022-bom", "format": "folder"},
        "schematics": {"components": components, "pages": []},
        "pcb": {
            "components": [], "pads": [], "tracks": [], "silkscreens": [],
            "documents": [], "board_outlines": [],
        },
        "devices": {"d1": {"title": "RES", "attributes": {"Supplier Part": "C210"}}},
        "nets": [],
        "parse_stats": {"documents_discovered": 1, "documents_parsed": 1, "records_recognized": 4},
    }


def _bom_comp(cid: str, designator: str, value: str) -> dict:
    return {
        "id": cid, "kind": "device", "designator": designator, "device_uuid": "d1",
        "footprint_uuid": "fp0603", "manufacturer_part": "MPN-A", "value": value,
        "file": "sch/Schematic1/P1.esch2", "line": 1, "x_mm": 0.0, "y_mm": 0.0,
    }


class BomNotationResidualTest(unittest.TestCase):
    def test_unitless_resistor_notation_stays_conservatively_split(self) -> None:
        # 无可靠器件类别上下文时，无量纲 4.7k 不得凭位号/标题猜成电阻与显式单位合并。
        ir = _bom_ir([
            _bom_comp("c1", "R1", "4.7kΩ"),
            _bom_comp("c2", "R2", "4K7"),
            _bom_comp("c3", "R3", "4700Ω"),
            _bom_comp("c4", "R4", "4.7k"),
        ])
        rows = run_rules(ir)["bom"]
        self.assertEqual(len(rows), 2)
        grouped = next(r for r in rows if "R1" in r["designators"])
        self.assertEqual(set(grouped["designators"]), {"R1", "R2", "R3"})
        self.assertEqual(grouped["quantity"], 3)
        split = next(r for r in rows if "R4" in r["designators"])
        self.assertEqual(split["designators"], ["R4"])
        self.assertEqual(split["quantity"], 1)


if __name__ == "__main__":
    unittest.main()
