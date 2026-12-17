"""P0 原生兼容契约：POLYGON 焊盘真实工程链路、不可判定披露与回归语义。

全部 fixture 均在临时目录/内存中合成，不依赖网络或外部真实工程。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract
from eprj3_doctor.baseline import _project_pad
from eprj3_doctor.cli import main as cli_main
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.pad_geometry import polygon_intersects_rect
from eprj3_doctor.project_parser import _build_pad_entry, parse_eprj3_project
from eprj3_doctor.rules import (
    _check_annular_ring,
    _check_silkscreen_clearance,
    run_rules,
)
from eprj3_doctor.rules_config import load_rules_config


def _record(rec_type: str, rec_id: str | None, ticket: int, payload: dict[str, Any]) -> str:
    head: dict[str, Any] = {"type": rec_type, "ticket": ticket}
    if rec_id is not None:
        head["id"] = rec_id
    return (
        json.dumps(head, ensure_ascii=False, separators=(",", ":"))
        + "||"
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + "|"
    )


def _write_project(root: Path, pad_records: list[str]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    index = {
        "name": root.name,
        "format": "folder",
        "profile": {
            "boards": {"b1": {"uuid": "b1", "title": "Board1"}},
            "pcbs": {"p1": {"uuid": "p1", "title": "PCB1", "board": "b1"}},
        },
    }
    (root / f"{root.name}.eprj3").write_text(json.dumps(index), encoding="utf-8")
    pcb_dir = root / "pcb"
    pcb_dir.mkdir()
    lines = [
        _record("DOCHEAD", None, 1, {"docType": "PCB", "uuid": "p1", "client": "c1"}),
        _record("META", "META", 2, {"title": "PCB1"}),
        *pad_records,
    ]
    (pcb_dir / "P1.epcb2").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def _polygon_pad(rec_id: str, path: list[Any], **extra: Any) -> str:
    payload: dict[str, Any] = {
        "centerX": 20,
        "centerY": 25,
        "layerId": 1,
        "num": "1",
        "netName": "VCC",
        "padType": "NORMAL",
        "plated": True,
        "specialPad": [],
        "defaultPad": {"padType": "POLYGON", "path": path},
    }
    payload.update(extra)
    return _record("PAD", rec_id, 10, payload)


class PolygonProjectIntegrationTest(unittest.TestCase):
    """合法 POLYGON 计入焊盘总数、保留几何，coverage FULL 且 PARSE=0。"""

    def test_valid_polygon_project_full_parse_and_geometry_preserved(self) -> None:
        path = [0, 0, "L", 100, 0, 100, 80, 30, 80, 30, 20, 0, 20, 0, 0]
        with tempfile.TemporaryDirectory() as td:
            proj = _write_project(Path(td) / "poly", [_polygon_pad("pad1", path)])
            parsed = parse_eprj3_project(proj)
            ir = parsed.to_dict()
            self.assertEqual(ir["summary"]["pcb_pads"], 1)
            self.assertEqual(ir["parse_stats"]["parse_error_records"], 0)
            pad = ir["pcb"]["pads"][0]
            self.assertEqual(pad["num"], "1")
            self.assertEqual(pad["shape"], "POLYGON")
            self.assertEqual(pad["geometry_type"], "polygon")
            self.assertEqual(pad["raw_path"], path)
            self.assertIsNone(pad["width_mm"])
            self.assertIsNone(pad["height_mm"])
            self.assertEqual(pad["bbox_mil"], [0.0, 0.0, 100.0, 80.0])
            self.assertAlmostEqual(pad["bbox_mm"][2], 2.54, places=9)
            self.assertAlmostEqual(pad["bbox_mm"][3], 2.032, places=9)
            cfg = load_rules_config(project_dir=proj)
            report = run_rules(ir, cfg)
            cov = build_coverage(ir, cfg, report)
            self.assertEqual(cov["coverage_status"], "FULL")
            self.assertEqual(cov["parse_error_records"], 0)
            self.assertEqual(cov["unsupported_native_variant_records"], 0)
            self.assertEqual(cov["rule_indeterminate_objects_count"], 0)
            self.assertEqual(report["summary"]["by_rule"].get("parse_integrity", 0), 0)

    def test_valid_circle_path_polygon_counts_and_has_bbox(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = _write_project(
                Path(td) / "circle_path", [_polygon_pad("pad1", ["CIRCLE", 20, 25, 10])]
            )
            ir = parse_eprj3_project(proj).to_dict()
            self.assertEqual(ir["summary"]["pcb_pads"], 1)
            pad = ir["pcb"]["pads"][0]
            self.assertEqual(pad["shape"], "POLYGON")
            self.assertEqual(pad["geometry_type"], "circle")
            self.assertEqual(pad["raw_path"], ["CIRCLE", 20, 25, 10])
            self.assertEqual(pad["bbox_mil"], [10.0, 15.0, 30.0, 35.0])
            self.assertIsNone(pad["width_mm"])
            self.assertEqual(ir["parse_stats"]["parse_error_records"], 0)


class NativeVariantFailClosedTest(unittest.TestCase):
    """UNSUPPORTED_NATIVE_VARIANT 与 MALFORMED 分流且都不产生活跃假数据。"""

    def _assert_project_blocks(
        self, proj: Path, *, issue_kind: str, unsupported: int, malformed: int
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        ir = parse_eprj3_project(proj).to_dict()
        stats = ir["parse_stats"]
        self.assertEqual(ir["pcb"]["pads"], [])
        self.assertEqual(ir["summary"]["pcb_pads"], 0)
        self.assertEqual(stats["parse_error_records"], 1)
        self.assertEqual(stats["payload_parse_error_records"], 1)
        self.assertEqual(stats["unsupported_native_variant_records"], unsupported)
        self.assertEqual(stats["malformed_payload_records"], malformed)
        cfg = load_rules_config(project_dir=proj)
        report = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, report)
        self.assertIn(cov["coverage_status"], ("PARTIAL", "MINIMAL"))
        self.assertNotEqual(cov["coverage_status"], "FULL")
        self.assertEqual(cov["unsupported_native_variant_records"], unsupported)
        self.assertEqual(cov["malformed_payload_records"], malformed)
        parse_findings = [f for f in report["findings"] if f["rule_key"] == "parse_integrity"]
        self.assertEqual(len(parse_findings), 1)
        finding = parse_findings[0]
        self.assertEqual(finding["rule_id"], "PARSE")
        self.assertEqual(finding["severity"], "error")
        self.assertEqual(finding["extra"]["issue_kind"], issue_kind)
        self.assertFalse(report["summary"]["passed"])
        skipped = [s for s in cov["skipped_objects"] if s.get("category") in ("record_parse_error", "unsupported_native_variant")]
        self.assertTrue(skipped)
        if issue_kind == "UNSUPPORTED_NATIVE_VARIANT":
            self.assertEqual(finding["extra"]["category"], "unsupported_native_variant")
            self.assertIn("UNSUPPORTED_NATIVE_VARIANT", finding["message"])
            self.assertIn("兼容性样本", finding["message"])
            self.assertNotIn("MALFORMED", finding["message"])
            self.assertTrue(all("payload_schema_error" not in str(s.get("parse_error") or "") for s in skipped))
        else:
            self.assertEqual(finding["extra"]["category"], "record_parse_error")
            self.assertIn("payload_schema_error", finding["message"])
        return ir, report, cov

    def _assert_cli_blocks(self, proj: Path) -> None:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli_main(["check", str(proj), "--format", "json"])
        self.assertEqual(rc, 1, msg=err.getvalue())
        payload = json.loads(out.getvalue())
        self.assertFalse(payload["summary"]["passed"])
        self.assertNotEqual(payload["coverage"]["coverage_status"], "FULL")
        self.assertEqual(payload["coverage"]["parse_error_records"], 1)

    def test_supported_syntax_but_unsupported_curve_is_quarantined_with_upgrade_guidance(self) -> None:
        curve = [0, 0, "L", 100, 0, 100, 80, "ARC", 90, 0, 80]
        with tempfile.TemporaryDirectory() as td:
            proj = _write_project(Path(td) / "curve", [_polygon_pad("pad-curve", curve)])
            ir, report, cov = self._assert_project_blocks(
                proj, issue_kind="UNSUPPORTED_NATIVE_VARIANT", unsupported=1, malformed=0
            )
            skipped = [s for s in cov["skipped_objects"] if s.get("reason") == "unsupported_native_variant"]
            self.assertEqual(len(skipped), 1)
            self.assertEqual(skipped[0]["issue_kind"], "UNSUPPORTED_NATIVE_VARIANT")
            self.assertIn("unsupported_native_variant", skipped[0]["parse_error"])
            self._assert_cli_blocks(proj)

    def test_unknown_pad_shape_is_quarantined_as_unsupported(self) -> None:
        raw = _record(
            "PAD",
            "pad-hex",
            10,
            {
                "centerX": 1,
                "centerY": 2,
                "defaultPad": {"padType": "HEXAGON", "width": 10, "height": 10},
            },
        )
        with tempfile.TemporaryDirectory() as td:
            proj = _write_project(Path(td) / "hex", [raw])
            self._assert_project_blocks(
                proj, issue_kind="UNSUPPORTED_NATIVE_VARIANT", unsupported=1, malformed=0
            )
            self._assert_cli_blocks(proj)

    def test_missing_dimensions_on_dimension_shape_is_malformed(self) -> None:
        raw = _record(
            "PAD",
            "pad-bad",
            10,
            {"centerX": 1, "centerY": 2, "defaultPad": {"padType": "RECT"}},
        )
        with tempfile.TemporaryDirectory() as td:
            proj = _write_project(Path(td) / "bad-rect", [raw])
            self._assert_project_blocks(proj, issue_kind="MALFORMED", unsupported=0, malformed=1)
            self._assert_cli_blocks(proj)

    def test_invalid_polygon_path_is_malformed_not_unsupported(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = _write_project(
                Path(td) / "bad-poly", [_polygon_pad("pad-bad", ["CIRCLE", 0, 0, 0])]
            )
            self._assert_project_blocks(proj, issue_kind="MALFORMED", unsupported=0, malformed=1)
            self._assert_cli_blocks(proj)


class PolygonRuleAndRegressionSemanticsTest(unittest.TestCase):
    """规则/修复/基线不得把凹形焊盘当 0 尺寸或外接矩形。"""

    POLY = [(0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (4.0, 4.0), (4.0, 10.0), (0.0, 10.0), (0.0, 0.0)]

    def _pad(self) -> dict[str, Any]:
        return {
            "id": "pad-poly",
            "num": "1",
            "source": "standalone",
            "net_name": "GND",
            "layer_id": 1,
            "shape": "POLYGON",
            "geometry_type": "polygon",
            "raw_path": list(self.POLY),
            "polygon_points_mil": [],
            "polygon_points_mm": [list(p) for p in self.POLY],
            "bbox_mil": [0.0, 0.0, 254.0, 254.0],
            "bbox_mm": [0.0, 0.0, 10.0, 10.0],
            "width_mm": None,
            "height_mm": None,
            "hole_width_mm": 0.0,
            "hole_height_mm": 0.0,
            "center_x_mm": 5.0,
            "center_y_mm": 5.0,
            "component_designator": "U1",
            "plated": True,
            "pad_type": "NORMAL",
        }

    def _silk(self, text: str, x1: float, y1: float, x2: float, y2: float) -> dict[str, Any]:
        return {
            "id": f"silk-{text}",
            "text": text,
            "layer_id": 3,
            "min_x_mm": x1,
            "min_y_mm": y1,
            "max_x_mm": x2,
            "max_y_mm": y2,
            "x_mm": x1,
            "y_mm": y1,
            "component_designator": None,
        }

    def test_concave_notch_is_not_false_positive_but_overlap_is_detected(self) -> None:
        # 凹口 (4,4)-(10,10) 的右上区域在 bbox 内、但在多边形实体外。
        self.assertFalse(polygon_intersects_rect(self.POLY, (6.0, 6.0, 8.0, 8.0)))
        self.assertTrue(polygon_intersects_rect(self.POLY, (1.0, 6.0, 2.0, 7.0)))
        ir = {
            "pcb": {
                "pads": [self._pad()],
                "silkscreens": [
                    self._silk("in_notch", 6.0, 6.0, 8.0, 8.0),
                    self._silk("on_arm", 1.0, 6.0, 2.0, 7.0),
                ],
                "board_outlines": [],
            }
        }
        findings = _check_silkscreen_clearance(
            ir, {"enabled": True, "severity": "warning", "pad_margin_mm": 0.0}
        )
        self.assertEqual(len(findings), 1)
        self.assertIn("on_arm", findings[0].message)
        self.assertIn("pad-poly", findings[0].extra["pad_id"])

    def test_unsupported_rule_geometry_is_disclosed_not_silently_checked_as_zero(self) -> None:
        bad_pad = self._pad()
        bad_pad.pop("polygon_points_mm")
        bad_pad.pop("bbox_mm")
        ir = {
            "pcb": {
                "pads": [bad_pad],
                "silkscreens": [self._silk("near", 6.0, 6.0, 8.0, 8.0)],
                "board_outlines": [],
                "documents": [{"uuid": "p1"}],
                "tracks": [],
                "components": [],
            },
            "schematics": {"components": [], "pages": []},
            "devices": {},
            "nets": [],
            "parse_stats": {},
        }
        cfg = load_rules_config()
        cov = build_coverage(ir, cfg, {})
        w001 = cov["rules"]["silkscreen_clearance"]
        self.assertEqual(w001["status"], "executed")
        self.assertEqual(w001["indeterminate_count"], 1)
        self.assertFalse(w001["scope_complete"])
        self.assertEqual(w001["indeterminate_objects"][0]["object_id"], "pad-poly")
        self.assertIn("不可判定", w001["reason"])
        self.assertEqual(_check_silkscreen_clearance(ir, cfg["rules"]["silkscreen_clearance"]), [])

    def test_polygon_with_hole_is_disclosed_as_indeterminate_for_annular_ring(self) -> None:
        pad = self._pad()
        pad["hole_width_mm"] = 0.5
        pad["hole_height_mm"] = 0.5
        pad["plated"] = True
        ir = {
            "pcb": {
                "pads": [pad],
                "silkscreens": [],
                "board_outlines": [],
                "documents": [{"uuid": "p1"}],
                "tracks": [],
                "components": [],
            },
            "schematics": {"components": [], "pages": []},
            "devices": {},
            "nets": [],
            "parse_stats": {},
        }
        cfg = load_rules_config()
        self.assertEqual(_check_annular_ring(ir, cfg["rules"]["annular_ring"]), [])
        cov = build_coverage(ir, cfg, {})
        w004 = cov["rules"]["annular_ring"]
        self.assertEqual(w004["status"], "na")
        self.assertEqual(w004["objects_checked"], 0)
        self.assertEqual(w004["indeterminate_count"], 1)
        self.assertEqual(w004["indeterminate_objects"][0]["reason"], "unsupported_pad_geometry_for_annular_ring")
        self.assertIn("不可判定", w004["reason"])
        self.assertGreaterEqual(cov["rule_indeterminate_objects_count"], 1)

    def test_baseline_projection_and_fix_clearance_use_polygon_geometry(self) -> None:
        pad = self._pad()
        projected = _project_pad(pad)
        for key in (
            "geometry_type", "raw_path", "polygon_points_mm", "bbox_mm", "bbox_mil", "closed"
        ):
            self.assertIn(key, projected)
        self.assertEqual(projected["raw_path"], pad["raw_path"])
        self.assertEqual(projected["geometry_type"], "polygon")
        box = fix_contract._pad_box(pad, 0.1)
        for actual, expected in zip(box, (-0.1, -0.1, 10.1, 10.1)):
            self.assertAlmostEqual(actual, expected, places=9)
        self.assertGreaterEqual(fix_contract.SEMANTIC_PROJECTION_VERSION, 5)

    def test_build_pad_entry_refuses_unanalyzable_polygon_in_manual_ir(self) -> None:
        payload = {
            "centerX": 0,
            "centerY": 0,
            "defaultPad": {"padType": "POLYGON", "path": [0, 0, "L", 10, 0, 10, 10]},
        }
        entry = _build_pad_entry("ok", payload, 0.0, 0.0, None, None, None, "standalone", "f", 1)
        self.assertEqual(entry["shape"], "POLYGON")
        self.assertIsNone(entry["width_mm"])
        broken = {
            "centerX": 0,
            "centerY": 0,
            "defaultPad": {"padType": "POLYGON", "path": ["CIRCLE", 0, 0, 0]},
        }
        with self.assertRaises(ValueError):
            _build_pad_entry("bad", broken, 0.0, 0.0, None, None, None, "standalone", "f", 1)


if __name__ == "__main__":
    unittest.main()
