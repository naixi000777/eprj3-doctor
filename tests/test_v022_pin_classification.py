# -*- coding: utf-8 -*-
"""v0.2.2 C-R09：证据不足不得被升级为确认错接，且不破坏 v0.2.1 引脚语义。"""
from __future__ import annotations

import unittest

from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.pin_topology import extract_pin_nets, sch_pcb_pin_net_consistency


def _pin_ir(records, pads, *, designator="J2", board="b1"):
    """构造自包含合成 IR。

    records 的每一项是一条物理引脚记录；同 num 多条记录用于覆盖堆叠引脚。
    pads 的值为单个网络、None，或同号多焊盘的网络列表。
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
    page = {"uuid": "pg1", "title": "P1", "pins": pins, "wire_lines": [],
            "net_labels": labels, "ports": []}
    sch_comp = {"id": "s1", "kind": "device", "designator": designator,
                "board_uuid": board, "page_uuid": "pg1"}
    pcb_comp = {"id": "p1", "designator": designator, "board_uuid": board}
    pad_list = []
    for num, values in pads.items():
        nets = list(values) if isinstance(values, (list, tuple)) else [values]
        for idx, net in enumerate(nets):
            pad_list.append({"id": f"p1:{num}:{idx}", "component_id": "p1",
                             "num": str(num), "net_name": net})
    return {
        "schematics": {"components": [sch_comp], "pages": [page]},
        "pcb": {
            "components": [pcb_comp], "pads": pad_list,
            "documents": [{"uuid": board, "title": "PCB1", "board_uuid": board}],
        },
        "devices": {}, "nets": [],
    }


def _pin_statuses(result):
    return {p["pin"]: p["status"] for p in result["pins"]}


class PinClassificationV022Test(unittest.TestCase):
    _SPEC = {"schema_version": "1.0", "tests": [
        {"id": "PIN", "assert": "pin_net_consistency", "target": {"designator": "J2"}}
    ]}

    def _variants(self, records, pads):
        """返回原始与全反向输入，验证结果不依赖物理记录或同名焊盘的输入顺序。"""
        yield "input", _pin_ir(records, pads)
        reversed_pads = {}
        for num, values in reversed(list(pads.items())):
            reversed_pads[num] = list(reversed(values)) if isinstance(values, (list, tuple)) else values
        yield "reversed", _pin_ir(list(reversed(records)), reversed_pads)

    def _assert_layers(self, ir, *, overall, detail_reason):
        result = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual((result["overall"], result["reason"]), (overall, detail_reason))
        out = run_design_tests(self._SPEC, ir)
        item = out["results"][0]
        expected = {
            "consistent": ("PASS", "pin_net_consistent"),
            "inconclusive": ("INCONCLUSIVE", "pin_net_unverified"),
            "mismatch": ("FAIL", "pin_net_mismatch"),
        }[overall]
        self.assertEqual((item["status"], item["reason"]), expected)
        self.assertEqual(item["actual"]["overall"], overall)
        self.assertEqual(item["actual"]["detail_reason"], detail_reason)
        self.assertEqual(item["actual"]["coverage_status"], result["coverage_status"])
        return result

    def test_wrong_pin_with_ambiguous_parallel_pad_is_mismatch_fail(self):
        records = [{"num": "1", "nets": ["A"]}, {"num": "2", "nets": ["C"]}]
        pads = {"1": "B", "2": ["C", "D"]}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                r = self._assert_layers(
                    ir, overall="mismatch", detail_reason="confirmed_pin_net_mismatch"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "partial")
                self.assertFalse(r["connectivity_consistent"])
                self.assertTrue(r["set_contradiction"])
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (1, 1))
                self.assertEqual([m["pin"] for m in r["confirmed_mismatches"]], ["1"])
                self.assertEqual(_pin_statuses(r), {"1": "mismatch", "2": "inconclusive"})
                pin2 = next(p for p in r["pins"] if p["pin"] == "2")
                self.assertEqual((pin2["sch_status"], pin2["pcb_nets"]),
                                 ("ambiguous_pad", ["C", "D"]))
        self.assertTrue(all(r == results[0] for r in results))

    def test_equal_multiset_swap_with_unknown_third_pin_stays_inconclusive(self):
        # pin1/pin2 完整互换，pin3 无网络源且 pad3 无网络：多重集相同，只有第三脚未决。
        records = [{"num": "1", "nets": ["A"]}, {"num": "2", "nets": ["B"]}, {"num": "3"}]
        pads = {"1": "B", "2": "A", "3": None}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                r = self._assert_layers(
                    ir, overall="inconclusive", detail_reason="insufficient_pin_net_evidence"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "partial")
                self.assertTrue(r["connectivity_consistent"])
                self.assertFalse(r["set_contradiction"])
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (2, 1))
                self.assertEqual([m["pin"] for m in r["confirmed_mismatches"]], ["1", "2"])
                self.assertEqual(_pin_statuses(r),
                                 {"1": "mismatch", "2": "mismatch", "3": "inconclusive"})
                pin3 = next(p for p in r["pins"] if p["pin"] == "3")
                self.assertEqual(pin3["sch_status"], "no_net_source")
        self.assertTrue(all(r == results[0] for r in results))

    def test_equal_multiset_swap_with_third_pin_explicit_c_stays_inconclusive(self):
        # pin3/pad3 均明确为 C：无未决项，但等势号映射互换仍未证实 → 原保守 INCONCLUSIVE。
        records = [
            {"num": "1", "nets": ["A"]},
            {"num": "2", "nets": ["B"]},
            {"num": "3", "nets": ["C"]},
        ]
        pads = {"1": "B", "2": "A", "3": "C"}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                r = self._assert_layers(
                    ir, overall="inconclusive", detail_reason="equal_multiset_mapping_unverified"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "partial")
                self.assertTrue(r["connectivity_consistent"])
                self.assertFalse(r["set_contradiction"])
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (2, 0))
                self.assertEqual(_pin_statuses(r),
                                 {"1": "mismatch", "2": "mismatch", "3": "consistent"})
        self.assertTrue(all(r == results[0] for r in results))

    def test_resolved_plus_ambiguous_stacked_pin_stays_inconclusive_partial(self):
        records = [{"num": "1", "nets": ["A"]}, {"num": "1", "nets": ["A", "B"]}]
        pads = {"1": "A"}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                slot = extract_pin_nets(ir)["pin_nets_by_component"]["s1"]["1"]
                self.assertEqual((slot["status"], slot["net"], slot["candidates"]),
                                 ("ambiguous_net", None, ["A", "B"]))
                self.assertFalse(slot.get("state_conflict", False))
                r = self._assert_layers(
                    ir, overall="inconclusive", detail_reason="insufficient_pin_net_evidence"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "partial")
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (0, 1))
                self.assertEqual(r["confirmed_mismatches"], [])
                pin = r["pins"][0]
                self.assertEqual((pin["status"], pin["sch_status"], pin["sch_candidates"]),
                                 ("inconclusive", "ambiguous_net", ["A", "B"]))
        self.assertTrue(all(r == results[0] for r in results))

    def test_nc_plus_resolved_stacked_pin_stays_internal_conflict_mismatch(self):
        records = [{"num": "1", "nets": ["A"]}, {"num": "1", "nc": True}]
        for pads in ({"1": "A"}, {"1": ["A", "B"]}):
            results = []
            for order, ir in self._variants(records, pads):
                with self.subTest(order=order, pads=pads):
                    slot = extract_pin_nets(ir)["pin_nets_by_component"]["s1"]["1"]
                    self.assertEqual((slot["status"], slot["net"], slot["candidates"]),
                                     ("ambiguous_net", None, ["A"]))
                    self.assertTrue(slot["state_conflict"])
                    self.assertEqual(slot["conflict"], "nc_with_net")
                    r = self._assert_layers(
                        ir, overall="mismatch", detail_reason="confirmed_pin_net_mismatch"
                    )
                    results.append(r)
                    self.assertEqual(r["coverage_status"], "partial")
                    self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (1, 0))
                    self.assertEqual(len(r["internal_conflicts"]), 1)
                    self.assertEqual(r["confirmed_mismatches"][0]["conflict"],
                                     "internal_pin_state_conflict")
                    self.assertEqual(r["confirmed_mismatches"][0]["sch_conflict"], "nc_with_net")
                    self.assertEqual((r["pins"][0]["status"], r["pins"][0]["effective_status"],
                                      r["pins"][0]["mismatch"]),
                                     ("mismatch", "mismatch", True))
            self.assertTrue(all(r == results[0] for r in results))

    def test_nc_with_ambiguous_pcb_real_nets_stays_definite_mismatch(self):
        records = [{"num": "1", "nc": True}]
        pads = {"1": ["A", "B"]}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                r = self._assert_layers(
                    ir, overall="mismatch", detail_reason="confirmed_pin_net_mismatch"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "partial")
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (1, 0))
                self.assertEqual(len(r["nc_conflicts"]), 1)
                self.assertEqual(r["nc_conflicts"][0]["pcb_nets"], ["A", "B"])
                self.assertEqual((r["pins"][0]["status"], r["pins"][0]["effective_status"]),
                                 ("nc", "mismatch"))
        self.assertTrue(all(r == results[0] for r in results))

    def test_single_resolved_wrong_pin_with_unequal_multiset_is_mismatch_fail(self):
        records = [{"num": "1", "nets": ["A"]}]
        pads = {"1": "B"}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                r = self._assert_layers(
                    ir, overall="mismatch", detail_reason="confirmed_pin_net_mismatch"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "partial")
                self.assertFalse(r["connectivity_consistent"])
                self.assertTrue(r["set_contradiction"])
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (1, 0))
                self.assertEqual(_pin_statuses(r), {"1": "mismatch"})
        self.assertTrue(all(r == results[0] for r in results))

    def test_all_pins_consistent_stays_consistent_full_and_pass(self):
        records = [{"num": "1", "nets": ["A"]}, {"num": "2", "nets": ["B"]}]
        pads = {"1": "A", "2": "B"}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                r = self._assert_layers(
                    ir, overall="consistent", detail_reason="pin_net_consistent"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "full")
                self.assertTrue(r["connectivity_consistent"])
                self.assertFalse(r["set_contradiction"])
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (0, 0))
                self.assertEqual(_pin_statuses(r), {"1": "consistent", "2": "consistent"})
        self.assertTrue(all(r == results[0] for r in results))

    def test_set_contradiction_remains_definite_under_ambiguous_pad(self):
        # 已知原理图网络 A 在 PCB 多重集中确定缺失；同号焊盘 B/C 歧义不得掩盖。
        records = [{"num": "1", "nets": ["A"]}]
        pads = {"1": ["B", "C"]}
        results = []
        for order, ir in self._variants(records, pads):
            with self.subTest(order=order):
                r = self._assert_layers(
                    ir, overall="mismatch", detail_reason="known_sch_net_absent_in_pcb"
                )
                results.append(r)
                self.assertEqual(r["coverage_status"], "partial")
                self.assertTrue(r["set_contradiction"])
                self.assertEqual((r["mismatch_count"], r["inconclusive_count"]), (0, 1))
                self.assertEqual(r["confirmed_mismatches"], [])
                self.assertEqual((r["pins"][0]["status"], r["pins"][0]["sch_status"]),
                                 ("inconclusive", "ambiguous_pad"))
        self.assertTrue(all(r == results[0] for r in results))


if __name__ == "__main__":
    unittest.main()
