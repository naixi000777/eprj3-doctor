# -*- coding: utf-8 -*-
"""Project REAL 可靠性整改 TD-002：合法换件/客户端重编号/真实删除/同名替代/歧义判定。

默认 identity_mode=object_id 保持物理图元 id 恒定语义（向后兼容）；
显式 identity_mode=semantic 按工程语义（板+位号+封装+焊盘编号集合）唯一匹配，
区分重建/换件/真实删除/同名不同件/多候选歧义；合法替换不吞掉其他独立断言。
"""
from __future__ import annotations

import unittest

from eprj3_doctor.design_tests import run_design_tests


def _comp(cid, desig, board="b1", fp="fp1", x=0.0, y=0.0, dev="d1", value="10k"):
    return {"id": cid, "designator": desig, "board_uuid": board, "footprint_uuid": fp,
            "footprint_title": "R0603", "device_uuid": dev, "x_mm": x, "y_mm": y,
            "angle": 0.0, "value": value}


def _pads(cid, nums=("1", "2"), net="GND"):
    return [{"id": f"{cid}:{n}", "component_id": cid, "num": n, "net_name": net} for n in nums]


def _ir(comps, pads, boards=("b1",)):
    return {"pcb": {"components": comps, "pads": pads,
                    "documents": [{"uuid": b, "title": b, "board_uuid": b} for b in boards]},
            "schematics": {"components": [], "pages": []}, "devices": {}, "nets": []}


def _del(before, after, mode=None, allow=None):
    t = {"id": "D", "assert": "no_unexpected_deletions"}
    if mode:
        t["identity_mode"] = mode
    if allow:
        t["allow_deletions"] = allow
    return run_design_tests({"schema_version": "1.0", "tests": [t]}, after, before_ir=before)["results"][0]


class SemanticDeletionTest(unittest.TestCase):
    def test_id_only_renumber_pass(self):
        b = _ir([_comp("old", "R1")], _pads("old"))
        a = _ir([_comp("new", "R1")], _pads("new"))
        self.assertEqual(_del(b, a, "semantic")["status"], "PASS")

    def test_batch_renumber_pass(self):
        b = _ir([_comp(f"o{i}", f"R{i}") for i in range(40)], sum((_pads(f"o{i}") for i in range(40)), []))
        a = _ir([_comp(f"n{i}", f"R{i}") for i in range(40)], sum((_pads(f"n{i}") for i in range(40)), []))
        r = _del(b, a, "semantic")
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(len(r["actual"]["rebuilt"]), 40)

    def test_authorized_replacement_pass(self):
        b = _ir([_comp("o", "R8", dev="dold")], _pads("o"))
        a = _ir([_comp("n", "R8", dev="dnew")], _pads("n"))  # 换件：device 变，封装/引脚不变
        self.assertEqual(_del(b, a, "semantic")["status"], "PASS")

    def test_unauthorized_real_deletion_fail(self):
        b = _ir([_comp("c1", "R1"), _comp("c2", "R2")], _pads("c1") + _pads("c2"))
        a = _ir([_comp("c1", "R1")], _pads("c1"))
        self.assertEqual(_del(b, a, "semantic")["status"], "FAIL")

    def test_delete_then_same_name_different_footprint_fail(self):
        b = _ir([_comp("c1", "R1", fp="fp1")], _pads("c1"))
        a = _ir([_comp("c9", "R1", fp="fpDIFF")], _pads("c9"))
        r = _del(b, a, "semantic")
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["actual"]["deleted"][0]["reason"], "identity_changed")

    def test_delete_then_same_name_different_pinout_fail(self):
        b = _ir([_comp("c1", "R1")], _pads("c1", ("1", "2")))
        a = _ir([_comp("c9", "R1")], _pads("c9", ("1", "2", "3")))
        self.assertEqual(_del(b, a, "semantic")["status"], "FAIL")

    def test_cross_board_no_blind_match_fail(self):
        b = _ir([_comp("c1", "R1", "b1"), _comp("c2", "R2", "b2")], _pads("c1") + _pads("c2"), ("b1", "b2"))
        a = _ir([_comp("c9", "R1", "b2"), _comp("c2", "R2", "b2")], _pads("c9") + _pads("c2"), ("b1", "b2"))
        self.assertEqual(_del(b, a, "semantic")["status"], "FAIL")  # b1 的 R1 真实消失

    def test_ambiguous_multiple_candidates_inconclusive(self):
        b = _ir([_comp("c1", "R1")], _pads("c1"))
        a = _ir([_comp("c9", "R1"), _comp("c10", "R1")], _pads("c9") + _pads("c10"))
        r = _del(b, a, "semantic")
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["reason"], "ambiguous_component_identity")

    def test_delete_two_rebuild_one_fail(self):
        b = _ir([_comp("c1", "R1"), _comp("c2", "R1")], _pads("c1") + _pads("c2"))
        a = _ir([_comp("c9", "R1")], _pads("c9"))
        r = _del(b, a, "semantic")
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(len(r["actual"]["deleted"]), 1)

    def test_authorized_removal_not_spread(self):
        b = _ir([_comp("c1", "R18"), _comp("c2", "R1")], _pads("c1") + _pads("c2"))
        a = _ir([_comp("c9", "R1")], _pads("c9"))
        self.assertEqual(_del(b, a, "semantic", [{"designator": "R18"}])["status"], "PASS")
        # 未授权 R18 则 FAIL
        self.assertEqual(_del(b, a, "semantic")["status"], "FAIL")

    def test_order_independent(self):
        b = _ir([_comp("c1", "R1"), _comp("c2", "R2")], _pads("c1") + _pads("c2"))
        a1 = _ir([_comp("n1", "R1"), _comp("n2", "R2")], _pads("n1") + _pads("n2"))
        a2 = _ir([_comp("n2", "R2"), _comp("n1", "R1")], _pads("n2") + _pads("n1"))
        self.assertEqual(_del(b, a1, "semantic")["status"], _del(b, a2, "semantic")["status"])

    def test_default_object_id_backward_compat(self):
        # 默认模式：仅 id 变化仍 FAIL（既有物理 id 恒定语义不被静默改变）
        b = _ir([_comp("old", "R1")], _pads("old"))
        a = _ir([_comp("new", "R1")], _pads("new"))
        self.assertEqual(_del(b, a, None)["status"], "FAIL")
        self.assertEqual(_del(b, a, "object_id")["status"], "FAIL")

    def test_single_board_uuid_drift_pass(self):
        # T05 型：单板工程板 UUID 被客户端重生成，器件语义不变 → PASS
        b = _ir([_comp("o", "R1", board="old_board")], _pads("o"), ("old_board",))
        a = _ir([_comp("n", "R1", board="new_board")], _pads("n"), ("new_board",))
        self.assertEqual(_del(b, a, "semantic")["status"], "PASS")

    def test_replacement_does_not_absolve_value_assertion(self):
        # 合法替换（删除判定 PASS）不代表标称值正确：component_value_equals 仍独立判定
        b = _ir([_comp("o", "R1", value="10k")], _pads("o"))
        a = _ir([_comp("n", "R1", value="999k")], _pads("n"))
        self.assertEqual(_del(b, a, "semantic")["status"], "PASS")
        spec = {"schema_version": "1.0", "tests": [
            {"id": "V", "assert": "component_value_equals", "target": {"designator": "R1"},
             "expected_value": "10k", "scope": "pcb"}]}
        self.assertEqual(run_design_tests(spec, a, before_ir=b)["results"][0]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()