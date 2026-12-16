"""RC3 M4 修改影响分析测试（可靠子集）+ MCP analyze_impact 工具。"""
from __future__ import annotations

import unittest
from pathlib import Path

from eprj3_doctor.impact import analyze_impact, net_presence_crosscheck
from eprj3_doctor.project_parser import parse_eprj3_project

try:
    from tests.test_mcp import _run_session, _initialize, _call, _by_id, GOOD_BOARD
except ModuleNotFoundError:
    from test_mcp import _run_session, _initialize, _call, _by_id, GOOD_BOARD


def _ir():
    return {
        "pcb": {
            "components": [
                {"id": "c1", "designator": "U1", "board_uuid": "b1", "x_mm": 0, "y_mm": 0},
                {"id": "c2", "designator": "C1", "board_uuid": "b1", "x_mm": 2, "y_mm": 0},
                {"id": "c3", "designator": "R1", "board_uuid": "b1", "x_mm": 4, "y_mm": 0},
            ],
            "pads": [
                {"id": "c1:1", "component_id": "c1", "component_designator": "U1", "num": "1", "net_name": "VCC"},
                {"id": "c1:2", "component_id": "c1", "component_designator": "U1", "num": "2", "net_name": "GND"},
                {"id": "c2:1", "component_id": "c2", "component_designator": "C1", "num": "1", "net_name": "VCC"},
                {"id": "c2:2", "component_id": "c2", "component_designator": "C1", "num": "2", "net_name": "GND"},
                {"id": "c3:1", "component_id": "c3", "component_designator": "R1", "num": "1", "net_name": "SIG"},
            ],
            "tracks": [
                {"type": "LINE", "net_name": "VCC"}, {"type": "VIA", "net_name": "VCC"},
                {"type": "LINE", "net_name": "GND"},
            ],
        },
        "nets": [
            {"name": "VCC", "sources": ["pcb", "schematic"]},
            {"name": "GND", "sources": ["pcb", "schematic"]},
            {"name": "SIG", "sources": ["pcb"]},
            {"name": "NC_ONLY", "sources": ["schematic"]},
        ],
    }


class ImpactUnitTest(unittest.TestCase):
    def test_impact_u1(self):
        r = analyze_impact(_ir(), "U1")
        self.assertTrue(r["found"])
        self.assertEqual(r["affected_nets"], ["GND", "VCC"])
        self.assertEqual(r["affected_components"], ["C1"])  # R1 在 SIG，不共网
        vcc = next(n for n in r["nets"] if n["net"] == "VCC")
        self.assertEqual(vcc["track_count"], 1)
        self.assertEqual(vcc["via_count"], 1)
        self.assertEqual(vcc["connected_components"], ["C1"])

    def test_component_not_found(self):
        r = analyze_impact(_ir(), "NOPE")
        self.assertFalse(r["found"])

    def test_net_presence_crosscheck(self):
        r = net_presence_crosscheck(_ir())
        self.assertEqual(r["schematic_only_nets"], ["NC_ONLY"])
        self.assertEqual(r["pcb_only_nets"], ["SIG"])
        self.assertEqual(r["counts"]["both"], 2)


class ImpactRealBoardTest(unittest.TestCase):
    def test_good_board_impact(self):
        ir = parse_eprj3_project(GOOD_BOARD).to_dict()
        desig = ir["pcb"]["components"][0]["designator"]
        r = analyze_impact(ir, desig)
        self.assertTrue(r["found"])
        self.assertIn("affected_nets", r)
        self.assertIn("affected_components", r)


class McpAnalyzeImpactTest(unittest.TestCase):
    def test_mcp_analyze_impact(self):
        msgs = [_initialize(1), _call(2, "analyze_impact", {"project_path": str(GOOD_BOARD), "designator": "R1"})]
        by = _by_id(_run_session(msgs))
        s = by[2]["result"].get("structuredContent", {})
        self.assertIn("net_presence", s)
        self.assertIn("impact", s)
        self.assertTrue(s["impact"]["found"])

    def test_mcp_tools_list_has_12(self):
        by = _by_id(_run_session([_initialize(1), _call(2, "analyze_impact", {"project_path": str(GOOD_BOARD)})]))
        self.assertIn("net_presence", by[2]["result"]["structuredContent"])


if __name__ == "__main__":
    unittest.main()