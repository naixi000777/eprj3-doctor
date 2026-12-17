"""FIX-04/05/06/07 回归：物料可信缺失、词形电气单位、verify_fix 电气/物料/属性/板框语义。

这些用例以验收负向为主：
- 可信物料缺 MPN/null 时不得凭“值恰好相等”PASS；
- ohm/farad/henry 词形单位不得被剥成无量纲，未知单位不得借 category 通过；
- 真丝印修复同时偷改另一器件（或仅改属性/仅改原理图）必须 FAIL 并列出非预期变化；
- bbox 不变但板框顶点/凹多边形/闭合改变必须进入 semantic_changes 并 FAIL。
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from eprj3_doctor import fix_contract
from eprj3_doctor.apply_fix import apply_actions
from eprj3_doctor.design_tests import _assert_board_outline_unchanged, run_design_tests
from eprj3_doctor.electrical_value import compare_electrical, parse_electrical
from eprj3_doctor.material_snapshot import build_snapshot, evaluate_material_spec
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "tests" / "fixtures"
TYPEC = FIXTURES / "typec-breath-led"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"
GOOD_BOARD = FIXTURES / "good-board" / "project"

MPN = "0603WAF1002T5E"
RES_10K = "10kΩ"


def _ir(project: Path) -> dict:
    return parse_eprj3_project(project).to_dict()


def _verify_with_ir(before_ir: dict, after_ir: dict) -> dict:
    return fix_contract.verify_fix(
        run_rules(before_ir), run_rules(after_ir), None,
        before_ir=before_ir, after_ir=after_ir,
    )


class ElectricalWordUnitsRegressionTest(unittest.TestCase):
    def test_word_units_keep_dimension_unit_and_value(self) -> None:
        cases = {
            "10 ohm": ("resistance", "R", Decimal("10")),
            "10 ohms": ("resistance", "R", Decimal("10")),
            "10 farad": ("capacitance", "F", Decimal("10")),
            "10 farads": ("capacitance", "F", Decimal("10")),
            "10 henry": ("inductance", "H", Decimal("10")),
            "10 henries": ("inductance", "H", Decimal("10")),
            "10kohm": ("resistance", "R", Decimal("10000")),
            "10 kΩ": ("resistance", "R", Decimal("10000")),
            "10kohms": ("resistance", "R", Decimal("10000")),
        }
        for raw, (dimension, unit, value) in cases.items():
            with self.subTest(raw=raw):
                parsed = parse_electrical(raw, context_category="resistance")
                self.assertEqual(parsed["dimension"], dimension)
                self.assertEqual(parsed["unit"], unit)
                self.assertTrue(parsed["explicit_unit"])
                self.assertIsNone(parsed["error"])
                self.assertEqual(parsed["value"], value)
                # 显式词形量纲不得被 context_category 覆盖。
                self.assertEqual(parsed["resolved_dimension"], dimension)

    def test_word_unit_equivalences_and_conflicts(self) -> None:
        self.assertEqual(compare_electrical("10 ohm", "10 farad")["status"], "dimension_mismatch")
        self.assertEqual(compare_electrical("10 ohm", "10 henry")["status"], "dimension_mismatch")
        self.assertEqual(compare_electrical("10kohm", "10kΩ")["status"], "equal")
        self.assertEqual(compare_electrical("10kohm", "10kfarad")["status"], "dimension_mismatch")
        self.assertEqual(compare_electrical("10 farads", "10 F")["status"], "equal")
        self.assertEqual(compare_electrical("10 henries", "10 H")["status"], "equal")
        self.assertEqual(compare_electrical("10 ohms", "10 R")["status"], "equal")
        self.assertEqual(compare_electrical("10kohm", "10kohms")["status"], "equal")

    def test_ordinary_notation_no_regression(self) -> None:
        self.assertEqual(parse_electrical("10k")["dimension"], "dimensionless")
        self.assertEqual(parse_electrical("10k")["value"], Decimal("10000"))
        self.assertEqual(compare_electrical("10k", "10kΩ", context_category="resistance")["status"], "equal")
        self.assertEqual(parse_electrical("10kΩ")["dimension"], "resistance")
        self.assertEqual(parse_electrical("4K7")["dimension"], "resistance")
        self.assertEqual(parse_electrical("4K7")["value"], Decimal("4700"))
        self.assertEqual(compare_electrical("4K7", "4.7kΩ")["status"], "equal")
        self.assertEqual(parse_electrical("100nF")["dimension"], "capacitance")
        self.assertEqual(compare_electrical("100nF", "0.1uF")["status"], "equal")

    def test_unknown_units_never_become_dimensionless_context_value(self) -> None:
        for raw in ("10V", "10 watts", "10kX", "10 quux", "10volts"):
            with self.subTest(raw=raw):
                parsed = parse_electrical(raw, context_category="resistance")
                self.assertIsNone(parsed["value"])
                self.assertIsNotNone(parsed["error"])
                self.assertNotEqual(parsed["dimension"], "dimensionless")
                self.assertNotEqual(parsed.get("resolved_dimension"), "resistance")
                self.assertEqual(compare_electrical("10kΩ", raw, context_category="resistance")["status"], "invalid")
                self.assertEqual(compare_electrical(raw, "10kΩ", context_category="resistance")["status"], "invalid")

    def test_explicit_contradictory_unit_not_overridden_by_category(self) -> None:
        p = parse_electrical("10 farad", context_category="resistance")
        self.assertEqual(p["dimension"], "capacitance")
        self.assertEqual(p["resolved_dimension"], "capacitance")
        result = compare_electrical("10 farad", "10 ohm", context_category="resistance")
        self.assertEqual(result["status"], "dimension_mismatch")
        self.assertIs(result["equal"], False)


class MaterialTrustRegressionTest(unittest.TestCase):
    def _part(self, **overrides):
        part = {
            "category": "resistor", "value": RES_10K, "manufacturer_part": MPN,
            "source_url": "https://example.invalid/C25804", "queried_at": "2026-12-17",
        }
        part.update(overrides)
        return part

    def test_missing_or_null_trusted_mpn_is_inconclusive_not_pass(self) -> None:
        missing = self._part()
        missing.pop("manufacturer_part")
        for part in (missing, self._part(manufacturer_part=None), self._part(manufacturer_part="   ")):
            with self.subTest(part=part):
                r = evaluate_material_spec("C25804", MPN, RES_10K, part)
                self.assertEqual(r["overall"], "inconclusive")
                self.assertEqual(r["reason"], "trusted_manufacturer_part_missing")
                self.assertEqual(r["correspondence"], "unknown")
                self.assertEqual(r["compare_status"], "equal")
                self.assertIsNone(r["trusted_manufacturer_part"])
                self.assertEqual(r["evidence"][0]["kind"], "material_spec")
                self.assertEqual(r["evidence"][0]["trusted_manufacturer_part"], None)
                self.assertIsNotNone(r["evidence"][0]["source_url"])

    def test_design_missing_mpn_is_inconclusive_even_if_trusted_exists_or_both_missing(self) -> None:
        r = evaluate_material_spec("C25804", None, RES_10K, self._part())
        self.assertEqual(r["overall"], "inconclusive")
        self.assertEqual(r["reason"], "manufacturer_part_missing")
        both_missing = self._part(manufacturer_part=None)
        r2 = evaluate_material_spec("C25804", "", RES_10K, both_missing)
        self.assertEqual(r2["overall"], "inconclusive")
        self.assertEqual(r2["reason"], "manufacturer_part_missing")
        no_part = evaluate_material_spec("C999", MPN, RES_10K, None)
        self.assertEqual(no_part["overall"], "inconclusive")
        self.assertEqual(no_part["reason"], "no_trusted_source_for_supplier")

    def test_only_sufficient_matching_evidence_passes(self) -> None:
        ok = evaluate_material_spec("C25804", MPN, RES_10K, self._part())
        self.assertEqual(ok["overall"], "pass")
        self.assertEqual(ok["reason"], "procurement_spec_matches_design")
        self.assertEqual(ok["correspondence"], "match")
        self.assertEqual(ok["value_match"], "match")
        mismatch = evaluate_material_spec("C25804", "OTHER-MPN", RES_10K, self._part())
        self.assertEqual(mismatch["overall"], "fail")
        self.assertEqual(mismatch["reason"], "supplier_manufacturer_mismatch")
        wrong_value = evaluate_material_spec("C25804", MPN, RES_10K, self._part(value="100kΩ"))
        self.assertEqual(wrong_value["overall"], "fail")
        self.assertEqual(wrong_value["reason"], "material_value_mismatch")

    def test_category_conflicting_with_explicit_word_unit_is_inconclusive(self) -> None:
        r = evaluate_material_spec("C25804", MPN, "10 ohm", self._part(category="resistor", value="10 farad"))
        self.assertEqual(r["overall"], "inconclusive")
        self.assertEqual(r["reason"], "snapshot_semantic_inconsistency")
        self.assertEqual(r["compare_status"], "dimension_mismatch")
        self.assertEqual(r["value_match"], "uninterpretable")
        self.assertEqual(r["material_dimension"], "capacitance")
        self.assertEqual(r["design_dimension"], "resistance")

    def test_rel_tol_forwarded_to_shared_comparator(self) -> None:
        part = self._part(category="capacitor", value="100pF")
        self.assertEqual(evaluate_material_spec("C1", MPN, "100.5pF", part, rel_tol=0.01)["overall"], "pass")
        self.assertEqual(evaluate_material_spec("C1", MPN, "100.5pF", part)["overall"], "fail")
        self.assertEqual(evaluate_material_spec("C1", MPN, "110pF", part, rel_tol=0.01)["overall"], "fail")

    def test_design_assertion_uses_shared_trust_semantics_end_to_end(self) -> None:
        ir = _ir(TYPEC)
        with tempfile.TemporaryDirectory() as td:
            def spec_for(part: dict) -> dict:
                snap = build_snapshot({"C25804": part}, [{"url": "https://example.invalid/C25804", "queried_at": "2026-12-17"}])
                path = Path(td) / "snapshot.json"
                path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
                return {"schema_version": "1.0", "tests": [{
                    "id": "P1", "assert": "procurement_spec_matches_design",
                    "target": {"designator": "R2"}, "material_snapshot": str(path),
                }]}

            base = {"category": "resistor", "value": RES_10K,
                    "source_url": "https://example.invalid/C25804", "queried_at": "2026-12-17"}
            for part in (dict(base), {**base, "manufacturer_part": None}):
                with self.subTest(part=part):
                    r = run_design_tests(spec_for(part), ir)["results"][0]
                    self.assertEqual(r["status"], "INCONCLUSIVE")
                    self.assertEqual(r["reason"], "trusted_manufacturer_part_missing")
                    self.assertEqual(r["evidence"][0]["kind"], "material_spec")
            ok = run_design_tests(spec_for({**base, "manufacturer_part": MPN}), ir)["results"][0]
            self.assertEqual(ok["status"], "PASS")


class VerifyFixSemanticRegressionTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.before_ir = _ir(TYPEC)
        self.before_report = run_rules(self.before_ir)
        actions = [
            a for a in fix_contract.suggest_fixes(self.before_report, self.before_ir)
            if a["risk_level"] == "safe" and a["action"] == "move_silkscreen"
        ]
        self.assertEqual(len(actions), 9, "typec fixture 应产出 9 个真实安全丝印平移")
        self.fixed_dir = self.tmp / "fixed"
        result = apply_actions(TYPEC, actions, out_dir=self.fixed_dir, backend="text")
        self.assertEqual(len(result["applied"]), len(actions))
        self.after_ir = _ir(self.fixed_dir)
        self.after_report = run_rules(self.after_ir)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    @staticmethod
    def _r2(ir: dict, side: str) -> dict:
        comps = ir["pcb" if side == "pcb" else "schematics"]["components"]
        return next(c for c in comps if c.get("designator") == "R2")

    def test_real_silk_fix_still_passes_without_unexpected_changes(self) -> None:
        v = fix_contract.verify_fix(
            self.before_report, self.after_report, None,
            before_ir=self.before_ir, after_ir=self.after_ir,
        )
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verdict_reason"], "resolved_clean")
        self.assertEqual(v["unexpected_changes"], [])
        self.assertTrue(v["fix_performed"])
        self.assertEqual(len(v["resolved"]), 9)
        self.assertFalse(any(ch.get("category") == "components" for ch in v["semantic_changes"]))
        self.assertEqual(v["verification_scope"]["semantic_projection_version"], fix_contract.SEMANTIC_PROJECTION_VERSION)

    def test_true_fix_plus_value_mpn_tamper_fails_and_lists_r2(self) -> None:
        after = copy.deepcopy(self.after_ir)
        pcb_r2, sch_r2 = self._r2(after, "pcb"), self._r2(after, "sch")
        pcb_r2.update({"value": "100kΩ", "manufacturer_part": "ATTACKER-PART"})
        pcb_r2["attrs"].update({"Value": "100kΩ", "Manufacturer Part": "ATTACKER-PART"})
        sch_r2.update({"value": "1MΩ", "manufacturer_part": "ATTACKER-PART"})
        sch_r2["attrs"].update({"Value": "1MΩ", "Manufacturer Part": "ATTACKER-PART"})
        v = fix_contract.verify_fix(
            self.before_report, run_rules(after), None,
            before_ir=self.before_ir, after_ir=after,
        )
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "unexpected_changes")
        self.assertTrue(v["fix_performed"])
        self.assertEqual(len(v["resolved"]), 9)
        unexpected = v["unexpected_changes"]
        pcb_ids = {pcb_r2["id"]}
        sch_ids = {sch_r2["id"]}
        self.assertTrue(any(c["object_id"] in pcb_ids and c["field"] == "value" for c in unexpected))
        self.assertTrue(any(c["object_id"] in pcb_ids and c["field"] == "manufacturer_part" for c in unexpected))
        self.assertTrue(any(c["object_id"] in pcb_ids and c["field"] == "attrs" for c in unexpected))
        self.assertTrue(any(c["object_id"] in sch_ids and c["field"] == "value" for c in unexpected))
        self.assertTrue(any(c["object_id"] in sch_ids and c["field"] == "attrs" for c in unexpected))
        # R2 同时应在 schematic 电气守护中可见（守护并不弱于 semantic_diff）。
        guard_changed = {
            c["object_id"] for c in v["sch_electrical_changes"]
            if c.get("category") == "component" and "value" in (c.get("fields") or [])
        }
        self.assertIn(sch_r2["id"], guard_changed)

    def test_true_fix_plus_source_file_r2_tamper_fails_without_new_findings(self) -> None:
        tampered = self.tmp / "fixed-tampered"
        shutil.copytree(self.fixed_dir, tampered)
        for rel in ("pcb/PCB1.epcb2", "sch/Schematic1/P1.esch2"):
            p = tampered / rel
            text = p.read_text(encoding="utf-8")
            text = text.replace('"value":"0603WAF1002T5E"', '"value":"ATTACKER-PART"')
            text = text.replace('"key":"Value","value":"10k\\u03a9"', '"key":"Value","value":"100k\\u03a9"')
            text = text.replace('"key":"Value","value":"10kΩ"', '"key":"Value","value":"100kΩ"')
            p.write_text(text, encoding="utf-8")
        after_ir = _ir(tampered)
        after_report = run_rules(after_ir)
        # 攻击保持规则告警归零，只能由语义投影拦截。
        self.assertEqual(after_report["summary"]["total_findings"], 0)
        v = fix_contract.verify_fix(
            self.before_report, after_report, None,
            before_ir=self.before_ir, after_ir=after_ir,
        )
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "unexpected_changes")
        self.assertEqual(v["new"], [])
        self.assertEqual(len(v["resolved"]), 9)
        pcb_id = self._r2(after_ir, "pcb")["id"]
        sch_id = self._r2(after_ir, "sch")["id"]
        fields_by_id = {(c["object_id"], c["field"]) for c in v["unexpected_changes"]}
        for oid in (pcb_id, sch_id):
            self.assertIn((oid, "value"), fields_by_id)
            self.assertIn((oid, "manufacturer_part"), fields_by_id)
            self.assertIn((oid, "attrs"), fields_by_id)

    def test_attribute_only_tamper_is_detected_on_pcb_and_embedded_attrs(self) -> None:
        for side_field in ("attrs", "embedded_attrs"):
            with self.subTest(field=side_field):
                after = copy.deepcopy(self.after_ir)
                r2 = self._r2(after, "pcb")
                if side_field == "attrs":
                    r2["attrs"]["Manufacturer Part"] = "ATTACKER-PART"
                else:
                    r2["embedded_attrs"]["Hidden Malicious Attr"] = "tampered"
                v = _verify_with_ir(self.before_ir, after)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(any(
                    c.get("category") == "components" and c.get("object_id") == r2["id"] and c.get("field") == side_field
                    for c in v["unexpected_changes"]
                ))

    def test_schematic_only_tamper_is_detected_by_guard_and_diff(self) -> None:
        after = copy.deepcopy(self.after_ir)
        r2 = self._r2(after, "sch")
        r2["value"] = "100kΩ"
        r2["attrs"]["Value"] = "100kohm"
        v = _verify_with_ir(self.before_ir, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any(
            c.get("category") == "components" and c.get("object_id") == r2["id"] and c.get("field") == "value"
            for c in v["unexpected_changes"]
        ))
        guarded = [c for c in v["unverified_electrical_changes"] + v["sch_electrical_changes"]
                   if c.get("category") == "component" and c.get("object_id") == r2["id"]]
        self.assertTrue(guarded)
        self.assertTrue(any("value" in (c.get("fields") or []) for c in guarded if c.get("change") == "modified"))

    def test_supplier_part_and_name_changes_are_not_blind(self) -> None:
        for side in ("pcb", "sch"):
            for field, new_value in (("supplier_part", "C-ATTACK"), ("name", "ATTACKER-NAME")):
                with self.subTest(side=side, field=field):
                    after = copy.deepcopy(self.after_ir)
                    r2 = self._r2(after, side)
                    r2[field] = new_value
                    diff = fix_contract.semantic_diff(self.before_ir, after)
                    self.assertTrue(any(
                        c.get("category") == "components" and c.get("object_id") == r2["id"] and c.get("field") == field
                        for c in diff["unexpected_changes"]
                    ))

    def test_device_library_tamper_reflected_in_effective_identity_projection(self) -> None:
        base = _ir(GOOD_BOARD)
        r2 = self._r2(base, "pcb")
        device_uuid = r2["device_uuid"]
        self.assertIn(device_uuid, base["devices"])
        # 本用例专门验证器件库被篡改时有效身份投影会变化；部分样例把采购身份
        # 显式写在实例上（实例 ATTR 优先于器件库），先在内存中移除实例覆盖并
        # 为器件库补齐基准身份，避免测试因样例身份来源不同而失去区分力。
        for field in ("value", "manufacturer_part", "supplier_part"):
            r2.pop(field, None)
        for attr_field in ("attrs", "embedded_attrs"):
            attrs = r2.get(attr_field)
            if isinstance(attrs, dict):
                for key in ("Value", "Manufacturer Part", "Supplier Part"):
                    attrs.pop(key, None)
        lib_attrs = base["devices"][device_uuid].setdefault("attributes", {})
        lib_attrs["Value"] = RES_10K
        lib_attrs["Manufacturer Part"] = MPN
        lib_attrs["Supplier Part"] = "C25804"

        after = copy.deepcopy(base)
        after["devices"][device_uuid]["attributes"]["Value"] = "100kΩ"
        after["devices"][device_uuid]["attributes"]["Manufacturer Part"] = "ATTACKER-PART"
        diff = fix_contract.semantic_diff(base, after)
        self.assertTrue(any(
            c.get("category") == "components" and c.get("object_id") == r2["id"]
            and c.get("field") == "effective_identity"
            for c in diff["unexpected_changes"]
        ))
        self.assertEqual(_verify_with_ir(base, after)["verdict"], "FAIL")

    def test_semantic_equivalent_units_whitespace_empty_and_key_order_do_not_false_fail(self) -> None:
        after = copy.deepcopy(self.after_ir)
        pcb_r2 = self._r2(after, "pcb")
        pcb_r2["value"] = "10000 ohm"
        pcb_r2["manufacturer_part"] = f"  {MPN}  "
        pcb_r2["supplier_part"] = " C25804 "
        pcb_r2["attrs"]["Value"] = "10kohm"
        pcb_r2["attrs"]["Manufacturer Part"] = f" {MPN} "
        pcb_r2["attrs"]["Empty Placeholder"] = ""
        pcb_r2["attrs"]["Null Placeholder"] = None
        # JSON 内嵌文本的键序/空白变化不应被误报。
        original_device_name = json.loads(pcb_r2["embedded_attrs"]["DeviceName"])
        reordered = {k: original_device_name[k] for k in reversed(list(original_device_name))}
        pcb_r2["embedded_attrs"]["DeviceName"] = json.dumps(reordered, separators=(",", ":"), ensure_ascii=False)
        pcb_r2["embedded_attrs"]["Blank Placeholder"] = "   "
        diff = fix_contract.semantic_diff(self.after_ir, after)
        self.assertEqual(diff["changes"], [])
        self.assertEqual(diff["unexpected_changes"], [])
        v = _verify_with_ir(self.before_ir, after)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["unexpected_changes"], [])

    def test_nested_attrs_whitelist_and_semantic_diff_api_version(self) -> None:
        after = copy.deepcopy(self.after_ir)
        r2 = self._r2(after, "pcb")
        r2["attrs"]["Value"] = "100kΩ"
        blocked = fix_contract.semantic_diff(self.after_ir, after)
        self.assertTrue(any(c.get("field") == "attrs" for c in blocked["unexpected_changes"]))
        allowed = fix_contract.semantic_diff(
            self.after_ir, after,
            allowed_changes=[{"object_id": r2["id"], "fields": ["attrs.Value"]}],
        )
        self.assertEqual(allowed["unexpected_changes"], [])


class OutlineGeometryRegressionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.base = _ir(GOOD_BOARD)
        self.report = run_rules(self.base)

    def test_single_vertex_move_with_same_bbox_is_detected(self) -> None:
        after = copy.deepcopy(self.base)
        outline = after["pcb"]["board_outlines"][0]
        old_bbox = [outline[k] for k in ("min_x_mm", "min_y_mm", "max_x_mm", "max_y_mm")]
        outline["geometry"]["points_mm"][0][0] = 10.0
        self.assertEqual(old_bbox, [outline[k] for k in ("min_x_mm", "min_y_mm", "max_x_mm", "max_y_mm")])
        diff = fix_contract.semantic_diff(self.base, after)
        changes = [c for c in diff["changes"] if c.get("category") == "outlines"]
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["field"], "geometry")
        self.assertTrue(diff["unexpected_changes"])
        v = fix_contract.verify_fix(self.report, run_rules(after), None, before_ir=self.base, after_ir=after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "unexpected_changes")
        self.assertTrue(any(c.get("category") == "outlines" for c in v["semantic_changes"]))
        design = _assert_board_outline_unchanged(
            {"id": "T", "assert": "board_outline_unchanged"},
            {"before_snapshot": {"outlines": copy.deepcopy(self.base["pcb"]["board_outlines"])}, "after_ir": after},
        )
        self.assertEqual(design["status"], "FAIL")
        self.assertEqual(design["reason"], "outline_geometry_changed")

    def test_concave_polygon_with_identical_bbox_is_detected(self) -> None:
        after = copy.deepcopy(self.base)
        outline = after["pcb"]["board_outlines"][0]
        x1, y1, x2, y2 = (outline[k] for k in ("min_x_mm", "min_y_mm", "max_x_mm", "max_y_mm"))
        outline["geometry"] = {
            "kind": "polyline",
            "closed": True,
            "commands": ["M", "L", "L", "L", "L", "Z"],
            "points_mm": [[x1, y1], [x2, y1], [(x1 + x2) / 2, (y1 + y2) / 2], [x2, y2], [x1, y2], [x1, y1]],
        }
        self.assertEqual([outline[k] for k in ("min_x_mm", "min_y_mm", "max_x_mm", "max_y_mm")], [x1, y1, x2, y2])
        diff = fix_contract.semantic_diff(self.base, after)
        self.assertTrue(any(c.get("category") == "outlines" and c.get("field") == "geometry" for c in diff["changes"]))
        self.assertEqual(_verify_with_ir(self.base, after)["verdict"], "FAIL")
        design = _assert_board_outline_unchanged(
            {"id": "T", "assert": "board_outline_unchanged"},
            {"before_snapshot": {"outlines": copy.deepcopy(self.base["pcb"]["board_outlines"])}, "after_ir": after},
        )
        self.assertEqual(design["status"], "FAIL")
        self.assertEqual(design["reason"], "outline_geometry_changed")

    def test_outline_tolerance_and_closed_flag(self) -> None:
        tiny = copy.deepcopy(self.base)
        tiny["pcb"]["board_outlines"][0]["geometry"]["points_mm"][0][0] += 0.0005
        self.assertFalse(any(c.get("category") == "outlines" for c in fix_contract.semantic_diff(self.base, tiny)["changes"]))
        big = copy.deepcopy(self.base)
        big["pcb"]["board_outlines"][0]["geometry"]["points_mm"][0][0] += 0.002
        self.assertTrue(any(c.get("category") == "outlines" for c in fix_contract.semantic_diff(self.base, big)["changes"]))
        opened = copy.deepcopy(self.base)
        opened["pcb"]["board_outlines"][0]["geometry"]["closed"] = False
        self.assertTrue(any(c.get("category") == "outlines" for c in fix_contract.semantic_diff(self.base, opened)["changes"]))


if __name__ == "__main__":
    unittest.main()
