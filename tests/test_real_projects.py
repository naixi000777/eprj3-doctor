"""真实开源工程跨类型压测发现的解析器边界条件回归测试。

本文件全部使用**自造最小合成 fixture**（tests/fixtures/real-boundary-*）与纯函数
探针，CI 不依赖网络、不加载 tmp-realscan 下的真实工程。每个 fixture 的 docstring
注明触发该边界的来源工程 URL 与许可证；fixture 本身为最小复现，**非原工程复制**，
以避免 GPL/CC-BY-SA 等许可证与本项目 MIT 的兼容性问题。

来源工程（详见 docs/REAL_PROJECT_SCAN.md）：
- STM32Ruler_Demo.eprj3 — https://github.com/klxf/STM32Ruler_Demo.eprj3 （许可证未声明）
- RealPassKeyBand — https://github.com/dfsmhfj/RealPassKeyBand （许可证未声明）
- prompt-badge-4layer — https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai （官方示例，未附 LICENSE）
- case1-555-typec-breath-led — https://github.com/linxi27667/agent-eda-flow （MIT）
"""

from __future__ import annotations

import math
import unittest
from pathlib import Path

from eprj3_doctor.project_parser import _parse_pcb_path_bbox, parse_eprj3_project
from eprj3_doctor.units import safe_float

FIXTURES = Path(__file__).resolve().parent / "fixtures"
FRAGMENTED = FIXTURES / "real-boundary-fragmented-outline" / "project"
MALFORMED = FIXTURES / "real-boundary-malformed-fields" / "project"
MIT_EXAMPLE = FIXTURES / "mit-example"


class SafeFloatTest(unittest.TestCase):
    """units.safe_float 容错数值转换（真实工程畸形坐标字段加固）。"""

    def test_valid_numbers_pass_through(self) -> None:
        self.assertEqual(safe_float(10), 10.0)
        self.assertEqual(safe_float(2.5), 2.5)
        self.assertEqual(safe_float("3.25"), 3.25)
        self.assertEqual(safe_float("  -4 "), -4.0)

    def test_missing_and_empty_degrade_to_default(self) -> None:
        self.assertEqual(safe_float(None), 0.0)
        self.assertEqual(safe_float(""), 0.0)
        self.assertEqual(safe_float(None, 40.0), 40.0)

    def test_malformed_types_never_raise(self) -> None:
        for bad in ("abc", [1, 2], {"a": 1}, True, False, "1e", object()):
            with self.subTest(value=bad):
                self.assertEqual(safe_float(bad), 0.0)

    def test_non_finite_degrades(self) -> None:
        self.assertEqual(safe_float("NaN"), 0.0)
        self.assertEqual(safe_float("Inf"), 0.0)
        self.assertEqual(safe_float(float("nan")), 0.0)
        self.assertEqual(safe_float(float("inf"), 5.0), 5.0)

    def test_warn_collects_present_but_bad(self) -> None:
        warn: list = []
        safe_float("abc", warn=warn)
        safe_float([1], warn=warn)
        safe_float(None, warn=warn)  # 缺失不算告警
        safe_float("", warn=warn)  # 空串不算告警
        safe_float(5, warn=warn)  # 合法不算告警
        self.assertEqual(len(warn), 2)
        self.assertEqual(warn[0]["reason"], "non_numeric_or_non_finite")


class PathBboxTest(unittest.TestCase):
    """_parse_pcb_path_bbox 对畸形/历史 path 的容错（真实工程板框碎片归纳）。"""

    def test_rect_path(self) -> None:
        self.assertEqual(_parse_pcb_path_bbox(["R", 0, 0, 100, 50]), (0.0, -50.0, 100.0, 0.0))
        self.assertEqual(
            _parse_pcb_path_bbox(["R", 0, 0, 100, 50, 0, 10]), (0.0, -50.0, 100.0, 0.0)
        )

    def test_malformed_rect_args_skip(self) -> None:
        # 来源：真实工程字段可能字符串化/null；R 参数非法时跳过而非崩溃。
        self.assertIsNone(_parse_pcb_path_bbox(["R", "x", 0, 100, 50]))
        self.assertIsNone(_parse_pcb_path_bbox(["R", None, None, 100, 50]))
        self.assertIsNone(_parse_pcb_path_bbox(["R", [0], 0, 100, 50]))

    def test_open_polyline_segments(self) -> None:
        # 来源：STM32Ruler 板框由开放线段拼成。
        self.assertEqual(_parse_pcb_path_bbox([0, 0, "L", 1000, 0]), (0.0, 0.0, 1000.0, 0.0))
        self.assertEqual(
            _parse_pcb_path_bbox(["M", 0, 0, "L", 100, 50]), (0.0, 0.0, 100.0, 50.0)
        )

    def test_degenerate_inputs_never_raise(self) -> None:
        for bad in ([], None, "notalist", [1, 2, 3], [[0, 0], [10, 10]], ["R", 0, 0]):
            with self.subTest(path=bad):
                self.assertIsNone(_parse_pcb_path_bbox(bad))


class FragmentedOutlineFixtureTest(unittest.TestCase):
    """碎片板框合并回归。

    来源：STM32Ruler_Demo.eprj3（https://github.com/klxf/STM32Ruler_Demo.eprj3，
    许可证未声明）实测板框由 22 段开放 POLY 线段拼成，逐段产生退化 bbox。
    本 fixture 为自造最小复现（4 段拼成 1000x500 mil 矩形），非原工程复制。
    """

    def test_fragments_merge_into_one_outline(self) -> None:
        ir = parse_eprj3_project(FRAGMENTED).to_dict()
        outlines = ir["pcb"]["board_outlines"]
        self.assertEqual(len(outlines), 1)
        o = outlines[0]
        self.assertTrue(o.get("merged"))
        self.assertEqual(o.get("fragment_count"), 4)
        self.assertEqual(len(o.get("fragments", [])), 4)
        # 并集 bbox：x[0,1000] y[-500,0] mil -> mm
        self.assertAlmostEqual(o["min_x_mm"], 0.0, places=4)
        self.assertAlmostEqual(o["max_x_mm"], 25.4, places=4)
        self.assertAlmostEqual(o["min_y_mm"], -12.7, places=4)
        self.assertAlmostEqual(o["max_y_mm"], 0.0, places=4)

    def test_merge_emits_warning(self) -> None:
        ir = parse_eprj3_project(FRAGMENTED).to_dict()
        reasons = [w["reason"] for w in ir["parse_warnings"]]
        self.assertIn("fragmented_board_outline_merged", reasons)

    def test_single_outline_mit_example_unchanged(self) -> None:
        # MIT 派生样例单段闭合板框不得被合并逻辑改变（无 merged 标记）。
        ir = parse_eprj3_project(MIT_EXAMPLE).to_dict()
        outlines = ir["pcb"]["board_outlines"]
        self.assertEqual(len(outlines), 1)
        self.assertNotIn("merged", outlines[0])
        self.assertFalse(
            any(w["reason"] == "fragmented_board_outline_merged" for w in ir["parse_warnings"])
        )


class MalformedFieldsFixtureTest(unittest.TestCase):
    """畸形字段安全拒收回归（不崩溃；坏载荷隔离并降级覆盖）。

    来源：RealPassKeyBand（https://github.com/dfsmhfj/RealPassKeyBand，许可证未声明）
    等真实工程的字段形态归纳；畸形值为自造合成，非原工程数据。
    """

    def test_parse_does_not_crash(self) -> None:
        ir = parse_eprj3_project(MALFORMED).to_dict()
        self.assertEqual(ir["summary"]["pcb_documents"], 1)
        self.assertEqual(ir["summary"]["schematic_pages"], 1)

    def test_malformed_component_coords_are_quarantined(self) -> None:
        ir = parse_eprj3_project(MALFORMED).to_dict()
        # 非法字段类型的 COMPONENT 不得以 0 坐标或非有限值进入 active IR。
        self.assertEqual(ir["pcb"]["components"], [])
        self.assertGreaterEqual(ir["parse_stats"]["payload_parse_error_records"], 1)
        warnings = [w for w in ir["parse_warnings"] if w.get("object_id") == "c1"]
        self.assertTrue(warnings)
        self.assertTrue(all(w.get("reason") == "payload_parse_error" for w in warnings))
        skipped = [s for s in ir["parse_stats"]["skipped_objects"] if s.get("object_id") == "c1"]
        self.assertTrue(skipped)
        self.assertTrue(any(
            "payload_schema_error" in str(s.get("parse_error") or s.get("detail") or "")
            and "COMPONENT.x" in str(s.get("parse_error") or s.get("detail") or "")
            for s in skipped
        ))

    def test_malformed_rect_outline_skipped_valid_kept(self) -> None:
        ir = parse_eprj3_project(MALFORMED).to_dict()
        # y1 的 R 参数非法被跳过，y2 合法保留 -> 恰好 1 个板框。
        self.assertEqual(len(ir["pcb"]["board_outlines"]), 1)

    def test_no_nan_or_inf_anywhere_in_ir(self) -> None:
        ir = parse_eprj3_project(MALFORMED).to_dict()

        def walk(obj: object) -> None:
            if isinstance(obj, float):
                self.assertTrue(math.isfinite(obj), msg=f"IR 含非有限浮点: {obj}")
            elif isinstance(obj, dict):
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    walk(v)

        walk(ir)

    def test_parse_warnings_recorded(self) -> None:
        ir = parse_eprj3_project(MALFORMED).to_dict()
        self.assertTrue(ir["parse_warnings"])
        self.assertTrue(any(w["reason"] == "payload_parse_error" for w in ir["parse_warnings"]))
        self.assertTrue(all(w["reason"] in ("payload_parse_error",) for w in ir["parse_warnings"]))
        skipped = ir["parse_stats"]["skipped_objects"]
        self.assertTrue(any(s.get("reason") == "payload_parse_error" for s in skipped))
        self.assertTrue(any(s.get("reason") == "invalid_outline_path" for s in skipped))

    def test_sch_malformed_fields_are_quarantined(self) -> None:
        ir = parse_eprj3_project(MALFORMED).to_dict()
        # 原理图坏 COMPONENT/NETLABEL/LINE 同样隔离；不得以 0 坐标进入 active IR。
        self.assertEqual(ir["schematics"]["components"], [])
        page = ir["schematics"]["pages"][0]
        self.assertFalse(any(n.get("id") == "n1" for n in page.get("net_labels", [])))
        skipped_ids = {s.get("object_id") for s in ir["parse_stats"]["skipped_objects"]
                       if s.get("reason") == "payload_parse_error"}
        self.assertTrue({"sc1", "n1", "sl1"} <= skipped_ids)


class MITCountsGuardTest(unittest.TestCase):
    """MIT 派生样例的真实解析计数不回归（10/37/26/8/0）。"""

    def test_mit_summary_counts(self) -> None:
        s = parse_eprj3_project(MIT_EXAMPLE).to_dict()["summary"]
        self.assertEqual(s["schematic_device_components"], 10)
        self.assertEqual(s["schematic_raw_components"], 37)
        self.assertEqual(s["pcb_pads"], 26)
        self.assertEqual(s["schematic_nets"], 8)
        self.assertEqual(s["pcb_nets"], 8)
        self.assertEqual(s["pcb_tracks"], 0)


if __name__ == "__main__":
    unittest.main()
