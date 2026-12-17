# -*- coding: utf-8 -*-
"""Project REAL 可靠性整改 TD-006：板关联丢失/未知时 E005 不得产生无依据整板缺件。

复刻 T04/T03-A 单变量实验：原理图 board_uuid 由有效变空，PCB 位号→ID 映射零变化。
确定板归属正常核验；关联丢失/未知单列可追溯诊断；真实单板安全推断保留历史缺件；
多板不得按同名位号盲配；真实删除/完整原理图缺失明确区分；顺序无关。
"""
from __future__ import annotations

import unittest
from collections import Counter

from eprj3_doctor.rules import _check_sch_pcb_consistency

CFG = {"enabled": True, "id": "E005", "severity": "error"}


def _sch(cid, desig, board):
    return {"id": cid, "kind": "device", "designator": desig, "board_uuid": board,
            "device_uuid": "dev", "x_mm": 0, "y_mm": 0, "file": "sch/p.esch2", "line": 1}


def _pcb(cid, desig, board):
    return {"id": cid, "designator": desig, "board_uuid": board, "x_mm": 0, "y_mm": 0,
            "file": "pcb/p.epcb2", "line": 1}


def _ir(sch, pcb, boards=("b1",)):
    return {"schematics": {"components": sch, "pages": []},
            "pcb": {"components": pcb, "documents": [{"uuid": b, "title": b, "board_uuid": b} for b in boards]},
            "devices": {"dev": {"attributes": {"Convert to PCB": "yes"}}}, "nets": []}


def _run(ir):
    return _check_sch_pcb_consistency(ir, CFG)


def _scopes(findings):
    return Counter(f.extra.get("scope") for f in findings)


class BoardAssociationTest(unittest.TestCase):
    def test_known_board_normal_check(self):
        # 确定板归属：真实缺件/多余正常检出
        ir = _ir([_sch("s1", "R1", "b1"), _sch("s2", "R2", "b1")],
                 [_pcb("p1", "R1", "b1"), _pcb("p3", "R3", "b1")])
        f = _run(ir)
        self.assertEqual(_scopes(f), {"missing_in_pcb": 1, "extra_in_pcb": 1})  # R2 缺, R3 多

    def test_lost_association_no_false_whole_board_missing(self):
        # T04 型：sch 板关联丢失（单板上 45 个器件），不得把整板 PCB 判为确定缺件
        sch = [_sch(f"s{i}", f"R{i}", "") for i in range(45)]
        pcb = [_pcb(f"p{i}", f"R{i}", "b1") for i in range(45)]
        f = _run(_ir(sch, pcb))
        sc = _scopes(f)
        self.assertEqual(sc.get("extra_in_pcb", 0), 0)   # 无整板伪缺件
        self.assertEqual(sc.get("missing_in_pcb", 0), 0)
        self.assertEqual(sc.get("board_association_unknown", 0), 1)  # 独立关联诊断

    def test_lost_association_single_board_preserves_real_diff(self):
        # 单板安全推断：保留真实历史缺件/多余（P02 的 6 个）
        sch = [_sch(f"s{i}", f"R{i}", "") for i in range(42)] + [_sch("h1", "H1", ""), _sch("h3", "H3", "")]
        pcb = [_pcb(f"p{i}", f"R{i}", "b1") for i in range(42)] + [_pcb("sw", "SW", "b1")]
        f = _run(_ir(sch, pcb))
        sc = _scopes(f)
        self.assertEqual(sc.get("missing_in_pcb", 0), 2)   # H1/H3 真实缺
        self.assertEqual(sc.get("extra_in_pcb", 0), 1)     # SW 真实多
        self.assertEqual(sc.get("board_association_unknown", 0), 1)
        self.assertTrue(any(f.extra.get("association_inferred") for f in f if f.extra.get("scope") == "extra_in_pcb"))

    def test_real_deletion_detected_single_board(self):
        # 真实删除 PCB 器件（sch 有 R2，pcb 无）→ missing_in_pcb
        ir = _ir([_sch("s1", "R1", "b1"), _sch("s2", "R2", "b1")], [_pcb("p1", "R1", "b1")])
        self.assertEqual(_scopes(_run(ir)).get("missing_in_pcb"), 1)

    def test_multi_board_no_blind_match(self):
        # 多板：sch 板关联丢失，不得按同名位号跨板盲配 → 仅关联诊断，无确定缺件
        sch = [_sch("s1", "R1", ""), _sch("s2", "R2", "")]
        pcb = [_pcb("p1", "R1", "b1"), _pcb("p2", "R2", "b2")]
        f = _run(_ir(sch, pcb, boards=("b1", "b2")))
        sc = _scopes(f)
        self.assertEqual(sc.get("extra_in_pcb", 0), 0)
        self.assertEqual(sc.get("missing_in_pcb", 0), 0)
        self.assertGreaterEqual(sc.get("board_association_unknown", 0), 1)

    def test_multi_board_known_association_isolated(self):
        # 多板确定关联：同位号 R1 在 b1/b2 各自核验，不跨板串联
        sch = [_sch("s1", "R1", "b1"), _sch("s2", "R1", "b2")]
        pcb = [_pcb("p1", "R1", "b1")]   # b2 缺 R1
        f = _run(_ir(sch, pcb, boards=("b1", "b2")))
        miss = [x for x in f if x.extra.get("scope") == "missing_in_pcb"]
        self.assertEqual(len(miss), 1)
        self.assertEqual(miss[0].extra.get("board"), "b2")

    def test_order_independent(self):
        sch = [_sch("s1", "R1", "b1"), _sch("s2", "R2", "b1")]
        pcb = [_pcb("p1", "R1", "b1"), _pcb("p3", "R3", "b1")]
        f1 = _run(_ir(sch, pcb))
        f2 = _run(_ir(list(reversed(sch)), list(reversed(pcb))))
        self.assertEqual(sorted(x.extra.get("component_id") for x in f1),
                         sorted(x.extra.get("component_id") for x in f2))

    def test_pcb_association_unknown_diagnostic(self):
        # PCB 侧无关联 → 独立诊断
        ir = _ir([_sch("s1", "R1", "b1")], [_pcb("p1", "R1", "")])
        self.assertGreaterEqual(_scopes(_run(ir)).get("pcb_board_association_unknown", 0), 1)

    def test_both_sides_unknown(self):
        ir = _ir([_sch("s1", "R1", "")], [_pcb("p1", "R1", "")])
        sc = _scopes(_run(ir))
        self.assertEqual(sc.get("extra_in_pcb", 0), 0)
        self.assertGreaterEqual(sc.get("board_association_unknown", 0) + sc.get("pcb_board_association_unknown", 0), 1)

    def test_whole_schematic_missing_distinct(self):
        # 完整原理图缺失（无任何 sch 器件）→ schematic_missing 单列，而非整板 extra
        pcb = [_pcb(f"p{i}", f"R{i}", "b1") for i in range(5)]
        f = _run(_ir([], pcb))
        sc = _scopes(f)
        self.assertEqual(sc.get("schematic_missing", 0), 1)
        self.assertEqual(sc.get("extra_in_pcb", 0), 0)

    def test_clearing_association_cannot_escape(self):
        # 清空板关联不能逃避验收：关联风险诊断仍在（不静默通过）
        sch = [_sch("s1", "R1", ""), _sch("s2", "R2", "")]
        pcb = [_pcb("p1", "R1", "b1"), _pcb("p2", "R2", "b1"), _pcb("p3", "R3", "b1")]
        f = _run(_ir(sch, pcb))
        self.assertGreaterEqual(_scopes(f).get("board_association_unknown", 0), 1)
        self.assertEqual(_scopes(f).get("extra_in_pcb", 0), 1)  # R3 真实多余（单板推断）


if __name__ == "__main__":
    unittest.main()