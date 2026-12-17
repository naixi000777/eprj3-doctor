# -*- coding: utf-8 -*-
"""Project REAL 可靠性整改 TD-004：引脚网络证据不足不得判确认接错。

T02 J2 型：四脚均 no_net_source、mismatch_count=0 → 必须 INCONCLUSIVE（原 RC3 误判 mismatch）。
有可靠证据的真实错接仍 FAIL；部分未知但数学确定集合矛盾仍 FAIL；未知项不掩盖已确证错误；
已知 NC≠未知；重复焊盘/多板同位号/记录顺序反例保持。
"""
from __future__ import annotations

import unittest

from eprj3_doctor.pin_topology import sch_pcb_pin_net_consistency


def _pin_ir(sch_pins, pcb_pads, *, designator="J2", board="b1", sch_board=None, nc=()):
    """sch_pins: {pin_number: net|None}（None=无网络源）；pcb_pads: {num: net}。"""
    sb = sch_board if sch_board is not None else board
    pins, labels = [], []
    for num, net in sch_pins.items():
        x = float(num) * 10.0
        pins.append({"component_id": "s1", "designator": designator, "pin_number": str(num),
                     "x_raw": x, "y_raw": 0.0, "nc": str(num) in nc})
        if net is not None:
            labels.append({"net_name": net, "x_raw": x, "y_raw": 0.0})
    page = {"uuid": "pg1", "title": "P1", "pins": pins, "wire_lines": [], "net_labels": labels, "ports": []}
    sch_comp = {"id": "s1", "kind": "device", "designator": designator, "board_uuid": sb, "page_uuid": "pg1"}
    pcb_comp = {"id": "p1", "designator": designator, "board_uuid": board}
    pads = [{"id": f"p1:{num}", "component_id": "p1", "num": str(num), "net_name": net}
            for num, net in pcb_pads.items()]
    return {"schematics": {"components": [sch_comp], "pages": [page]},
            "pcb": {"components": [pcb_comp], "pads": pads,
                    "documents": [{"uuid": board, "title": board, "board_uuid": board}]},
            "devices": {}, "nets": []}


class PinNetEvidenceTest(unittest.TestCase):
    def test_all_unknown_inconclusive(self):
        # T02 J2：四脚均无网络源 → INCONCLUSIVE（不得 mismatch）
        ir = _pin_ir({"1": None, "2": None, "3": None, "4": None},
                     {"1": "GND", "2": "3.3V_SW", "3": "OLED_SCL", "4": "OLED_SDA"})
        r = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual(r["overall"], "inconclusive")
        self.assertEqual(r["mismatch_count"], 0)
        self.assertEqual(r["inconclusive_count"], 4)
        self.assertEqual(r["coverage_status"], "partial")

    def test_partial_unknown_no_contradiction_inconclusive(self):
        ir = _pin_ir({"1": "GND", "2": None}, {"1": "GND", "2": "3.3V"})
        r = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual(r["overall"], "inconclusive")
        self.assertEqual(r["mismatch_count"], 0)

    def test_all_known_consistent(self):
        ir = _pin_ir({"1": "GND", "2": "3.3V"}, {"1": "GND", "2": "3.3V"})
        self.assertEqual(sch_pcb_pin_net_consistency(ir, "J2")["overall"], "consistent")

    def test_all_known_real_mismatch_fail(self):
        ir = _pin_ir({"1": "GND", "2": "3.3V"}, {"1": "3.3V", "2": "GND"})
        # 多重集相同但映射互换 → 映射未证实 INCONCLUSIVE（既有语义）
        r = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual(r["overall"], "inconclusive")
        self.assertEqual(r["mismatch_count"], 2)
        # 多重集不同的真实错接 → mismatch
        ir2 = _pin_ir({"1": "GND", "2": "3.3V"}, {"1": "5V", "2": "3.3V"})
        self.assertEqual(sch_pcb_pin_net_consistency(ir2, "J2")["overall"], "mismatch")

    def test_known_sch_net_absent_in_pcb_mismatch(self):
        # 部分未知，但已知 sch 网络 GND 在 PCB 侧数学确定缺失 → 仍 mismatch
        ir = _pin_ir({"1": "GND", "2": None}, {"1": "3.3V", "2": "3.3V"})
        r = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual(r["overall"], "mismatch")
        self.assertTrue(r["set_contradiction"])

    def test_conflict_not_masked_by_unknown(self):
        # 确证冲突 + 未知项 → mismatch（未知不掩盖已确证错误）
        ir = _pin_ir({"1": "GND", "2": None}, {"1": "5V", "2": "3.3V"})
        r = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual(r["overall"], "mismatch")
        self.assertGreaterEqual(r["mismatch_count"], 1)

    def test_nc_known_not_unknown(self):
        ir = _pin_ir({"1": "GND", "2": "GND"}, {"1": "GND", "2": "GND"}, nc=("2",))
        r = sch_pcb_pin_net_consistency(ir, "J2")
        nc_items = [p for p in r["pins"] if p["status"] == "nc"]
        self.assertEqual(len(nc_items), 1)  # 已知 NC 单列，不计入 unknown

    def test_duplicate_pad_ambiguous(self):
        ir = _pin_ir({"1": "GND"}, {"1": "GND"})
        ir["pcb"]["pads"].append({"id": "p1:1b", "component_id": "p1", "num": "1", "net_name": "3.3V"})
        r = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual(r["overall"], "inconclusive")  # 重复焊盘编号异网 → ambiguous_pad

    def test_multi_board_same_designator_inconclusive(self):
        ir = _pin_ir({"1": "GND"}, {"1": "GND"})
        ir["schematics"]["components"].append({"id": "s2", "kind": "device", "designator": "J2",
                                               "board_uuid": "b2", "page_uuid": "pg1"})
        r = sch_pcb_pin_net_consistency(ir, "J2")
        self.assertEqual(r["overall"], "inconclusive")

    def test_one_side_missing_inconclusive(self):
        ir = _pin_ir({"1": "GND"}, {"1": "GND"})
        ir["pcb"]["components"] = []
        self.assertEqual(sch_pcb_pin_net_consistency(ir, "J2")["overall"], "inconclusive")

    def test_order_independent(self):
        ir1 = _pin_ir({"1": "GND", "2": "3.3V"}, {"1": "GND", "2": "3.3V"})
        ir2 = _pin_ir({"2": "3.3V", "1": "GND"}, {"2": "3.3V", "1": "GND"})
        self.assertEqual(sch_pcb_pin_net_consistency(ir1, "J2")["overall"],
                         sch_pcb_pin_net_consistency(ir2, "J2")["overall"])


if __name__ == "__main__":
    unittest.main()