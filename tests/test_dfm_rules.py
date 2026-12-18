"""DFM 产线级规则（E006 走线铜边间距预检查 / W004 同心圆形孔环 / W005 测试点统计建议）测试。

按 lead 战略改向口径：
- E006 仅 LINE↔LINE 有限几何范围离线 DFM 预检查（不替代投板前完整 DRC）；
  ARC/矩形焊盘/铺铜/槽孔/拼板实例不覆盖；unknown 网络不判异网；交叉/平行/共线/退化正确处理。
- W004 仅同心圆形孔子集；偏心/槽孔/非圆/无铜孔跳过。
- W005 统计建议 severity=info，默认关闭；措辞「未识别到显式测试点」。
- 三规则 NA 语义：无支持对象静默返回空。
- 阈值边界 ±0.001/±0.010mm 五档微型用例。
覆盖：正例/反例、好板 standard 0 findings 回归、precision 档 W005 开启差异、三个新 fixture 对照。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import DEFAULT_RULES_CONFIG, load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO_ROOT / "tests" / "fixtures" / "good-board" / "project"
MIT_EXAMPLE = REPO_ROOT / "tests" / "fixtures" / "mit-example"
FIXTURES_DIR = REPO_ROOT / "tests" / "fixtures"

# 与 tests/test_rules.py bad_05 同模板的 5mil VCC 细线（验证新规则不对其误报）
THIN_VCC_LINE = (
    '{"type":"LINE","ticket":9998,"id":"bad_thin_vcc"}||'
    '{"partitionId":"","groupId":0,"netName":"VCC","layerId":1,'
    '"startX":300,"startY":300,"endX":500,"endY":300,"width":5,'
    '"locked":false,"zIndex":-1}|\n'
)


def _pad(
    pid: str,
    net: str | None,
    x: float,
    y: float,
    w: float = 1.0,
    h: float = 1.0,
    layer: int = 1,
    comp: str | None = None,
    des: str | None = None,
    plated: bool = True,
    pad_type: str = "NORMAL",
    hole_w: float = 0.0,
    hole_h: float = 0.0,
    source: str = "standalone",
    num: str = "1",
    line: int = 10,
) -> dict:
    return {
        "id": pid,
        "num": num,
        "component_id": comp,
        "component_designator": des,
        "net_name": net,
        "layer_id": layer,
        "pad_type": pad_type,
        "shape": "ELLIPSE" if w == h else "RECT",
        "width_mm": w,
        "height_mm": h,
        "hole_width_mm": hole_w,
        "hole_height_mm": hole_h,
        "center_x_mm": x,
        "center_y_mm": y,
        "center_x_mil": round(x / 0.0254, 6),
        "center_y_mil": round(y / 0.0254, 6),
        "plated": plated,
        "source": source,
        "file": "pcb/PCB1.epcb2",
        "line": line,
    }


def _track(
    tid: str,
    net: str | None,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    w: float = 0.2,
    layer: int = 1,
    ttype: str = "LINE",
    line: int = 20,
) -> dict:
    return {
        "id": tid,
        "type": ttype,
        "net_name": net,
        "layer_id": layer,
        "start_x_mm": x1,
        "start_y_mm": y1,
        "end_x_mm": x2,
        "end_y_mm": y2,
        "width_mm": w,
        "file": "pcb/PCB1.epcb2",
        "line": line,
    }


def _via(
    tid: str,
    net: str | None,
    x: float,
    y: float,
    vd: float = 0.6,
    hd: float = 0.3,
    line: int = 30,
) -> dict:
    return {
        "id": tid,
        "type": "VIA",
        "net_name": net,
        "center_x_mm": x,
        "center_y_mm": y,
        "center_x_mil": round(x / 0.0254, 6),
        "center_y_mil": round(y / 0.0254, 6),
        "via_diameter_mm": vd,
        "hole_diameter_mm": hd,
        "file": "pcb/PCB1.epcb2",
        "line": line,
    }


def _ir(pads=(), tracks=()) -> dict:
    return {
        "project": {"name": "synthetic-dfm"},
        "pcb": {
            "pads": list(pads),
            "tracks": list(tracks),
            "documents": [{"title": "PCB1", "file": "pcb/PCB1.epcb2"}],
            "board_outlines": [
                {"min_x_mm": -50, "min_y_mm": -50, "max_x_mm": 50, "max_y_mm": 50}
            ],
        },
        "schematics": {"components": [], "pages": []},
    }


def _cfg(**rule_overrides) -> dict:
    cfg = load_rules_config()
    for key, over in rule_overrides.items():
        cfg["rules"][key].update(over)
    return cfg


def _hits(report: dict, rule_key: str) -> list[dict]:
    return [f for f in report["findings"] if f["rule_key"] == rule_key]


class ClearanceLineOnlyTest(unittest.TestCase):
    """E006 仅 LINE↔LINE 有限几何预检查：正例 / 反例 / 层集合 / unknown / 线段形态。"""

    def test_parallel_different_net_close_reports_e006(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 0, 0.3, 2, 0.3, w=0.2, line=21),
        ])
        hits = _hits(run_rules(ir), "clearance")
        self.assertEqual(len(hits), 1)
        f = hits[0]
        self.assertEqual(f["rule_id"], "E006")
        self.assertEqual(f["severity"], "error")
        self.assertAlmostEqual(f["extra"]["distance_mm"], 0.1, places=5)
        self.assertEqual(f["extra"]["threshold_mm"], 0.15)
        self.assertEqual(f["extra"]["pair_ids"], ["a", "b"])
        self.assertEqual(f["extra"]["net_a"], "NET_A")
        self.assertEqual(f["extra"]["net_b"], "NET_B")
        self.assertEqual(f["extra"]["file_a"], "pcb/PCB1.epcb2")
        self.assertEqual(f["extra"]["line_a"], 20)
        self.assertEqual(f["extra"]["line_b"], 21)
        self.assertEqual(f["location"]["file"], "pcb/PCB1.epcb2")
        self.assertIn("不替代投板前完整 DRC", f["message"])

    def test_same_net_close_passes(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_A", 0, 0.3, 2, 0.3, w=0.2),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_both_unknown_net_not_judged_different(self) -> None:
        ir = _ir(tracks=[
            _track("a", "", 0, 0, 2, 0, w=0.2),
            _track("b", "", 0, 0.3, 2, 0.3, w=0.2),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_one_unknown_net_not_judged_different(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", None, 0, 0.3, 2, 0.3, w=0.2),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_crossing_different_net_reports_zero(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", -1, 0, 1, 0, w=0.2),
            _track("b", "NET_B", 0, -1, 0, 1, w=0.2),
        ])
        hits = _hits(run_rules(ir), "clearance")
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0]["extra"]["distance_mm"], 0.0, places=6)

    def test_collinear_overlap_different_net_reports_zero(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 1, 0, 3, 0, w=0.2),
        ])
        hits = _hits(run_rules(ir), "clearance")
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0]["extra"]["distance_mm"], 0.0, places=6)

    def test_sliver_and_zero_length_lines_are_not_treated_as_loaded_tracks(self) -> None:
        # 官方运行时不会加载近零长度的 LINE 源片段；E006 对这类记录静默过滤。
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 0, 0, w=0.2),
            _track("b", "NET_B", 0.25, 0, 2, 0, w=0.2),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_micro_line_below_loadable_threshold_is_filtered_but_normal_line_still_checked(self) -> None:
        micro = _ir(tracks=[
            _track("sliver", "NET_A", 0, 0, 0.0016, 0, w=0.2),
            _track("other", "NET_B", 0.25, 0, 2, 0.25, w=0.1),
        ])
        self.assertEqual(_hits(run_rules(micro), "clearance"), [])
        borderline = _ir(tracks=[
            _track("loadable", "NET_A", 0, 0, 0.002, 0, w=0.2),
            _track("other", "NET_B", 0.25, 0, 2, 0.25, w=0.1),
        ])
        hits = _hits(run_rules(borderline), "clearance")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["pair_ids"], ["loadable", "other"])

    def test_different_layers_passes(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", -1, 0, 1, 0, layer=1),
            _track("b", "NET_B", 0, -1, 0, 1, layer=2),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_layer12_multi_cross_layer_reports(self) -> None:
        # layer 12=Multi 视为同时存在 1 与 2，与 layer 2 求交非空 -> 跨层命中
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2, layer=12),
            _track("b", "NET_B", 0, 0.3, 2, 0.3, w=0.2, layer=2),
        ])
        hits = _hits(run_rules(ir), "clearance")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["layer_id"], 2)

    def test_non_conductive_layer_ignored(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, layer=3),
            _track("b", "NET_B", 0, 0.05, 2, 0.05, layer=11),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_arc_not_covered(self) -> None:
        # ARC 不在 E006 覆盖范围：即使贴近异网 LINE 也不报
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("arc", "NET_B", 0, 0.3, 2, 0.3, w=0.2, ttype="ARC"),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_pads_not_covered(self) -> None:
        # 矩形焊盘不在 E006 覆盖范围
        ir = _ir(
            pads=[_pad("p", "NET_B", 0, 0.25, w=1, h=1)],
            tracks=[_track("a", "NET_A", 0, 0, 2, 0, w=0.2)],
        )
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_via_not_covered_by_clearance(self) -> None:
        ir = _ir(
            tracks=[
                _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
                _via("v", "NET_B", 0, 0.25, vd=0.4),
            ]
        )
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_threshold_configurable(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 0, 0.4, 2, 0.4, w=0.2),  # gap 0.2mm
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])
        hits = _hits(run_rules(ir, _cfg(clearance={"min_clearance_mm": 0.25})), "clearance")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["threshold_mm"], 0.25)

    def test_far_pairs_pruned_no_report(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0),
            _track("b", "NET_B", 0, 5, 2, 5),
        ])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_disabled_rule_silences(self) -> None:
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 0, 0.3, 2, 0.3, w=0.2),
        ])
        self.assertEqual(_hits(run_rules(ir, _cfg(clearance={"enabled": False})), "clearance"), [])

    def test_na_no_line_objects_silent(self) -> None:
        # NA 语义：无 LINE 支持对象 -> 静默空（仅有焊盘/ARC/VIA 也不触发）
        ir = _ir(pads=[_pad("p", "NET_A", 0, 0)], tracks=[_via("v", "NET_B", 0, 0)])
        self.assertEqual(_hits(run_rules(ir), "clearance"), [])

    def test_threshold_boundary_five_tiers(self) -> None:
        # 固定铜边 gap=0.15mm，阈值取 0.15 + {-0.010,-0.001,0,+0.001,+0.010}
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 0, 0.35, 2, 0.35, w=0.2),  # 0.35-0.1-0.1=0.15
        ])
        expected = [0, 0, 0, 1, 1]
        for offset, want in zip((-0.010, -0.001, 0.0, 0.001, 0.010), expected):
            with self.subTest(offset=offset):
                thr = round(0.15 + offset, 6)
                hits = _hits(run_rules(ir, _cfg(clearance={"min_clearance_mm": thr})), "clearance")
                self.assertEqual(len(hits), want)

    def test_half_step_rounding_tolerance_both_sides(self) -> None:
        # 铜边间距 0.1495mm，阈值 0.150mm：差 0.0005mm 正好等于半显示步长 → 不判违规。
        # 0.1494mm 差 0.0006mm，超过舍入分辨力 → 仍应报 E006（不是一律放宽阈值）。
        base = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 0, 0.3495, 2, 0.3495, w=0.2),
        ])
        self.assertEqual(_hits(run_rules(base), "clearance"), [])
        beyond = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 0, 0.3494, 2, 0.3494, w=0.2),
        ])
        hits = _hits(run_rules(beyond), "clearance")
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0]["extra"]["distance_mm"], 0.1494, places=6)

    def test_threshold_exact_value_from_realpasskeyband_boundary_is_suppressed(self) -> None:
        # 来自公开工程测量的数值边界：显示距离 0.101717mm，阈值 0.10199878mm，
        # 差 0.00028178mm < 0.0005mm 的显示舍入容差；避免把不可分辨的差当实质违规。
        ir = _ir(tracks=[
            _track("a", "NET_A", 0, 0, 2, 0, w=0.2),
            _track("b", "NET_B", 0, 0.301717, 2, 0.301717, w=0.2),
        ])
        self.assertEqual(_hits(run_rules(ir, _cfg(clearance={"min_clearance_mm": 0.10199878})), "clearance"), [])


class AnnularRingCircularSubsetTest(unittest.TestCase):
    """W004 同心圆形孔子集：正例 / 反例（NPTH/HOLE/无孔/槽孔/非圆）/ VIA。"""

    def test_thin_ring_circular_pad_reports_w004(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.524, h=1.524, hole_w=1.484, hole_h=1.484)])
        hits = _hits(run_rules(ir), "annular_ring")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["rule_id"], "W004")
        self.assertEqual(hits[0]["severity"], "warning")
        self.assertAlmostEqual(hits[0]["extra"]["ring_mm"], 0.02, places=5)
        self.assertEqual(hits[0]["extra"]["kind"], "pad")
        self.assertAlmostEqual(hits[0]["extra"]["pad_diameter_mm"], 1.524, places=6)
        self.assertEqual(hits[0]["location"]["file"], "pcb/PCB1.epcb2")

    def test_good_ring_pad_passes(self) -> None:
        # 好板独立焊盘规格：外径 1.524mm、孔 0.9144mm -> 环 0.3048mm
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.524, h=1.524, hole_w=0.9144, hole_h=0.9144)])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_npth_same_dims_passes(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.524, h=1.524, hole_w=1.484, hole_h=1.484, plated=False)])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_hole_pad_type_passes(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.524, h=1.524, hole_w=1.484, hole_h=1.484, pad_type="HOLE")])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_smd_no_hole_passes(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=0.3, h=0.3)])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_slot_hole_skipped(self) -> None:
        # 槽孔（hole 两轴不等）不在同心圆形孔子集 -> 跳过，不偷偷套公式
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.6, h=1.6, hole_w=0.8, hole_h=1.2)])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_non_circular_pad_skipped(self) -> None:
        # 非圆焊盘（width!=height）跳过
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.0, h=1.6, hole_w=0.8, hole_h=0.8)])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_via_thin_ring_reports(self) -> None:
        ir = _ir(tracks=[_via("v", "GND", 0, 0, vd=0.5, hd=0.4)])
        hits = _hits(run_rules(ir), "annular_ring")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["kind"], "via")
        self.assertAlmostEqual(hits[0]["extra"]["ring_mm"], 0.05, places=6)

    def test_via_ring_exactly_at_threshold_passes(self) -> None:
        ir = _ir(tracks=[_via("v", "GND", 0, 0, vd=0.6, hd=0.3)])  # 环 0.15 == 阈值
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_via_missing_diameter_skipped(self) -> None:
        ir = _ir(tracks=[_via("v", "GND", 0, 0, vd=0.6, hd=0.0)])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_negative_ring_reports(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.0, h=1.0, hole_w=1.2, hole_h=1.2)])
        hits = _hits(run_rules(ir), "annular_ring")
        self.assertEqual(len(hits), 1)
        self.assertLess(hits[0]["extra"]["ring_mm"], 0)

    def test_threshold_configurable(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.0, h=1.0, hole_w=0.76, hole_h=0.76)])  # 环 0.12
        self.assertEqual(len(_hits(run_rules(ir), "annular_ring")), 1)
        self.assertEqual(
            _hits(run_rules(ir, _cfg(annular_ring={"min_annular_ring_mm": 0.10})), "annular_ring"), []
        )

    def test_disabled_rule_silences(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.524, h=1.524, hole_w=1.484, hole_h=1.484)])
        self.assertEqual(_hits(run_rules(ir, _cfg(annular_ring={"enabled": False})), "annular_ring"), [])

    def test_na_no_supported_pads_silent(self) -> None:
        # NA 语义：仅槽孔/非圆/NPTH/无孔 -> 无支持对象，静默空
        ir = _ir(pads=[
            _pad("slot", "GND", 0, 0, w=1.6, h=1.6, hole_w=0.8, hole_h=1.2),
            _pad("rect", "GND", 2, 0, w=1.0, h=1.6, hole_w=0.8, hole_h=0.8),
            _pad("npth", "GND", 4, 0, w=1.5, h=1.5, hole_w=1.4, hole_h=1.4, plated=False),
            _pad("smd", "GND", 6, 0, w=0.3, h=0.3),
        ])
        self.assertEqual(_hits(run_rules(ir), "annular_ring"), [])

    def test_threshold_boundary_five_tiers(self) -> None:
        # 固定环宽 0.15mm（外径 1.0、孔 0.7），阈值取 0.15 + {-0.010,-0.001,0,+0.001,+0.010}
        ir = _ir(pads=[_pad("a", "GND", 0, 0, w=1.0, h=1.0, hole_w=0.7, hole_h=0.7)])
        expected = [0, 0, 0, 1, 1]
        for offset, want in zip((-0.010, -0.001, 0.0, 0.001, 0.010), expected):
            with self.subTest(offset=offset):
                thr = round(0.15 + offset, 6)
                hits = _hits(run_rules(ir, _cfg(annular_ring={"min_annular_ring_mm": thr})), "annular_ring")
                self.assertEqual(len(hits), want)


class TestpointCoverageInfoTest(unittest.TestCase):
    """W005 统计建议 severity=info：默认关闭 opt-in / 触达点判定 / precision 档差异。"""

    def test_default_disabled_no_w005(self) -> None:
        ir = _ir(pads=[_pad("a", "VCC", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("b", "VCC", 2, 0, comp="c2", source="footprint_instance")])
        self.assertEqual(_hits(run_rules(ir), "testpoint_coverage"), [])

    def test_enabled_vcc_without_testpoint_reports_info(self) -> None:
        ir = _ir(pads=[_pad("a", "VCC", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("b", "VCC", 2, 0, comp="c2", source="footprint_instance")])
        hits = _hits(run_rules(ir, _cfg(testpoint_coverage={"enabled": True})), "testpoint_coverage")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["rule_id"], "W005")
        self.assertEqual(hits[0]["severity"], "info")
        self.assertEqual(hits[0]["location"]["net_name"], "VCC")
        self.assertIn("未识别到显式测试点", hits[0]["message"])
        self.assertNotIn("不可测试", hits[0]["message"])

    def test_standalone_pad_satisfies(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("tp", "GND", 5, 5, source="standalone")])
        self.assertEqual(
            _hits(run_rules(ir, _cfg(testpoint_coverage={"enabled": True})), "testpoint_coverage"), []
        )

    def test_via_satisfies(self) -> None:
        ir = _ir(
            pads=[_pad("a", "VCC", 0, 0, comp="c1", source="footprint_instance"),
                  _pad("b", "VCC", 2, 0, comp="c2", source="footprint_instance")],
            tracks=[_via("v", "VCC", 1, 0)],
        )
        self.assertEqual(
            _hits(run_rules(ir, _cfg(testpoint_coverage={"enabled": True})), "testpoint_coverage"), []
        )

    def test_non_power_net_not_checked(self) -> None:
        ir = _ir(pads=[_pad("a", "SIG1", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("b", "SIG1", 2, 0, comp="c2", source="footprint_instance")])
        self.assertEqual(
            _hits(run_rules(ir, _cfg(testpoint_coverage={"enabled": True})), "testpoint_coverage"), []
        )

    def test_net_without_pads_not_checked(self) -> None:
        ir = _ir(tracks=[_track("t", "VCC", 0, 0, 1, 0)])
        self.assertEqual(
            _hits(run_rules(ir, _cfg(testpoint_coverage={"enabled": True})), "testpoint_coverage"), []
        )

    def test_custom_net_patterns(self) -> None:
        ir = _ir(pads=[_pad("a", "SIG1", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("b", "SIG1", 2, 0, comp="c2", source="footprint_instance"),
                       _pad("c", "VCC", 4, 0, comp="c3", source="footprint_instance"),
                       _pad("d", "VCC", 6, 0, comp="c4", source="footprint_instance")])
        hits = _hits(
            run_rules(ir, _cfg(testpoint_coverage={"enabled": True, "net_patterns": [r"^SIG"]})),
            "testpoint_coverage",
        )
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["location"]["net_name"], "SIG1")

    def test_npth_standalone_does_not_satisfy(self) -> None:
        ir = _ir(pads=[_pad("a", "GND", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("b", "GND", 2, 0, comp="c2", source="footprint_instance"),
                       _pad("mh", "GND", 5, 5, source="standalone", plated=False)])
        hits = _hits(run_rules(ir, _cfg(testpoint_coverage={"enabled": True})), "testpoint_coverage")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["location"]["net_name"], "GND")

    def test_info_does_not_block_passed(self) -> None:
        ir = _ir(pads=[_pad("a", "VCC", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("b", "VCC", 2, 0, comp="c2", source="footprint_instance")])
        rep = run_rules(ir, _cfg(testpoint_coverage={"enabled": True}))
        self.assertTrue(rep["summary"]["passed"])
        self.assertEqual(rep["summary"]["error"], 0)
        self.assertEqual(rep["summary"]["warning"], 0)
        self.assertGreaterEqual(rep["summary"]["info"], 1)

    def test_na_no_matching_nets_silent(self) -> None:
        # NA 语义：无匹配电源网 -> 静默空
        ir = _ir(pads=[_pad("a", "SIG1", 0, 0, comp="c1", source="footprint_instance"),
                       _pad("b", "SIG1", 2, 0, comp="c2", source="footprint_instance")])
        self.assertEqual(
            _hits(run_rules(ir, _cfg(testpoint_coverage={"enabled": True})), "testpoint_coverage"), []
        )

    def test_precision_profile_enables_on_good_board(self) -> None:
        ir = parse_eprj3_project(GOOD_BOARD).to_dict()
        std = run_rules(ir, load_rules_config(profile="jlcpcb-standard"))
        prec = run_rules(ir, load_rules_config(profile="jlcpcb-precision"))
        self.assertEqual(_hits(std, "testpoint_coverage"), [])
        prec_hits = _hits(prec, "testpoint_coverage")
        self.assertEqual(len(prec_hits), 1)
        self.assertEqual(prec_hits[0]["location"]["net_name"], "VCC")  # GND 有独立焊盘故不报
        self.assertEqual(prec_hits[0]["severity"], "info")
        self.assertEqual(prec["summary"]["error"], 0)


class GoodBoardDfmRegressionTest(unittest.TestCase):
    """神圣不变量：好板 / MIT 派生样例 standard 档 0 findings；新规则不引入误报。"""

    def test_good_board_standard_zero_findings(self) -> None:
        rep = run_rules(parse_eprj3_project(GOOD_BOARD).to_dict())
        self.assertEqual(rep["summary"]["total_findings"], 0)
        self.assertTrue(rep["summary"]["passed"])

    def test_mit_example_standard_zero_findings(self) -> None:
        rep = run_rules(parse_eprj3_project(MIT_EXAMPLE).to_dict())
        self.assertEqual(rep["summary"]["total_findings"], 0)
        self.assertTrue(rep["summary"]["passed"])

    def test_good_board_relaxed_zero_findings(self) -> None:
        rep = run_rules(
            parse_eprj3_project(GOOD_BOARD).to_dict(), load_rules_config(profile="prototype-relaxed")
        )
        self.assertEqual(rep["summary"]["total_findings"], 0)

    def test_good_board_precision_only_w005_info_vcc(self) -> None:
        rep = run_rules(
            parse_eprj3_project(GOOD_BOARD).to_dict(), load_rules_config(profile="jlcpcb-precision")
        )
        self.assertEqual(rep["summary"]["error"], 0)
        self.assertEqual(rep["summary"]["warning"], 0)
        self.assertEqual(rep["summary"]["info"], 1)
        self.assertEqual({f["rule_id"] for f in rep["findings"]}, {"W005"})

    def test_thin_vcc_line_no_dfm_false_positive(self) -> None:
        # 好板 + 5mil VCC 细线：关闭 E004 后新 DFM 规则不得误报（与既有测试不变量一致）
        import shutil

        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp) / "board"
            shutil.copytree(GOOD_BOARD, board)
            pcb = board / "pcb" / "PCB1.epcb2"
            text = pcb.read_text(encoding="utf-8")
            if not text.endswith("\n"):
                text += "\n"
            pcb.write_text(text + THIN_VCC_LINE, encoding="utf-8")
            cfg = _cfg(track_width_current={"enabled": False})
            rep = run_rules(parse_eprj3_project(board).to_dict(), cfg)
            self.assertEqual(rep["summary"]["total_findings"], 0)


class DfmConfigTest(unittest.TestCase):
    """DEFAULT 三规则条目（含 description 措辞 / severity）与三档阈值覆盖。"""

    def test_default_config_contains_new_rules(self) -> None:
        rules = DEFAULT_RULES_CONFIG["rules"]
        self.assertEqual(rules["clearance"]["id"], "E006")
        self.assertEqual(rules["clearance"]["severity"], "error")
        self.assertTrue(rules["clearance"]["enabled"])
        self.assertEqual(rules["clearance"]["min_clearance_mm"], 0.15)
        self.assertIn("不替代投板前完整 DRC", rules["clearance"]["description"])
        self.assertEqual(rules["annular_ring"]["id"], "W004")
        self.assertEqual(rules["annular_ring"]["severity"], "warning")
        self.assertTrue(rules["annular_ring"]["enabled"])
        self.assertEqual(rules["annular_ring"]["min_annular_ring_mm"], 0.15)
        self.assertEqual(rules["testpoint_coverage"]["id"], "W005")
        self.assertEqual(rules["testpoint_coverage"]["severity"], "info")
        self.assertFalse(rules["testpoint_coverage"]["enabled"])

    def test_profile_overrides(self) -> None:
        prec = load_rules_config(profile="jlcpcb-precision")["rules"]
        self.assertEqual(prec["clearance"]["min_clearance_mm"], 0.09)
        self.assertEqual(prec["annular_ring"]["min_annular_ring_mm"], 0.10)
        self.assertTrue(prec["testpoint_coverage"]["enabled"])
        relax = load_rules_config(profile="prototype-relaxed")["rules"]
        self.assertEqual(relax["clearance"]["min_clearance_mm"], 0.10)
        self.assertEqual(relax["annular_ring"]["min_annular_ring_mm"], 0.10)
        self.assertFalse(relax["testpoint_coverage"]["enabled"])
        self.assertEqual(load_rules_config(profile="jlcpcb-standard"), DEFAULT_RULES_CONFIG)


class DfmFixtureSuiteTest(unittest.TestCase):
    """三个新 fixture 的 run.py 对照 expected.json（好板副本 + 定向变异）。"""

    def test_dfm_fixtures_match_expected(self) -> None:
        for case_name in ("dfm-clearance", "dfm-annular", "dfm-testpoint"):
            with self.subTest(case=case_name):
                run_py = FIXTURES_DIR / case_name / "run.py"
                self.assertTrue(run_py.is_file(), f"缺少脚本: {run_py}")
                env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
                proc = subprocess.run(
                    [sys.executable, str(run_py)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                    env=env,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    msg=f"{case_name} 失败:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
                )


if __name__ == "__main__":
    unittest.main()
