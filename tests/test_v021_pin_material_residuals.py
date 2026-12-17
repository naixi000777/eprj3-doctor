# -*- coding: utf-8 -*-
"""v0.2.1 残余回归：堆叠引脚完整状态聚合/已确认冲突优先级/未知量纲可信判定。

覆盖 R02（同一逻辑引脚多物理记录吞掉歧义/NC/无网络源）、R07（歧义焊盘
降级同器件另一引脚的已确认错接）与 R05（可信快照未知类别把无量纲数值
直接 PASS）。全部使用自包含合成 IR / 临时快照，不依赖外部证据。
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.material_snapshot import build_snapshot, evaluate_material_spec
from eprj3_doctor.pin_topology import extract_pin_nets, sch_pcb_pin_net_consistency


def _pin_ir(records, pads, *, designator="J2", board="b1"):
    """构造合成 IR。

    records: [{"num": "1", "nets": ["A"], "nc": False}, ...]，每条记录是一个物理
    引脚；同 num 多条记录即堆叠/重复编号。nets 多个名字在同一坐标表示该节点
    有多个网络源（歧义）。pads: {num: net | [net, ...]}，列表表示同号多焊盘。
    """
    pins, labels = [], []
    for idx, rec in enumerate(records):
        num = str(rec.get("num", "1"))
        x = float(idx * 10 + 1)
        pins.append({
            "component_id": "s1", "designator": designator, "pin_number": num,
            "x_raw": x, "y_raw": 0.0, "nc": bool(rec.get("nc", False)),
        })
        for name in rec.get("nets", []):
            labels.append({"net_name": name, "x_raw": x, "y_raw": 0.0})
    page = {"uuid": "pg1", "title": "P1", "pins": pins, "wire_lines": [], "net_labels": labels, "ports": []}
    sch_comp = {"id": "s1", "kind": "device", "designator": designator, "board_uuid": board, "page_uuid": "pg1"}
    pcb_comp = {"id": "p1", "designator": designator, "board_uuid": board}
    pad_list = []
    for num, values in pads.items():
        if isinstance(values, (list, tuple)):
            nets = list(values)
        else:
            nets = [values]
        for idx, net in enumerate(nets):
            pad_list.append({"id": f"p1:{num}:{idx}", "component_id": "p1", "num": str(num), "net_name": net})
    return {
        "schematics": {"components": [sch_comp], "pages": [page]},
        "pcb": {
            "components": [pcb_comp], "pads": pad_list,
            "documents": [{"uuid": board, "title": "PCB1", "board_uuid": board}],
        },
        "devices": {}, "nets": [],
    }


def _slot(records):
    pn = extract_pin_nets(_pin_ir(records, {"1": "A"}))
    return pn["pin_nets_by_component"]["s1"]["1"]


class StackedPinAggregationTest(unittest.TestCase):
    def test_pure_states_remain_legacy_semantics(self):
        # 纯 resolved（含相同网络重复物理记录）仍 resolved。
        self.assertEqual(_slot([{"nets": ["A"]}]), {"net": "A", "status": "resolved"})
        self.assertEqual(_slot([{"nets": ["A"]}, {"nets": ["A"]}]), {"net": "A", "status": "resolved"})
        # 纯 nc 仍 nc。
        self.assertEqual(_slot([{"nc": True}]), {"net": None, "status": "nc"})
        self.assertEqual(_slot([{"nc": True}, {"nc": True}]), {"net": None, "status": "nc"})
        # 纯 no_net_source 保持无网络源。
        self.assertEqual(_slot([{}]), {"net": None, "status": "no_net_source"})

    def test_multi_net_or_ambiguous_is_ambiguous_with_sorted_candidates(self):
        r = _slot([{"nets": ["B"]}, {"nets": ["A"]}])
        self.assertEqual((r["status"], r["net"], r["candidates"]), ("ambiguous_net", None, ["A", "B"]))
        r2 = _slot([{"nets": ["B", "A"]}])
        self.assertEqual((r2["status"], r2["net"], r2["candidates"]), ("ambiguous_net", None, ["A", "B"]))
        # 一个歧义观察 + 一个 resolved：歧义优先，候选为并集，顺序无关。
        for records in (
            [{"nets": ["A"]}, {"nets": ["A", "B"]}],
            [{"nets": ["A", "B"]}, {"nets": ["A"]}],
            [{"nets": ["A", "B"]}, {"nets": ["C"]}],
            [{"nets": ["C"]}, {"nets": ["A", "B"]}],
        ):
            with self.subTest(records=records):
                one = _slot(records)
                rev = _slot(list(reversed(records)))
                self.assertEqual(one, rev)
                self.assertEqual(one["status"], "ambiguous_net")
                self.assertIsNone(one["net"])
                self.assertNotIn("resolved", one["status"])
                self.assertEqual(one["candidates"], sorted(set(one["candidates"])))
                self.assertIn("A", one["candidates"])
                self.assertIn("B", one["candidates"])

    def test_resolved_plus_no_net_source_never_washes_into_resolved(self):
        for records in (
            [{"nets": ["A"]}, {}],
            [{}, {"nets": ["A"]}],
        ):
            with self.subTest(records=records):
                one = _slot(records)
                rev = _slot(list(reversed(records)))
                self.assertEqual(one, rev)
                self.assertEqual(one["status"], "ambiguous_net")
                self.assertIsNone(one["net"])
                self.assertEqual(one["candidates"], ["A"])
                self.assertFalse(one.get("state_conflict", False))
                self.assertEqual(one["statuses"], ["no_net_source", "resolved"])

    def test_nc_with_nonempty_net_is_internal_conflict_and_never_resolved(self):
        cases = [
            [{"nets": ["A"]}, {"nc": True}],
            [{"nc": True}, {"nets": ["A"]}],
            [{"nets": ["A", "B"]}, {"nc": True}],
        ]
        for records in cases:
            with self.subTest(records=records):
                one = _slot(records)
                rev = _slot(list(reversed(records)))
                self.assertEqual(one, rev)
                self.assertNotEqual(one["status"], "resolved")
                self.assertEqual(one["status"], "ambiguous_net")
                self.assertIsNone(one["net"])
                self.assertTrue(one["state_conflict"])
                self.assertEqual(one["conflict"], "nc_with_net")
                self.assertEqual(one["candidates"], sorted(set(one["candidates"])))
                self.assertIn("A", one["candidates"])

    def test_nc_plus_no_source_and_nc_plus_ambiguous_not_pure(self):
        one = _slot([{"nc": True}, {}])
        rev = _slot([{}, {"nc": True}])
        self.assertEqual(one, rev)
        self.assertEqual(one["status"], "ambiguous_net")
        self.assertFalse(one.get("state_conflict", False))
        self.assertEqual(one["statuses"], ["nc", "no_net_source"])
        both = _slot([{"nc": True}, {"nets": ["A", "B"]}])
        self.assertEqual(both["status"], "ambiguous_net")
        self.assertTrue(both["state_conflict"])
        self.assertEqual(both["candidates"], ["A", "B"])

    def test_legacy_by_designator_matches_component_view(self):
        pn = extract_pin_nets(_pin_ir([{"nets": ["A"]}, {"nets": ["A", "B"]}], {"1": "A"}))
        self.assertEqual(pn["pin_nets"]["J2"]["1"], pn["pin_nets_by_component"]["s1"]["1"])
        self.assertEqual(pn["pin_nets_by_component"]["s1"]["1"]["status"], "ambiguous_net")


class PinNetConflictPriorityTest(unittest.TestCase):
    def _result(self, records, pads):
        ir = _pin_ir(records, pads)
        return ir, sch_pcb_pin_net_consistency(ir, "J2")

    def test_resolved_plus_ambiguous_is_inconclusive_partial_both_orders(self):
        for records in (
            [{"nets": ["A"]}, {"nets": ["A", "B"]}],
            [{"nets": ["A", "B"]}, {"nets": ["A"]}],
        ):
            with self.subTest(records=records):
                _, r = self._result(records, {"1": "A"})
                self.assertEqual(r["overall"], "inconclusive")
                self.assertEqual(r["reason"], "insufficient_pin_net_evidence")
                self.assertEqual(r["coverage_status"], "partial")
                self.assertEqual(r["mismatch_count"], 0)
                self.assertEqual(r["inconclusive_count"], 1)
                self.assertEqual(r["confirmed_mismatches"], [])
                pin = r["pins"][0]
                self.assertEqual((pin["status"], pin["sch_status"]), ("inconclusive", "ambiguous_net"))
                self.assertEqual(pin["sch_candidates"], ["A", "B"])

    def test_internal_nc_conflict_forces_mismatch_even_if_pcb_matches_or_is_ambiguous(self):
        for records in (
            [{"nets": ["A"]}, {"nc": True}],
            [{"nc": True}, {"nets": ["A"]}],
        ):
            for pads in ({"1": "A"}, {"1": ["A", "B"]}):
                with self.subTest(records=records, pads=pads):
                    _, r = self._result(records, pads)
                    self.assertEqual(r["overall"], "mismatch")
                    self.assertEqual(r["reason"], "confirmed_pin_net_mismatch")
                    self.assertEqual(r["coverage_status"], "partial")
                    self.assertGreaterEqual(r["mismatch_count"], 1)
                    self.assertEqual(len(r["internal_conflicts"]), 1)
                    self.assertEqual(r["confirmed_mismatches"][0]["conflict"], "internal_pin_state_conflict")
                    self.assertEqual(r["pins"][0]["status"], "mismatch")
                    self.assertTrue(r["pins"][0]["mismatch"])

    def test_no_net_source_plus_resolved_not_consistent_or_full(self):
        for records in (
            [{"nets": ["A"]}, {}],
            [{}, {"nets": ["A"]}],
        ):
            with self.subTest(records=records):
                _, r = self._result(records, {"1": "A"})
                self.assertNotEqual(r["overall"], "consistent")
                self.assertNotEqual(r["coverage_status"], "full")
                self.assertEqual(r["overall"], "inconclusive")
                self.assertEqual(r["coverage_status"], "partial")
                self.assertEqual(r["mismatch_count"], 0)
                self.assertEqual(r["inconclusive_count"], 1)
                pin = r["pins"][0]
                self.assertEqual((pin["status"], pin["sch_status"]), ("inconclusive", "ambiguous_net"))
                self.assertEqual(pin["sch_candidates"], ["A"])

    def test_pure_resolved_and_pure_nc_can_still_be_consistent_full(self):
        _, resolved = self._result([{"nets": ["A"]}, {"nets": ["A"]}], {"1": "A"})
        self.assertEqual((resolved["overall"], resolved["reason"], resolved["coverage_status"]),
                         ("consistent", "pin_net_consistent", "full"))
        self.assertEqual((resolved["mismatch_count"], resolved["inconclusive_count"]), (0, 0))
        self.assertEqual(resolved["pins"][0]["status"], "consistent")
        _, nc = self._result([{"nc": True}, {"nc": True}], {"1": None})
        self.assertEqual((nc["overall"], nc["coverage_status"]), ("consistent", "full"))
        self.assertEqual(nc["pins"][0]["status"], "nc")

    def test_multiple_resolved_nets_is_ambiguous_inconclusive_partial(self):
        for records in (
            [{"nets": ["A"]}, {"nets": ["B"]}],
            [{"nets": ["B"]}, {"nets": ["A"]}],
        ):
            with self.subTest(records=records):
                _, r = self._result(records, {"1": "A"})
                self.assertEqual(r["overall"], "inconclusive")
                self.assertEqual(r["coverage_status"], "partial")
                self.assertEqual(r["mismatch_count"], 0)
                self.assertNotEqual(r["overall"], "consistent")
                pin = r["pins"][0]
                self.assertEqual(pin["sch_candidates"], ["A", "B"])

    def test_confirmed_mismatch_not_downgraded_by_other_ambiguous_pad(self):
        records = [{"num": "1", "nets": ["A"]}, {"num": "2", "nets": ["C"]}]
        pads = {"1": "B", "2": ["C", "D"]}
        results = []
        for sch_order in (records, list(reversed(records))):
            for pad_list in (
                [{"id": "p1:1", "component_id": "p1", "num": "1", "net_name": pads["1"]},
                 {"id": "p1:2a", "component_id": "p1", "num": "2", "net_name": pads["2"][0]},
                 {"id": "p1:2b", "component_id": "p1", "num": "2", "net_name": pads["2"][1]}],
            ):
                ir = _pin_ir(sch_order, pads)
                ir["pcb"]["pads"] = pad_list
                r = sch_pcb_pin_net_consistency(ir, "J2")
                results.append(r)
                self.assertEqual(r["overall"], "mismatch")
                self.assertEqual(r["reason"], "confirmed_pin_net_mismatch")
                self.assertEqual(r["coverage_status"], "partial")
                self.assertEqual(r["mismatch_count"], 1)
                self.assertEqual(r["inconclusive_count"], 1)
                self.assertEqual(r["confirmed_mismatches"][0]["pin"], "1")
                self.assertEqual(r["confirmed_mismatches"][0]["sch_net"], "A")
                self.assertEqual(r["confirmed_mismatches"][0]["pcb_net"], "B")
                status_by_pin = {p["pin"]: p["status"] for p in r["pins"]}
                self.assertEqual(status_by_pin, {"1": "mismatch", "2": "inconclusive"})
                pin2 = next(p for p in r["pins"] if p["pin"] == "2")
                self.assertEqual(pin2["sch_status"], "ambiguous_pad")
                self.assertEqual(pin2["pcb_nets"], ["C", "D"])
        self.assertTrue(all(r == results[0] for r in results))
        # 断言层端到端：已确认冲突必须映射 FAIL / pin_net_mismatch，而非 INCONCLUSIVE。
        ir = _pin_ir(records, pads)
        spec = {"schema_version": "1.0", "tests": [
            {"id": "P", "assert": "pin_net_consistency", "target": {"designator": "J2"}}
        ]}
        out = run_design_tests(spec, ir)
        self.assertEqual((out["results"][0]["status"], out["results"][0]["reason"]), ("FAIL", "pin_net_mismatch"))
        self.assertEqual(out["results"][0]["actual"]["coverage_status"], "partial")

    def test_confirmed_mismatch_not_downgraded_by_other_inconclusive_pin(self):
        # 引脚 1 明确 A↔B；引脚 2 无网络源但 PCB 有 C → 未决。overall 仍 mismatch。
        records = [{"num": "1", "nets": ["A"]}, {"num": "2"}]
        _, r = self._result(records, {"1": "B", "2": "C"})
        self.assertEqual(r["overall"], "mismatch")
        self.assertEqual(r["coverage_status"], "partial")
        self.assertEqual(r["mismatch_count"], 1)
        self.assertEqual(r["inconclusive_count"], 1)
        self.assertEqual(r["confirmed_mismatches"][0]["pin"], "1")

    def test_known_sch_net_absent_not_downgraded_by_ambiguous_pad(self):
        # 已解析的 A 在 PCB 网络多重集中数学确定缺失；同号焊盘 B/C 歧义不能掩盖该确证矛盾。
        _, r = self._result([{"num": "1", "nets": ["A"]}], {"1": ["B", "C"]})
        self.assertEqual((r["overall"], r["reason"], r["coverage_status"]),
                         ("mismatch", "known_sch_net_absent_in_pcb", "partial"))
        self.assertTrue(r["set_contradiction"])
        self.assertEqual(r["inconclusive_count"], 1)
        self.assertEqual(r["pins"][0]["sch_status"], "ambiguous_pad")

    def test_pure_ambiguous_pad_without_confirmed_conflict_stays_inconclusive(self):
        # 唯一引脚已解析 GND，但同号焊盘同时 GND/3.3V：纯焊盘歧义，没有已确认冲突。
        _, r = self._result([{"num": "1", "nets": ["GND"]}], {"1": ["GND", "3.3V"]})
        self.assertEqual(r["overall"], "inconclusive")
        self.assertEqual(r["reason"], "ambiguous_pad_net")
        self.assertEqual(r["coverage_status"], "partial")
        self.assertEqual(r["mismatch_count"], 0)
        self.assertEqual(r["confirmed_mismatches"], [])
        self.assertEqual(r["pins"][0]["status"], "inconclusive")
        self.assertEqual(r["pins"][0]["sch_status"], "ambiguous_pad")
        # 原理图侧纯歧义也无确认冲突 → inconclusive/partial。
        _, r2 = self._result([{"num": "1", "nets": ["A", "B"]}], {"1": "A"})
        self.assertEqual((r2["overall"], r2["reason"], r2["coverage_status"]),
                         ("inconclusive", "insufficient_pin_net_evidence", "partial"))
        self.assertEqual(r2["mismatch_count"], 0)

    def test_nc_with_ambiguous_pcb_real_nets_is_confirmed_conflict(self):
        _, r = self._result([{"num": "1", "nc": True}], {"1": ["A", "B"]})
        self.assertEqual(r["overall"], "mismatch")
        self.assertEqual(r["coverage_status"], "partial")
        self.assertEqual(r["mismatch_count"], 1)
        self.assertEqual(len(r["nc_conflicts"]), 1)
        self.assertEqual(r["nc_conflicts"][0]["pcb_nets"], ["A", "B"])
        self.assertEqual(r["pins"][0]["status"], "nc")
        self.assertEqual(r["pins"][0]["effective_status"], "mismatch")

    def test_equal_multiset_pin_swap_keeps_unverified_inconclusive(self):
        # 仅全部已证实且连通多重集相同的号映射互换（无歧义/未决）：保留旧边界。
        records = [{"num": "1", "nets": ["A"]}, {"num": "2", "nets": ["B"]}]
        _, r = self._result(records, {"1": "B", "2": "A"})
        self.assertEqual(r["overall"], "inconclusive")
        self.assertEqual(r["reason"], "equal_multiset_mapping_unverified")
        self.assertEqual(r["coverage_status"], "partial")
        self.assertEqual(r["mismatch_count"], 2)


_MISSING = object()
MPN = "MPN-10K-TEST"


def _part(value, *, category=_MISSING, **overrides):
    part = {
        "manufacturer_part": MPN, "value": value,
        "source_url": "https://example.invalid/C1", "queried_at": "2026-12-17",
    }
    if category is not _MISSING:
        part["category"] = category
    part.update(overrides)
    return part


def _material_ir(*, value="10000", manufacturer=MPN, supplier="C1"):
    def comp(cid):
        return {
            "id": cid, "kind": "device", "designator": "R1", "board_uuid": "b1",
            "device_uuid": "d1", "value": value, "supplier_part": supplier,
            "manufacturer_part": manufacturer, "attrs": {}, "embedded_attrs": {},
            "footprint_uuid": "fp1", "footprint_title": "R0603", "pcb": "PCB1",
        }
    return {
        "schematics": {"components": [comp("s1")], "pages": []},
        "pcb": {
            "components": [comp("p1")], "pads": [],
            "documents": [{"uuid": "doc1", "title": "PCB1", "board_uuid": "b1"}],
        },
        "devices": {"d1": {"attributes": {}}}, "nets": [],
    }


class MaterialDimensionTrustTest(unittest.TestCase):
    def test_missing_or_unknown_category_with_both_dimensionless_is_inconclusive(self):
        categories = (_MISSING, None, "", "integrated_circuit", "power", ["resistor"])
        value_pairs = [
            ("10k", "10000"),   # 数值解析相等：10000 == 10000，仍不得 PASS
            ("10000", "10k"),
            ("100n", "0.1u"),
            ("10k", "100k"),    # 无量纲数值不等也不能当作物理量纲已证实的 FAIL
        ]
        for category in categories:
            for material_value, design_value in value_pairs:
                with self.subTest(category=category, material=material_value, design=design_value):
                    r = evaluate_material_spec("C1", MPN, design_value, _part(material_value, category=category))
                    self.assertEqual(r["overall"], "inconclusive")
                    self.assertEqual(r["reason"], "material_dimension_unverified")
                    self.assertNotEqual(r["value_match"], "match")
                    self.assertEqual(r["value_match"], "uninterpretable")
                    self.assertEqual(r["material_dimension"], "dimensionless")
                    self.assertEqual(r["design_dimension"], "dimensionless")

    def test_valid_categories_resolve_unitless_values_to_known_dimensions(self):
        cases = [
            ("resistor", "10k", "10000", "resistance"),
            ("capacitor", "100n", "0.1u", "capacitance"),
            ("inductor", "4.7u", "4700n", "inductance"),
        ]
        for category, material_value, design_value, dimension in cases:
            with self.subTest(category=category):
                r = evaluate_material_spec("C1", MPN, design_value, _part(material_value, category=category))
                self.assertEqual(r["overall"], "pass")
                self.assertEqual(r["reason"], "procurement_spec_matches_design")
                self.assertEqual((r["value_match"], r["compare_status"]), ("match", "equal"))
                self.assertEqual(r["material_dimension"], dimension)
                self.assertEqual(r["design_dimension"], dimension)

    def test_mixed_unitless_and_explicit_passes_only_with_known_category(self):
        # 合法 category 把无量纲侧解析为 physical dimension，显式侧同量纲 → PASS。
        ok = evaluate_material_spec("C1", MPN, "10kΩ", _part("10k", category="resistor"))
        self.assertEqual((ok["overall"], ok["value_match"]), ("pass", "match"))
        # 类别缺失：10k 无量纲 vs 10kΩ 仅数值相同，量纲未证实 → 不得 PASS。
        unknown = evaluate_material_spec("C1", MPN, "10kΩ", _part("10k"))
        self.assertEqual(unknown["overall"], "inconclusive")
        self.assertEqual(unknown["reason"], "value_uninterpretable")
        self.assertNotEqual(unknown["value_match"], "match")

    def test_both_explicit_same_physical_dimension_passes_without_category(self):
        for category in (_MISSING, None, "integrated_circuit"):
            with self.subTest(category=category):
                r = evaluate_material_spec("C1", MPN, "10kohm", _part("10kΩ", category=category))
                self.assertEqual((r["overall"], r["value_match"], r["compare_status"]),
                                 ("pass", "match", "equal"))
                self.assertEqual((r["material_dimension"], r["design_dimension"]),
                                 ("resistance", "resistance"))
                cap = evaluate_material_spec("C2", MPN, "0.1uF", _part("100nF", category=category))
                self.assertEqual((cap["overall"], cap["compare_status"]), ("pass", "equal"))
                self.assertEqual((cap["material_dimension"], cap["design_dimension"]),
                                 ("capacitance", "capacitance"))

    def test_explicit_contradictions_remain_fail(self):
        cases = [
            ("10kF", "10kΩ", _MISSING, "material_dimension_mismatch", "dimension_mismatch"),
            ("10kF", "10kohm", _MISSING, "material_dimension_mismatch", "dimension_mismatch"),
            ("10kΩ", "10kF", "resistor", "material_dimension_mismatch", "dimension_mismatch"),
            ("10k", "10kF", "resistor", "material_dimension_mismatch", "dimension_mismatch"),
            ("10kΩ", "100kohm", _MISSING, "material_value_mismatch", "not_equal"),
            ("10kΩ", "100kΩ", "resistor", "material_value_mismatch", "not_equal"),
        ]
        for material_value, design_value, category, reason, compare_status in cases:
            with self.subTest(material=material_value, design=design_value, category=category):
                r = evaluate_material_spec("C1", MPN, design_value, _part(material_value, category=category))
                self.assertEqual(r["overall"], "fail")
                self.assertEqual(r["reason"], reason)
                self.assertEqual(r["compare_status"], compare_status)
        # 身份明确矛盾仍优先 FAIL，不被量纲未决掩盖。
        wrong_mpn = evaluate_material_spec("C1", "OTHER-MPN", "10000", _part("10k"))
        self.assertEqual((wrong_mpn["overall"], wrong_mpn["reason"]),
                         ("fail", "supplier_manufacturer_mismatch"))

    def test_design_assertion_end_to_end_maps_unverified_dimension_to_inconclusive(self):
        with tempfile.TemporaryDirectory() as td:
            def run(part):
                snap = build_snapshot({"C1": part}, [{"url": "https://example.invalid/C1", "queried_at": "2026-12-17"}])
                path = Path(td) / "snapshot.json"
                path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
                spec = {"schema_version": "1.0", "tests": [{
                    "id": "P", "assert": "procurement_spec_matches_design",
                    "target": {"designator": "R1"}, "material_snapshot": str(path),
                }]}
                return run_design_tests(spec, _material_ir())

            unknown = run(_part("10k"))
            res = unknown["results"][0]
            self.assertEqual((res["status"], res["reason"]), ("INCONCLUSIVE", "material_dimension_unverified"))
            self.assertNotEqual(unknown["exit_code"], 0)
            self.assertEqual(res["actual"]["compare_status"], "equal")
            self.assertEqual(res["actual"]["value_match"], "uninterpretable")
            self.assertEqual(res["evidence"][0]["kind"], "material_spec")
            # 同一组数值补齐合法 category 后可解析为电阻量纲并 PASS。
            known = run(_part("10k", category="resistor"))
            self.assertEqual((known["results"][0]["status"], known["results"][0]["reason"]),
                             ("PASS", "procurement_spec_matches_design"))
            self.assertEqual(known["results"][0]["actual"]["material_dimension"], "resistance")


if __name__ == "__main__":
    unittest.main()
