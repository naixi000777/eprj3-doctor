"""野生开源复杂 .eprj3 大板压测暴露问题的合成回归测试（纯原创合成数据，MIT）。"""
from __future__ import annotations

import unittest

from eprj3_doctor.log_parser import parse_log_text
from eprj3_doctor.physical_connectivity import CONTACT_TOLERANCE_MM, evaluate_physical_connectivity


class WildBoardLogParserCompatTests(unittest.TestCase):
    def test_dochead_numeric_timestamp_version_is_valid(self) -> None:
        log = (
            '{"type":"DOCHEAD","ticket":1}||'
            '{"docType":"SYMBOL","uuid":"u1","version":1715657288202,"editVersion":"3.2.131"}|\n'
        )
        sections = parse_log_text(log)
        self.assertEqual(len(sections), 1)
        bad = [r for r in sections[0].records if r.parse_error is not None]
        self.assertEqual(bad, [])

    def test_poly_null_path_is_accepted_without_malformed_warning(self) -> None:
        log = (
            '{"type":"DOCHEAD","ticket":1}||{"docType":"PCB","uuid":"p1","version":"1.0"}|\n'
            '{"type":"POLY","ticket":2,"id":"e8"}||'
            '{"groupId":0,"netName":"","layerId":3,"width":10,"path":null,"locked":false,"polyType":"NORMAL"}|\n'
        )
        sections = parse_log_text(log)
        self.assertEqual(len(sections), 1)
        bad = [r for r in sections[0].records if r.parse_error is not None]
        self.assertEqual(bad, [])


class WildBoardE008CompatTests(unittest.TestCase):
    @staticmethod
    def _ir(pads: list[dict], tracks: list[dict] | None = None, pours: list[dict] | None = None, components: list[dict] | None = None) -> dict:
        return {
            "pcb": {
                "pads": pads,
                "tracks": tracks or [],
                "pours": pours or [],
                "components": components or [],
                "documents": [],
                "unmodeled_copper": [],
            }
        }

    def test_multiboard_same_component_id_is_scope_isolated(self) -> None:
        # 两张 PCB 共用 component_id="e0"：P1 上 e0 在 Top(1) 应正常建模；
        # P2 上 e0 在 Bottom(2)（未经镜像校准）应保持保守 indeterminate，两者绝不能互相覆盖。
        pads = [
            {
                "id": "e0:p1", "pcb_uuid": "P1", "board_uuid": "B1",
                "source": "footprint_instance", "component_id": "e0",
                "net_name": "SIG", "pad_type": "NORMAL", "plated": True,
                "shape": "RECT", "layer_id": 1, "center_x_mm": 0.0, "center_y_mm": 0.0,
                "width_mm": 1.0, "height_mm": 1.0, "rotation_deg": 0.0,
                "hole_width_mm": 0.0, "hole_height_mm": 0.0, "file": "pcb/PCB1.epcb2", "line": 1,
            },
            {
                "id": "p1_b", "pcb_uuid": "P1", "board_uuid": "B1",
                "source": "standalone", "net_name": "SIG", "pad_type": "NORMAL", "plated": True,
                "shape": "RECT", "layer_id": 1, "center_x_mm": 5.0, "center_y_mm": 0.0,
                "width_mm": 1.0, "height_mm": 1.0, "rotation_deg": 0.0,
                "hole_width_mm": 0.0, "hole_height_mm": 0.0, "file": "pcb/PCB1.epcb2", "line": 2,
            },
            {
                "id": "e0:p2", "pcb_uuid": "P2", "board_uuid": "B2",
                "source": "footprint_instance", "component_id": "e0",
                "net_name": "SIG", "pad_type": "NORMAL", "plated": True,
                "shape": "RECT", "layer_id": 1, "center_x_mm": 0.0, "center_y_mm": 0.0,
                "width_mm": 1.0, "height_mm": 1.0, "rotation_deg": 0.0,
                "hole_width_mm": 0.0, "hole_height_mm": 0.0, "file": "pcb/PCB2.epcb2", "line": 1,
            },
            {
                "id": "p2_b", "pcb_uuid": "P2", "board_uuid": "B2",
                "source": "standalone", "net_name": "SIG", "pad_type": "NORMAL", "plated": True,
                "shape": "RECT", "layer_id": 1, "center_x_mm": 5.0, "center_y_mm": 0.0,
                "width_mm": 1.0, "height_mm": 1.0, "rotation_deg": 0.0,
                "hole_width_mm": 0.0, "hole_height_mm": 0.0, "file": "pcb/PCB2.epcb2", "line": 2,
            },
        ]
        comps = [
            {"id": "e0", "pcb_uuid": "P1", "board_uuid": "B1", "layer_id": 1},
            {"id": "e0", "pcb_uuid": "P2", "board_uuid": "B2", "layer_id": 2},
        ]
        tracks = [
            {"id": "l1", "type": "LINE", "pcb_uuid": "P1", "board_uuid": "B1", "net_name": "SIG", "layer_id": 1, "start_x_mm": 0.0, "start_y_mm": 0.0, "end_x_mm": 5.0, "end_y_mm": 0.0, "width_mm": 0.2, "file": "pcb/PCB1.epcb2", "line": 3},
            {"id": "l2", "type": "LINE", "pcb_uuid": "P2", "board_uuid": "B2", "net_name": "SIG", "layer_id": 1, "start_x_mm": 0.0, "start_y_mm": 0.0, "end_x_mm": 5.0, "end_y_mm": 0.0, "width_mm": 0.2, "file": "pcb/PCB2.epcb2", "line": 3},
        ]
        res = evaluate_physical_connectivity(self._ir(pads, tracks, components=comps), CONTACT_TOLERANCE_MM)
        self.assertEqual(res["findings"], [])
        self.assertEqual([e["scope_key"] for e in res["evaluated"]], [("pcb", "P1")])
        self.assertEqual(len(res["indeterminate"]), 1)
        self.assertEqual(res["indeterminate"][0]["pcb_uuid"], "P2")
        self.assertEqual(res["indeterminate"][0]["reason"], "unsupported_pad_layer")

    def test_suture_via_and_round_hole_residual_corner_radius(self) -> None:
        pads = [
            {
                "id": "p1", "pcb_uuid": "P1", "board_uuid": "B1",
                "source": "standalone", "net_name": "GND", "pad_type": "NORMAL", "plated": True,
                "shape": "RECT", "layer_id": 12, "center_x_mm": 0.0, "center_y_mm": 0.0,
                "width_mm": 2.0, "height_mm": 2.0, "rotation_deg": 0.0,
                "hole_type": "ROUND", "hole_width_mm": 1.2, "hole_height_mm": 1.2,
                "hole_corner_radius_mm": 0.3,  # 原生从方孔切回圆孔残留的无关角半径
                "file": "pcb/PCB1.epcb2", "line": 1,
            },
            {
                "id": "p2", "pcb_uuid": "P1", "board_uuid": "B1",
                "source": "standalone", "net_name": "GND", "pad_type": "NORMAL", "plated": True,
                "shape": "RECT", "layer_id": 2, "center_x_mm": 5.0, "center_y_mm": 0.0,
                "width_mm": 1.0, "height_mm": 1.0, "rotation_deg": 0.0,
                "hole_width_mm": 0.0, "hole_height_mm": 0.0, "file": "pcb/PCB1.epcb2", "line": 2,
            },
        ]
        tracks = [
            {"id": "l1", "type": "LINE", "pcb_uuid": "P1", "board_uuid": "B1", "net_name": "GND", "layer_id": 1, "start_x_mm": 0.0, "start_y_mm": 0.0, "end_x_mm": 5.0, "end_y_mm": 0.0, "width_mm": 0.25, "file": "pcb/PCB1.epcb2", "line": 3},
            {"id": "vs", "type": "VIA", "via_type": "SUTURE", "via_shape": None, "pcb_uuid": "P1", "board_uuid": "B1", "net_name": "GND", "layer_id": None, "center_x_mm": 5.0, "center_y_mm": 0.0, "via_diameter_mm": 0.5, "unused_inner_layers": [], "file": "pcb/PCB1.epcb2", "line": 4},
        ]
        res = evaluate_physical_connectivity(self._ir(pads, tracks), CONTACT_TOLERANCE_MM)
        self.assertEqual(res["indeterminate"], [])
        self.assertEqual(res["findings"], [])

    def test_solid_pour_with_thermal_relief_spokes_connects_pad(self) -> None:
        # 实心铜皮 [3..8, -2..2] + 热焊盘十字连线从 (0, 0) 到 (3.1, 0) 连到左侧焊盘
        pads = [
            {"id": "p1", "pcb_uuid": "P1", "board_uuid": "B1", "source": "standalone", "net_name": "GND", "pad_type": "NORMAL", "plated": True, "shape": "RECT", "layer_id": 1, "center_x_mm": 0.0, "center_y_mm": 0.0, "width_mm": 1.0, "height_mm": 1.0, "rotation_deg": 0.0, "hole_width_mm": 0.0, "hole_height_mm": 0.0, "file": "pcb/PCB1.epcb2", "line": 1},
            {"id": "p2", "pcb_uuid": "P1", "board_uuid": "B1", "source": "standalone", "net_name": "GND", "pad_type": "NORMAL", "plated": True, "shape": "RECT", "layer_id": 1, "center_x_mm": 6.0, "center_y_mm": 0.0, "width_mm": 1.0, "height_mm": 1.0, "rotation_deg": 0.0, "hole_width_mm": 0.0, "hole_height_mm": 0.0, "file": "pcb/PCB1.epcb2", "line": 2},
        ]
        pour = {
            "id": "po1", "type": "POUR", "pcb_uuid": "P1", "board_uuid": "B1",
            "net_name": "GND", "layer_id": 1, "pour_type": "SOLID", "has_poured": True,
            "width_mm": 0.25, "outline_bbox_mm": [-1.0, -3.0, 9.0, 3.0],
            "fills": [
                {"id": "f0", "fill": True, "stroke_width_raw": 0, "valid": True, "paths_mm": [[3.0, -2.0, "L", 8.0, -2.0, 8.0, 2.0, 3.0, 2.0]]},
                {"id": "sp1", "fill": False, "stroke_width_raw": 1, "valid": True, "paths_mm": [[0.0, 0.0, "L", 3.1, 0.0]]},
            ],
            "file": "pcb/PCB1.epcb2", "line": 3,
        }
        res = evaluate_physical_connectivity(self._ir(pads, pours=[pour]), CONTACT_TOLERANCE_MM)
        self.assertEqual(res["indeterminate"], [])
        self.assertEqual(res["findings"], [])

        # 若仅有描边/无实心填充，仍须保守判定为 unsupported_poured_fill_variant
        bad_pour = dict(pour)
        bad_pour["fills"] = [pour["fills"][1]]
        bad_res = evaluate_physical_connectivity(self._ir(pads, pours=[bad_pour]), CONTACT_TOLERANCE_MM)
        self.assertEqual(bad_res["findings"], [])
        self.assertEqual(bad_res["indeterminate"][0]["reason"], "unsupported_poured_fill_variant")


if __name__ == "__main__":
    unittest.main()
