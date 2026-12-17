# -*- coding: utf-8 -*-
"""Project REAL 可靠性整改 TD-005：有限 DFM 能力边界准确披露（不开发完整 DRC）。

E006 仅 LINE↔LINE 铜边间距；pad–pad 间距不在子集内（T02 官方 DRC 检出 R8_1↔J2_4 2.1mil<6mil，
离线 E006 未覆盖）。验证：极近异网焊盘对不产生 E006；覆盖诊断显式声明不覆盖且非完整 DRC 等价；
无 E006 finding 不得被描述为完整 DFM 通过。
"""
from __future__ import annotations

import unittest

from eprj3_doctor.rules import run_rules
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.rules_config import load_rules_config


def _ir_close_pads():
    # 两个极近（0.05mm）异网焊盘，无 LINE 走线 → E006 子集不覆盖 pad-pad
    pads = [
        {"id": "R8_1", "component_id": "c8", "num": "1", "net_name": "NET_A", "layer_id": 1,
         "center_x_mm": 0.0, "center_y_mm": 0.0, "width_mm": 0.5, "height_mm": 0.5, "source": "standalone"},
        {"id": "J2_4", "component_id": "c2", "num": "4", "net_name": "NET_B", "layer_id": 1,
         "center_x_mm": 0.05, "center_y_mm": 0.0, "width_mm": 0.5, "height_mm": 0.5, "source": "standalone"},
    ]
    return {"schematics": {"components": [], "pages": []},
            "pcb": {"components": [], "pads": pads, "tracks": [],
                    "documents": [{"uuid": "b1", "title": "PCB1", "board_uuid": "b1"}],
                    "board_outlines": [{"min_x_mm": -5, "min_y_mm": -5, "max_x_mm": 5, "max_y_mm": 5}]},
            "devices": {}, "nets": [], "board_association": {"unknown": []}}


class DfmBoundaryTest(unittest.TestCase):
    def test_pad_pad_clearance_not_covered(self):
        ir = _ir_close_pads()
        rep = run_rules(ir, load_rules_config())
        e006 = [f for f in rep["findings"] if f["rule_id"] == "E006"]
        self.assertEqual(e006, [])  # pad-pad 不在 E006 子集（能力边界，非误报）

    def test_coverage_scope_note_disclosed(self):
        ir = _ir_close_pads()
        cfg = load_rules_config()
        cov = build_coverage(ir, cfg, run_rules(ir, cfg))
        clearance = cov["rules"].get("clearance")
        self.assertIsNotNone(clearance)
        # 有焊盘 → executed，但必须显式声明子集边界且非完整 DRC 等价
        self.assertIn("scope_note", clearance)
        self.assertFalse(clearance["full_drc_equivalent"])
        self.assertIn("pad", clearance["scope_note"])
        self.assertIn("LINE", clearance["scope_note"])

    def test_line_clearance_still_detected(self):
        # 子集内（异网 LINE 极近）仍须检出，证明边界披露不是关闭规则
        ir = _ir_close_pads()
        ir["pcb"]["tracks"] = [
            {"id": "t1", "type": "LINE", "net_name": "NET_A", "layer_id": 1,
             "start_x_mm": 0.0, "start_y_mm": 0.0, "end_x_mm": 1.0, "end_y_mm": 0.0, "width_mm": 0.2},
            {"id": "t2", "type": "LINE", "net_name": "NET_B", "layer_id": 1,
             "start_x_mm": 0.0, "start_y_mm": 0.05, "end_x_mm": 1.0, "end_y_mm": 0.05, "width_mm": 0.2},
        ]
        rep = run_rules(ir, load_rules_config())
        e006 = [f for f in rep["findings"] if f["rule_id"] == "E006"]
        self.assertGreaterEqual(len(e006), 1)


if __name__ == "__main__":
    unittest.main()