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

import json
import math
import unittest
from pathlib import Path

from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.log_parser import parse_log_line, parse_log_text
from eprj3_doctor.pad_geometry import analyze_pad_path
from eprj3_doctor.project_parser import _build_pad_entry, _parse_pcb_path_bbox, parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config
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

    def test_lossless_fragment_normalization_keeps_full_parse_coverage(self) -> None:
        ir = parse_eprj3_project(FRAGMENTED).to_dict()
        # 该最小夹具历史索引未声明 board profile，独立造成 board_association_unknown；
        # 这里单独隔离板归属变量，验证“无损分片合并”本身不再把解析覆盖降级。
        ir["board_association"]["unknown"] = []
        cfg = load_rules_config(project_dir=FRAGMENTED.parent)
        cov = build_coverage(ir, cfg, run_rules(ir, cfg))
        self.assertEqual(cov["coverage_status"], "FULL")
        self.assertEqual(cov["parse_error_records"], 0)
        self.assertEqual(cov["unsupported_native_variant_records"], 0)
        # 审计信息仍保留，不因 coverage 不降级而消失。
        self.assertIn("fragmented_board_outline_merged", {w["reason"] for w in ir["parse_warnings"]})
        self.assertIn("fragmented_board_outline_merged", {s["reason"] for s in cov["skipped_objects"]})
        self.assertEqual(cov["skipped_objects_count"], len(cov["skipped_objects"]))
        self.assertEqual(len(ir["pcb"]["board_outlines"][0]["fragments"]), 4)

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


def _native_pad_line(payload: dict) -> str:
    return (
        '{"type":"PAD","id":"p1","ticket":1}||'
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + "|"
    )


class PolygonPadGeometryTest(unittest.TestCase):
    """真实原生 POLYGON 焊盘：path 代替 width/height，几何必须被保留而非置零。"""

    # RealPassKeyBand 的凹形（L 形）焊盘轮廓；自造数值缩放版用于避免复制上游工程。
    L_PATH = [0, 0, "L", 0, 100, -40, 100, -40, -20, 4, -20, 4, 0, 0, 0]

    def test_linear_polygon_path_accepted_with_exact_bbox(self) -> None:
        analysis = analyze_pad_path(self.L_PATH)
        self.assertTrue(analysis.ok)
        self.assertEqual(analysis.geometry_type, "polygon")
        self.assertEqual(analysis.raw_path, self.L_PATH)
        self.assertTrue(analysis.closed)
        self.assertEqual(analysis.bbox_mil, (-40.0, -20.0, 4.0, 100.0))

    def test_open_linear_polygon_is_auto_closed_for_area_and_bbox(self) -> None:
        analysis = analyze_pad_path([0, 0, "L", 100, 0, 100, 50])
        self.assertTrue(analysis.ok)
        self.assertEqual(analysis.geometry_type, "polygon")
        self.assertFalse(analysis.closed)
        self.assertEqual(analysis.bbox_mil, (0.0, 0.0, 100.0, 50.0))

    def test_circle_polygon_path_accepted_with_circle_bbox(self) -> None:
        analysis = analyze_pad_path(["CIRCLE", 10, 20, 5])
        self.assertTrue(analysis.ok)
        self.assertEqual(analysis.geometry_type, "circle")
        self.assertEqual(analysis.circle_mil, (10.0, 20.0, 5.0))
        self.assertEqual(analysis.bbox_mil, (5.0, 15.0, 15.0, 25.0))

    def test_polygon_pad_schema_does_not_require_width_height(self) -> None:
        payload = {
            "centerX": -20,
            "centerY": 20,
            "layerId": 1,
            "num": "4",
            "padType": "NORMAL",
            "plated": True,
            "defaultPad": {"padType": "POLYGON", "path": self.L_PATH},
        }
        rec = parse_log_line(_native_pad_line(payload), 0, 1)
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertIsNone(rec.parse_error)
        self.assertIsNone(rec.payload_schema_error)
        self.assertIsNone(rec.unsupported_native_variant)
        self.assertIsNone(rec.issue_kind)

    def test_built_pad_keeps_shape_raw_path_explicit_geometry_and_bbox(self) -> None:
        payload = {
            "centerX": -20,
            "centerY": 20,
            "layerId": 1,
            "num": "4",
            "padType": "NORMAL",
            "plated": True,
            "defaultPad": {"padType": "POLYGON", "path": self.L_PATH},
        }
        entry = _build_pad_entry(
            pad_id="fp:pad4",
            pad_data=payload,
            cx=-20.0,
            cy=20.0,
            net_name="GND",
            component_id="comp",
            component_designator="U1",
            source="footprint_instance",
            file="pcb/PCB1.epcb2",
            line=1,
            pcb_uuid="pcb1",
        )
        self.assertEqual(entry["shape"], "POLYGON")
        self.assertEqual(entry["geometry_type"], "polygon")
        self.assertEqual(entry["raw_path"], self.L_PATH)
        # 原始 mil 路径还在，但 width/height 明确不可用；绝不伪装成 0mm 尺寸。
        self.assertIsNone(entry["width_mm"])
        self.assertIsNone(entry["height_mm"])
        self.assertEqual(len(entry["polygon_points_mm"]), 7)
        self.assertAlmostEqual(entry["bbox_mil"][0], -40.0, places=6)
        self.assertAlmostEqual(entry["bbox_mil"][1], -20.0, places=6)
        self.assertAlmostEqual(entry["bbox_mil"][2], 4.0, places=6)
        self.assertAlmostEqual(entry["bbox_mil"][3], 100.0, places=6)
        self.assertAlmostEqual(entry["bbox_mm"][2] - entry["bbox_mm"][0], 44.0 * 0.0254, places=9)
        self.assertAlmostEqual(entry["bbox_mm"][3] - entry["bbox_mm"][1], 120.0 * 0.0254, places=9)

    def test_footprint_instance_polygon_vertices_follow_component_rotation(self) -> None:
        payload = {
            "centerX": 10,
            "centerY": 5,
            "layerId": 1,
            "padType": "NORMAL",
            "defaultPad": {"padType": "POLYGON", "path": [0, 0, "L", 10, 0, 10, 10, 0, 10]},
        }
        base = _build_pad_entry("p", payload, 10.0, 5.0, None, "c", "U1", "footprint_instance", "f", 1)
        rotated = _build_pad_entry(
            "p", payload, 10.0, 5.0, None, "c", "U1", "footprint_instance", "f", 1,
            local_transform=(100.0, 200.0, 90.0),
        )
        self.assertEqual(base["polygon_points_mm"][0], [0.0, 0.0])
        # 90° 旋转 + 平移：(x,y)->(100-y,200+x)，bbox 随之旋转到 [90,100]x[200,210] mil。
        self.assertAlmostEqual(rotated["bbox_mil"][0], 90.0, places=6)
        self.assertAlmostEqual(rotated["bbox_mil"][1], 200.0, places=6)
        self.assertAlmostEqual(rotated["bbox_mil"][2], 100.0, places=6)
        self.assertAlmostEqual(rotated["bbox_mil"][3], 210.0, places=6)

    def test_invalid_polygon_paths_are_malformed_not_zero_size_pads(self) -> None:
        bad_paths = (
            [],
            ["R", 0, 0, 10, 10],
            ["CIRCLE", 0, 0, 0],
            ["CIRCLE", 0, 0, True],
            [0, 0],
            [0, 0, "L", 10],
            [0, 0, "L", 10, 0, 20, 0],  # 共线退化零面积
            [0, 0, "L", 10, 0, True, 10],
            [0, 0, "L", float("nan"), 0, 10, 10],
            [0, 0, "L", float("inf"), 0, 10, 10],
            [0, 0, "Z", 10, 0, 10, 10],
            "not-a-path",
            None,
        )
        for path in bad_paths:
            with self.subTest(path=path):
                analysis = analyze_pad_path(path)
                self.assertEqual(analysis.issue_kind, "MALFORMED")
                self.assertIsNone(analysis.bbox_mil)
                payload = {
                    "centerX": 0,
                    "centerY": 0,
                    "defaultPad": {"padType": "POLYGON", "path": path},
                }
                rec = parse_log_line(_native_pad_line(payload), 0, 1)
                self.assertTrue(rec and rec.payload_schema_error)
                self.assertTrue(rec.issue_kind == "MALFORMED")
                self.assertIn("PAD.defaultPad.path", rec.payload_schema_error or "")

    def test_missing_polygon_path_is_malformed(self) -> None:
        rec = parse_log_line(
            _native_pad_line({"centerX": 0, "centerY": 0, "defaultPad": {"padType": "POLYGON"}}),
            0,
            1,
        )
        self.assertTrue(rec and rec.payload_schema_error)
        self.assertEqual(rec.issue_kind, "MALFORMED")
        self.assertIn("PAD.defaultPad.path", rec.payload_schema_error or "")


class FloatingZIndexTest(unittest.TestCase):
    """zIndex 是显示元数据：有限数（含小数）或 null 合法，坏值仍 fail-closed。"""

    def test_decimal_and_null_zindex_accepted_for_wire(self) -> None:
        for z_index in (86.1, -1, 0, None):
            with self.subTest(z_index=z_index):
                raw = json.dumps({"zIndex": z_index})
                rec = parse_log_line(f'{{"type":"WIRE","id":"w1","ticket":1}}||{raw}|', 0, 1)
                self.assertTrue(rec and rec.parse_error is None)
                self.assertIsNone(rec.payload_schema_error)
                self.assertIsNone(rec.issue_kind)

    def test_decimal_zindex_accepted_for_all_primitive_shapes(self) -> None:
        payloads = (
            ("ATTR", {"parentId": "", "key": "NET", "value": "A"}),
            ("COMPONENT", {"x": 0, "y": 0}),
            ("PAD", {"centerX": 0, "centerY": 0, "defaultPad": {"padType": "ELLIPSE", "width": 1, "height": 1}}),
            ("LINE", {"startX": 0, "startY": 0, "endX": 1, "endY": 1}),
            ("ARC", {"startX": 0, "startY": 0, "endX": 1, "endY": 1}),
            ("VIA", {"centerX": 0, "centerY": 0, "holeDiameter": 1, "viaDiameter": 2}),
            ("POLY", {"layerId": 11, "polyType": "BOARD_OUTLINE", "width": 1, "path": ["R", 0, 0, 1, 1]}),
            ("POLY", {"points": [{"x": 0, "y": 0}, {"x": 1, "y": 1}]}),
            ("PIN", {"x": 0, "y": 0}),
            ("META", {"title": "P1"}),
            ("STRING", {"text": "R1", "x": 0, "y": 0}),
            ("WIRE", {}),
            ("TEXT", {}),
            ("RECT", {"dotX1": 0, "dotY1": 0, "dotX2": 1, "dotY2": 1}),
            ("OBJ", {"startX": 0, "startY": 0}),
            ("TABLE", {}),
            ("FILL", {}),
            ("POUR", {}),
        )
        for idx, (rec_type, base) in enumerate(payloads):
            with self.subTest(rec_type=rec_type, idx=idx):
                body = json.dumps({**base, "zIndex": 378.1}, ensure_ascii=False, separators=(",", ":"))
                rec = parse_log_line(f'{{"type":"{rec_type}","id":"z{idx}","ticket":1}}||{body}|', 0, 1)
                self.assertTrue(rec and rec.parse_error is None, msg=getattr(rec, "parse_error", None))

    def test_bad_zindex_values_rejected_as_malformed(self) -> None:
        for raw_value in ("true", "false", '"86.1"', "NaN", "Infinity", "-Infinity", "{}", "[]"):
            with self.subTest(raw_value=raw_value):
                rec = parse_log_line(f'{{"type":"WIRE","id":"w1","ticket":1}}||{{"zIndex":{raw_value}}}|', 0, 1)
                self.assertTrue(rec and rec.payload_schema_error)
                self.assertEqual(rec.issue_kind, "MALFORMED")
                self.assertIn("WIRE.zIndex", rec.payload_schema_error or "")

    def test_float_zindex_wire_remains_referenceable_by_line(self) -> None:
        text = "\n".join(
            [
                '{"type":"DOCHEAD","ticket":1}||{"docType":"SCH_PAGE","uuid":"s1","client":"c1"}|',
                '{"type":"WIRE","id":"w1","ticket":2}||{"zIndex":86.1}|',
                '{"type":"LINE","id":"l1","ticket":3}||{"lineGroup":"w1","startX":0,"startY":0,"endX":20,"endY":0}|',
            ]
        )
        sec = parse_log_text(text)[0]
        self.assertEqual([a.id for a in sec.active_atoms("WIRE")], ["w1"])
        self.assertEqual([a.id for a in sec.active_atoms("LINE")], ["l1"])
        self.assertFalse([r for r in sec.records if r.parse_error])


class UnsupportedNativeVariantTest(unittest.TestCase):
    """合法但尚未支持的原生变体与真正 MALFORMED 必须分流，且同样隔离。"""

    def test_valid_curve_path_is_unsupported_not_malformed(self) -> None:
        payload = {
            "centerX": 0,
            "centerY": 0,
            "defaultPad": {
                "padType": "POLYGON",
                "path": [0, 0, "L", 10, 0, 10, 10, "ARC", 90, 0, 10],
            },
        }
        rec = parse_log_line(_native_pad_line(payload), 0, 1)
        self.assertTrue(rec)
        assert rec is not None
        self.assertIsNotNone(rec.parse_error)
        self.assertIsNone(rec.payload_schema_error)
        self.assertTrue(rec.unsupported_native_variant)
        self.assertEqual(rec.issue_kind, "UNSUPPORTED_NATIVE_VARIANT")
        self.assertEqual(rec.payload_error, rec.unsupported_native_variant)
        self.assertIn("ARC", rec.unsupported_native_variant or "")
        self.assertIn("兼容性样本", rec.unsupported_native_variant or "")

    def test_unknown_native_pad_shape_is_unsupported_not_malformed(self) -> None:
        payload = {
            "centerX": 0,
            "centerY": 0,
            "defaultPad": {"padType": "HEXAGON", "width": 10, "height": 10},
        }
        rec = parse_log_line(_native_pad_line(payload), 0, 1)
        self.assertTrue(rec and rec.unsupported_native_variant)
        self.assertIsNone(rec.payload_schema_error)
        self.assertEqual(rec.issue_kind, "UNSUPPORTED_NATIVE_VARIANT")
        self.assertIn("HEXAGON", rec.unsupported_native_variant or "")

    def test_bad_curve_syntax_stays_malformed(self) -> None:
        payload = {
            "centerX": 0,
            "centerY": 0,
            "defaultPad": {"padType": "POLYGON", "path": [0, 0, "L", 10, 0, "ARC", 90, "bad"]},
        }
        rec = parse_log_line(_native_pad_line(payload), 0, 1)
        self.assertTrue(rec and rec.payload_schema_error)
        self.assertIsNone(rec.unsupported_native_variant)
        self.assertEqual(rec.issue_kind, "MALFORMED")


if __name__ == "__main__":
    unittest.main()
