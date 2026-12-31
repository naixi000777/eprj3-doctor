"""E008 闭合原生 POLYGON（polygon/circle）与电镀 Multi(12) SLOT 槽孔通孔焊盘回归测试。"""
from __future__ import annotations

import copy
import math
import unittest
from pathlib import Path

from eprj3_doctor.physical_connectivity import CONTACT_TOLERANCE_MM, evaluate_physical_connectivity
from eprj3_doctor.project_parser import parse_eprj3_project

REPO = Path(__file__).resolve().parents[1]
CASE3 = REPO / "benchmarks" / "ai-redesign-case3" / "project"


def _ir(pads: list[dict], tracks: list[dict] | None = None, pours: list[dict] | None = None) -> dict:
    return {
        "pcb": {
            "pads": pads,
            "tracks": tracks or [],
            "pours": pours or [],
            "components": [],
            "documents": [],
            "unmodeled_copper": [],
        }
    }


def _rect_pad(pid: str, net: str, cx: float, cy: float, w: float = 1.0, h: float = 1.0, layer: int = 1, **extra) -> dict:
    base = {
        "id": pid,
        "pcb_uuid": "P1",
        "board_uuid": "B1",
        "source": "standalone",
        "pad_type": "NORMAL",
        "plated": True,
        "shape": "RECT",
        "layer_id": layer,
        "center_x_mm": cx,
        "center_y_mm": cy,
        "width_mm": w,
        "height_mm": h,
        "rotation_deg": 0.0,
        "hole_width_mm": 0.0,
        "hole_height_mm": 0.0,
        "hole_type": None,
        "file": "pcb/PCB1.epcb2",
        "line": 1,
    }
    base.update(extra)
    base["net_name"] = net
    return base


def _poly_pad(pid: str, net: str, points: list[list[float]], layer: int = 1, closed: bool = True, **extra) -> dict:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    base = {
        "id": pid,
        "pcb_uuid": "P1",
        "board_uuid": "B1",
        "source": "standalone",
        "pad_type": "NORMAL",
        "plated": True,
        "shape": "POLYGON",
        "geometry_type": "polygon",
        "closed": closed,
        "polygon_points_mm": points,
        "layer_id": layer,
        "center_x_mm": (min(xs) + max(xs)) / 2.0,
        "center_y_mm": (min(ys) + max(ys)) / 2.0,
        "width_mm": None,
        "height_mm": None,
        "rotation_deg": 0.0,
        "hole_width_mm": 0.0,
        "hole_height_mm": 0.0,
        "hole_type": None,
        "file": "pcb/PCB1.epcb2",
        "line": 2,
    }
    base.update(extra)
    base["net_name"] = net
    return base


def _line(tid: str, net: str, a: tuple[float, float], b: tuple[float, float], w: float = 0.2, layer: int = 1) -> dict:
    return {
        "id": tid,
        "type": "LINE",
        "pcb_uuid": "P1",
        "board_uuid": "B1",
        "net_name": net,
        "layer_id": layer,
        "start_x_mm": a[0],
        "start_y_mm": a[1],
        "end_x_mm": b[0],
        "end_y_mm": b[1],
        "width_mm": w,
        "file": "pcb/PCB1.epcb2",
        "line": 10,
    }


def _arc(tid: str, net: str, s: tuple[float, float], e: tuple[float, float], angle: float = 90.0, w: float = 0.2, layer: int = 1) -> dict:
    return {
        "id": tid,
        "type": "ARC",
        "arc_type": "DOT",
        "pcb_uuid": "P1",
        "board_uuid": "B1",
        "net_name": net,
        "layer_id": layer,
        "start_x_mm": s[0],
        "start_y_mm": s[1],
        "end_x_mm": e[0],
        "end_y_mm": e[1],
        "angle": angle,
        "width_mm": w,
        "file": "pcb/PCB1.epcb2",
        "line": 11,
    }


def _via(vid: str, net: str, cx: float, cy: float, dia: float = 0.6) -> dict:
    return {
        "id": vid,
        "type": "VIA",
        "via_type": "NORMAL",
        "via_shape": "CIRCLE",
        "pcb_uuid": "P1",
        "board_uuid": "B1",
        "net_name": net,
        "layer_id": 12,
        "center_x_mm": cx,
        "center_y_mm": cy,
        "via_diameter_mm": dia,
        "file": "pcb/PCB1.epcb2",
        "line": 12,
    }


def _pour(pid: str, net: str, subpath: list, layer: int = 1) -> dict:
    return {
        "id": pid,
        "pcb_uuid": "P1",
        "board_uuid": "B1",
        "net_name": net,
        "layer_id": layer,
        "fill_style": "SOLID",
        "poured": {
            "fill": True,
            "stroke_width_mm": 0.0,
            "fills_mm": [subpath],
        },
        "file": "pcb/PCB1.epcb2",
        "line": 13,
    }


class E008PolygonPadTests(unittest.TestCase):
    def test_concave_l_polygon_line_contact_and_notch_miss(self) -> None:
        # L 形凹多边形：底边 [0..4, 0..1]，左侧立柱 [0..1, 0..4]，右上 [1..4, 1..4] 为缺口
        l_pts = [[0.0, 0.0], [4.0, 0.0], [4.0, 1.0], [1.0, 1.0], [1.0, 4.0], [0.0, 4.0]]
        poly = _poly_pad("p1", "SIG", l_pts)
        # 接入凹多边形内部实铜区（0.5, 3.0）应连通
        hit = evaluate_physical_connectivity(
            _ir([poly, _rect_pad("p2", "SIG", 6.0, 3.0)], [_line("l1", "SIG", (0.5, 3.0), (6.0, 3.0))]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(hit["findings"], [])
        self.assertEqual(hit["indeterminate"], [])
        # 落在 L 形凹缺口（2.5, 2.5）内的过孔与线段不得误判为接触多边形外接框
        miss = evaluate_physical_connectivity(
            _ir([poly, _rect_pad("p2", "SIG", 6.0, 2.5)], [_line("l1", "SIG", (2.5, 2.5), (6.0, 2.5), w=0.2)]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(miss["indeterminate"], [])
        self.assertEqual(len(miss["findings"]), 1)
        self.assertEqual(miss["findings"][0]["component_count"], 2)

    def test_polygon_contacts_via_arc_rect_ellipse_pour_and_polygon(self) -> None:
        sq = [[0.0, 0.0], [2.0, 0.0], [2.0, 2.0], [0.0, 2.0]]
        sq2 = [[1.9, 0.5], [4.0, 0.5], [4.0, 1.5], [1.9, 1.5]]
        # POLYGON <-> POLYGON 直接搭接（无额外走线时经 POUR 触发候选网）
        r_pp = evaluate_physical_connectivity(
            _ir([_poly_pad("p1", "SIG", sq), _poly_pad("p2", "SIG", sq2)], [_via("v1", "SIG", 3.0, 1.0, dia=0.4)]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(r_pp["findings"], [])
        # POLYGON <-> DOT ARC 接触
        r_arc = evaluate_physical_connectivity(
            _ir([_poly_pad("p1", "SIG", sq), _rect_pad("p2", "SIG", 4.0, 2.0)], [_arc("a1", "SIG", (2.0, 1.0), (4.0, 2.0), angle=90.0, w=0.2)]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(r_arc["findings"], [])
        # POLYGON <-> POUR 接触
        r_pour = evaluate_physical_connectivity(
            _ir(
                [_poly_pad("p1", "GND", sq), _rect_pad("p2", "GND", 5.0, 1.0)],
                pours=[_pour("po1", "GND", [1.5, -1.0, "L", 6.0, -1.0, 6.0, 3.0, 1.5, 3.0])],
            ),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(r_pour["findings"], [])

    def test_polygon_circle_variant_and_tolerance_boundary(self) -> None:
        circle_pad = {
            "id": "pc",
            "pcb_uuid": "P1",
            "board_uuid": "B1",
            "source": "standalone",
            "pad_type": "NORMAL",
            "plated": True,
            "shape": "POLYGON",
            "geometry_type": "circle",
            "circle_mm": [0.0, 0.0, 1.0],
            "layer_id": 1,
            "center_x_mm": 0.0,
            "center_y_mm": 0.0,
            "width_mm": None,
            "height_mm": None,
            "rotation_deg": 0.0,
            "hole_width_mm": 0.0,
            "hole_height_mm": 0.0,
            "hole_type": None,
            "file": "pcb/PCB1.epcb2",
            "line": 3,
            "net_name": "SIG",
        }
        touch = evaluate_physical_connectivity(
            _ir([circle_pad, _rect_pad("p2", "SIG", 5.0, 0.0)], [_line("l1", "SIG", (1.1005, 0.0), (5.0, 0.0), w=0.2)]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(touch["findings"], [])
        gap = evaluate_physical_connectivity(
            _ir([circle_pad, _rect_pad("p2", "SIG", 5.0, 0.0)], [_line("l1", "SIG", (1.105, 0.0), (5.0, 0.0), w=0.2)]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(len(gap["findings"]), 1)

    def test_unclosed_and_malformed_polygon_remain_indeterminate(self) -> None:
        pts = [[0.0, 0.0], [2.0, 0.0], [2.0, 2.0], [0.0, 2.0]]
        cases = (
            _poly_pad("p1", "SIG", pts, closed=False),
            _poly_pad("p1", "SIG", [[0.0, 0.0], [1.0, 0.0]]),
            _poly_pad("p1", "SIG", [[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]]),
            _poly_pad("p1", "SIG", pts, geometry_type="arc_poly"),
        )
        for bad in cases:
            with self.subTest(bad=bad.get("geometry_type"), closed=bad.get("closed")):
                res = evaluate_physical_connectivity(
                    _ir([bad, _rect_pad("p2", "SIG", 5.0, 0.0)], [_line("l1", "SIG", (0.0, 0.0), (5.0, 0.0))]),
                    CONTACT_TOLERANCE_MM,
                )
                self.assertEqual(res["findings"], [])
                self.assertEqual(len(res["indeterminate"]), 1)
                self.assertEqual(res["indeterminate"][0]["reason"], "unsupported_pad_shape")


class E008SlotThroughHolePadTests(unittest.TestCase):
    def test_slot_pad_bridges_outer_and_inner_layers_at_multiple_angles(self) -> None:
        for rel_angle in (0.0, 90.0, 45.0):
            with self.subTest(rel_angle=rel_angle):
                slot_pad = _rect_pad(
                    "s1", "GND", 0.0, 0.0, w=2.4, h=2.4, layer=12,
                    hole_width_mm=1.4, hole_height_mm=0.6, hole_type="SLOT", hole_relative_angle_deg=rel_angle,
                )
                # 顶层槽孔焊盘经内部 L15 铜线连到底层焊盘
                res = evaluate_physical_connectivity(
                    _ir(
                        [slot_pad, _rect_pad("p2", "GND", 6.0, 0.0, layer=2)],
                        [_line("l_in", "GND", (0.0, 0.0), (6.0, 0.0), layer=15), _via("v1", "GND", 6.0, 0.0)],
                    ),
                    CONTACT_TOLERANCE_MM,
                )
                self.assertEqual(res["findings"], [])
                self.assertEqual(res["indeterminate"], [])

    def test_slot_pad_validation_rejects_overflow_wrong_layer_and_excludes_non_plated(self) -> None:
        # 槽孔超出外铜：invalid_pad_hole_geometry
        overflow = _rect_pad(
            "s1", "GND", 0.0, 0.0, w=1.2, h=1.8, layer=12,
            hole_width_mm=1.5, hole_height_mm=0.8, hole_type="SLOT", hole_relative_angle_deg=0.0,
        )
        r_ov = evaluate_physical_connectivity(
            _ir([overflow, _rect_pad("p2", "GND", 5.0, 0.0)], [_line("l1", "GND", (0.0, 0.0), (5.0, 0.0))]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(r_ov["findings"], [])
        self.assertEqual(r_ov["indeterminate"][0]["reason"], "invalid_pad_hole_geometry")

        # 槽孔 relativeAngle=90° 时 1.5mm 长边落在 1.8mm 高度内 -> 合法通过（与 USBC1 实板同构）
        ok_rot = copy.deepcopy(overflow)
        ok_rot["hole_relative_angle_deg"] = 90.0
        r_ok = evaluate_physical_connectivity(
            _ir([ok_rot, _rect_pad("p2", "GND", 5.0, 0.0)], [_line("l1", "GND", (0.0, 0.0), (5.0, 0.0))]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(r_ok["findings"], [])
        self.assertEqual(r_ok["indeterminate"], [])

        # 非 Multi(12) 层的槽孔 -> unsupported_pad_layer
        wrong_layer = copy.deepcopy(ok_rot)
        wrong_layer["layer_id"] = 1
        r_wl = evaluate_physical_connectivity(
            _ir([wrong_layer, _rect_pad("p2", "GND", 5.0, 0.0)], [_line("l1", "GND", (0.0, 0.0), (5.0, 0.0))]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(r_wl["indeterminate"][0]["reason"], "unsupported_pad_layer")

        # 非电镀槽孔不作为导体参与连通图
        npth = copy.deepcopy(ok_rot)
        npth["plated"] = False
        r_npth = evaluate_physical_connectivity(
            _ir([npth, _rect_pad("p2", "GND", 5.0, 0.0)], [_line("l1", "GND", (0.0, 0.0), (5.0, 0.0))]),
            CONTACT_TOLERANCE_MM,
        )
        self.assertEqual(r_npth["evaluated"], [])
        self.assertEqual(r_npth["indeterminate"], [])


class E008Case3FullBoardCoverageTests(unittest.TestCase):
    def test_esp32_weather_station_reaches_29_of_29_zero_indeterminate(self) -> None:
        ir = parse_eprj3_project(CASE3).to_dict()
        res = evaluate_physical_connectivity(ir, CONTACT_TOLERANCE_MM)
        self.assertEqual(res["candidate_net_count"], 29)
        self.assertEqual(len(res["evaluated"]), 29)
        self.assertEqual(res["indeterminate"], [])
        self.assertEqual(res["findings"], [])
        # 确认 4 个 USBC1 槽孔焊盘已记录 relativeAngle=90° 且被完整建模
        slots = [p for p in ir["pcb"]["pads"] if p.get("hole_type") == "SLOT"]
        self.assertEqual(len(slots), 4)
        self.assertTrue(all(math.isclose(p["hole_relative_angle_deg"], 90.0) for p in slots))


if __name__ == "__main__":
    unittest.main()
