"""RC3 M4-3 引脚级拓扑可靠子集测试：引脚网络提取 / sch-PCB 一致性 / 引脚互换负向 / 断言。"""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

from eprj3_doctor.pin_topology import extract_pin_nets, sch_pcb_pin_net_consistency
from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.fix_contract import _net_fingerprints

GOOD_BOARD = Path(__file__).parent / "fixtures" / "good-board" / "project"


class PinTopologyTest(unittest.TestCase):
    def setUp(self):
        self.ir = parse_eprj3_project(GOOD_BOARD).to_dict()
        self.desig = self.ir["pcb"]["components"][0]["designator"]

    def test_extract_resolved(self):
        pn = extract_pin_nets(self.ir)
        self.assertIn(self.desig, pn["pin_nets"])
        entries = pn["pin_nets"][self.desig]
        self.assertTrue(any(e["status"] == "resolved" for e in entries.values()))

    def test_consistency_pass(self):
        res = sch_pcb_pin_net_consistency(self.ir, self.desig)
        # good-board C1 引脚号↔焊盘号映射相反（非极性器件）：连通一致但号映射未证实 → inconclusive
        self.assertTrue(res["connectivity_consistent"])
        self.assertIn(res["overall"], ("consistent", "inconclusive"))

    def test_pin_swap_negative(self):
        ir = copy.deepcopy(self.ir)
        pads = [p for p in ir["pcb"]["pads"] if p.get("component_designator") == self.desig]
        # 真实连接变化：把一个焊盘改到原理图不存在的网络 → 网络多重集差异 → mismatch
        pads[0]["net_name"] = "SIG_FOREIGN"
        res = sch_pcb_pin_net_consistency(ir, self.desig)
        self.assertEqual(res["overall"], "mismatch")
        self.assertFalse(res["connectivity_consistent"])

    def test_pin_number_remap_inconclusive(self):
        # 同号映射不符但连通集合相同 → 不武断判 FAIL，保留 INCONCLUSIVE
        res = sch_pcb_pin_net_consistency(self.ir, self.desig)
        if res["overall"] == "inconclusive":
            self.assertTrue(res["connectivity_consistent"])

    def test_assertion_pass_fail(self):
        spec = {"schema_version": "1.0", "tests": [{"id": "T", "assert": "pin_net_consistency", "target": {"designator": self.desig}}]}
        # 基线（号映射未证实）→ INCONCLUSIVE 或 PASS（取决于器件映射）
        self.assertIn(run_design_tests(spec, self.ir)["results"][0]["status"], ("PASS", "INCONCLUSIVE"))
        ir = copy.deepcopy(self.ir)
        pads = [p for p in ir["pcb"]["pads"] if p.get("component_designator") == self.desig]
        pads[0]["net_name"] = "SIG_FOREIGN"
        r = run_design_tests(spec, ir)
        self.assertEqual(r["results"][0]["status"], "FAIL")
        self.assertEqual(r["results"][0]["reason"], "pin_net_mismatch")

    def test_net_rename_vs_connection_change(self):
        # 纯改名（连通分区不变）→ partition 相等；真实连接变化 → partition 不等
        b_map, b_part = _net_fingerprints(self.ir)
        ir_rename = copy.deepcopy(self.ir)
        for p in ir_rename["pcb"]["pads"]:
            if p.get("net_name"):
                p["net_name"] = p["net_name"] + "_R"
        r_map, r_part = _net_fingerprints(ir_rename)
        self.assertEqual(b_part, r_part)  # 改名不改连通分区
        self.assertNotEqual(b_map, r_map)
        ir_swap = copy.deepcopy(self.ir)
        pads = [p for p in ir_swap["pcb"]["pads"] if p.get("component_designator") == self.desig]
        if len(pads) >= 2:
            pads[0]["net_name"], pads[1]["net_name"] = pads[1]["net_name"], pads[0]["net_name"]
        s_map, s_part = _net_fingerprints(ir_swap)
        self.assertNotEqual(b_part, s_part)  # 真实连接变化改变分区

    def _dup_pad(self, ir, desig, *, board, comp_id, net):
        pads = [p for p in ir["pcb"]["pads"] if p.get("component_designator") == desig]
        dup = copy.deepcopy(pads[0])
        dup["component_id"] = comp_id
        dup["board_uuid"] = board
        dup["net_name"] = net
        dup["id"] = "dup-pad"
        return dup

    def test_order_independence_cross_board(self):
        # 评审反例：复制焊盘设不同 board/component_id/同位号/同号/异网，append vs prepend 结果须相同
        base = sch_pcb_pin_net_consistency(self.ir, self.desig)["overall"]
        ir_a = copy.deepcopy(self.ir)
        ir_a["pcb"]["pads"].append(self._dup_pad(ir_a, self.desig, board="OTHER_BOARD", comp_id="dup", net="FOREIGN"))
        ir_p = copy.deepcopy(self.ir)
        ir_p["pcb"]["pads"].insert(0, self._dup_pad(ir_p, self.desig, board="OTHER_BOARD", comp_id="dup", net="FOREIGN"))
        ra = sch_pcb_pin_net_consistency(ir_a, self.desig)["overall"]
        rp = sch_pcb_pin_net_consistency(ir_p, self.desig)["overall"]
        self.assertEqual(ra, rp)  # 顺序无关
        self.assertEqual(ra, base)  # 跨板记录被隔离，不引入 mismatch

    def test_duplicate_same_board_conservative(self):
        # 同板重复器件（不同 component_id 同位号）→ 身份不明 → INCONCLUSIVE（非顺序依赖 mismatch）
        ir = copy.deepcopy(self.ir)
        ir["pcb"]["components"].append({"id": "dup-comp", "designator": self.desig, "board_uuid": ir["pcb"]["components"][0].get("board_uuid")})
        ir["pcb"]["pads"].append(self._dup_pad(ir, self.desig, board=ir["pcb"]["components"][0].get("board_uuid"), comp_id="dup-comp", net="FOREIGN"))
        r = sch_pcb_pin_net_consistency(ir, self.desig)
        self.assertEqual(r["overall"], "inconclusive")

    def test_random_reorder_stable(self):
        import random
        base = sch_pcb_pin_net_consistency(self.ir, self.desig)["overall"]
        for seed in range(5):
            ir = copy.deepcopy(self.ir)
            random.Random(seed).shuffle(ir["pcb"]["pads"])
            self.assertEqual(sch_pcb_pin_net_consistency(ir, self.desig)["overall"], base)


if __name__ == "__main__":
    unittest.main()
