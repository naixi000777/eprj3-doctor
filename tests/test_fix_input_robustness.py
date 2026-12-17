"""FIX-33 输入鲁棒性与采购身份冲突披露回归。"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.material_identity import (
    _device_attrs,
    effective_attr,
    resolve_component_identity,
)
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO = Path(__file__).resolve().parents[1]
GOOD = REPO / "tests" / "fixtures" / "good-board" / "project"


def _append_records(path: Path, records: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n".join(records) + "\n", encoding="utf-8")


class PortRobustnessTest(unittest.TestCase):
    def test_malformed_port_coordinates_are_quarantined_with_location(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD, proj)
            _append_records(
                proj / "sch" / "Schematic1" / "P1.esch2",
                [
                    '{"type":"PORT","ticket":999991,"id":"port_bad_coords"}||'
                    '{"net":"FIX33_BAD_NET","x":{"bad":1},"y":"not-a-number"}|',
                    '{"type":"PORT","ticket":999992,"id":"port_valid_string_coords"}||'
                    '{"net":"FIX33_OK_NET","x":"12.5","y":-3.5}|',
                ],
            )
            parsed = parse_eprj3_project(proj)
            ir = parsed.to_dict()
            ports = [p for page in ir["schematics"]["pages"] for p in page.get("ports", [])]
            # 非法结构候选不是 active PORT（更不能以 0 坐标进入规则），合法数值字符串仍接收。
            self.assertFalse(any(p["id"] == "port_bad_coords" for p in ports))
            good = next(p for p in ports if p["id"] == "port_valid_string_coords")
            self.assertEqual((good["x_raw"], good["y_raw"]), (12.5, -3.5))

            self.assertEqual(len(ir["parse_warnings"]), 1)
            self.assertTrue(all(w["reason"] == "payload_parse_error" for w in ir["parse_warnings"]))
            skipped = [s for s in ir["parse_stats"]["skipped_objects"]
                       if s.get("object_id") == "port_bad_coords"]
            self.assertEqual(len(skipped), 1)
            self.assertEqual(skipped[0]["reason"], "payload_parse_error")
            self.assertEqual(skipped[0]["file"], "sch/Schematic1/P1.esch2")
            self.assertIsInstance(skipped[0]["line"], int)
            self.assertGreater(skipped[0]["line"], 0)
            self.assertIn("payload_schema_error", skipped[0]["parse_error"])
            self.assertIn("PORT.x", skipped[0]["parse_error"])
            cfg = load_rules_config()
            rep = run_rules(ir, cfg)
            cov = build_coverage(ir, cfg, rep)
            self.assertEqual(cov["coverage_status"], "PARTIAL")
            self.assertEqual(cov["parse_warnings_count"], 1)
            self.assertTrue(any(f["rule_key"] == "parse_integrity" and f["severity"] == "error"
                                for f in rep["findings"]))
            self.assertFalse(rep["summary"]["passed"])

    def test_direct_malformed_arc_via_and_pad_entries_are_quarantined(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD, proj)
            _append_records(
                proj / "pcb" / "PCB1.epcb2",
                [
                    '{"type":"ARC","ticket":999993,"id":"fix33_bad_arc"}||'
                    '{"netName":"N_ARC","layerId":1,"width":"bad-w","startX":{"x":1},'
                    '"startY":"bad-y","endX":[],"endY":true}|',
                    '{"type":"VIA","ticket":999994,"id":"fix33_bad_via"}||'
                    '{"netName":"N_VIA","centerX":{"bad":1},"centerY":"bad-cy",'
                    '"holeDiameter":[],"viaDiameter":"bad-vd"}|',
                    '{"type":"PAD","ticket":999995,"id":"fix33_bad_pad"}||'
                    '{"netName":"N_PAD","centerX":"bad-cx","centerY":[],"layerId":1,'
                    '"padType":"NORMAL","num":"1","defaultPad":{"padType":"ROUND","width":{},"height":"bad-ph"},'
                    '"hole":{"width":[],"height":true}}|',
                ],
            )
            parsed = parse_eprj3_project(proj)
            ir = parsed.to_dict()
            tracks = {t["id"]: t for t in ir["pcb"]["tracks"]}
            bad_ids = {"fix33_bad_arc", "fix33_bad_via", "fix33_bad_pad"}
            # 几何对象类型错误/缺字段是错误候选：隔离，不以 0 几何进入 active IR。
            self.assertFalse(bad_ids & set(tracks))
            self.assertFalse(any(p["id"] == "fix33_bad_pad" for p in ir["pcb"]["pads"]))

            warnings = ir["parse_warnings"]
            self.assertGreaterEqual(len(warnings), 3)
            self.assertTrue(all(w["reason"] == "payload_parse_error" for w in warnings))
            skipped = [s for s in ir["parse_stats"]["skipped_objects"]
                       if s.get("reason") == "payload_parse_error"]
            ids = {s.get("object_id") for s in skipped}
            self.assertTrue(bad_ids <= ids)
            self.assertGreaterEqual(len(skipped), 3)
            for item in skipped:
                if item.get("object_id") in bad_ids:
                    self.assertIn("payload_schema_error", item.get("parse_error") or "")
            cfg = load_rules_config()
            rep = run_rules(ir, cfg)
            cov = build_coverage(ir, cfg, rep)
            self.assertEqual(cov["coverage_status"], "PARTIAL")
            self.assertFalse(rep["summary"]["passed"])
            self.assertGreaterEqual(rep["summary"]["by_rule"].get("parse_integrity", 0), 3)


class IdentityRobustnessTest(unittest.TestCase):
    def test_audit_probe_missing_device_uuid_value_only(self) -> None:
        ident = resolve_component_identity({"id": "c1", "value": "10k"}, {})
        self.assertEqual(ident["effective_identity"]["value"], "10k")
        self.assertEqual(ident["effective_sources"]["value_source"], "instance_attr")
        self.assertEqual(ident["binding_identity"]["value"], None)

    def test_missing_or_unhashable_device_uuid_never_raises(self) -> None:
        devices = {"d1": {"attributes": {"Value": "10k", "Supplier Part": "C1"}}}
        variants = [
            {"id": "c1", "attrs": {"Supplier Part": "C2"}, "supplier_part": "C2"},
            {"id": "c1", "device_uuid": None, "supplier_part": "C2"},
            {"id": "c1", "device_uuid": "", "supplier_part": "C2"},
            {"id": "c1", "device_uuid": {}, "supplier_part": "C2"},
            {"id": "c1", "device_uuid": [], "supplier_part": "C2"},
        ]
        for comp in variants:
            with self.subTest(comp=comp):
                ident = resolve_component_identity(comp, devices)
                self.assertEqual(ident["effective_identity"]["supplier_part"], "C2")
                self.assertEqual(ident["effective_sources"]["supplier_part_source"], "instance_attr")
                self.assertIsNone(ident["binding_identity"]["value"])
                self.assertEqual(ident["binding_identity"]["device_uuid"], comp.get("device_uuid"))
                self.assertEqual(_device_attrs(comp, devices), {})
                self.assertEqual(effective_attr(comp, devices, "supplier_part"), "C2")

    def test_missing_device_uuid_with_embedded_values_uses_only_instance_and_embedded(self) -> None:
        comp = {"id": "c1", "embedded_attrs": {"Supplier Part": "C_EMBED"}}
        ident = resolve_component_identity(comp, {"d1": {"attributes": {"Supplier Part": "C_LIB"}}})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C_EMBED")
        self.assertEqual(ident["effective_sources"]["supplier_part_source"], "embedded_attrs")
        # devices 参数本身异常也不得以非映射内容作为 key 引发 TypeError。
        for bad_devices in (None, [], "not-a-map", {"d1": None}, {"d1": {"attributes": "bad"}}):
            with self.subTest(bad_devices=bad_devices):
                ident2 = resolve_component_identity(comp, bad_devices)  # type: ignore[arg-type]
                self.assertEqual(ident2["effective_identity"]["supplier_part"], "C_EMBED")

    def test_w002_handles_schematic_component_without_device_uuid(self) -> None:
        ir = {
            "project": {"name": "no-uuid"},
            "schematics": {"pages": [], "components": [{
                "id": "s1", "kind": "device", "designator": "R1",
                "supplier_part": "C25803", "embedded_attrs": {}, "attrs": {},
                "file": "sch/p.esch2", "line": 1,
            }]},
            "pcb": {"documents": [], "components": [], "pads": [], "tracks": [],
                    "silkscreens": [], "board_outlines": []},
            "devices": {}, "footprints": {}, "nets": [],
        }
        rep = run_rules(ir, load_rules_config())
        self.assertFalse(any(f["rule_id"] == "W002" for f in rep["findings"]))
        self.assertTrue(rep["bom"][0]["lcsc_part"] == "C25803")


class ExplicitEmptyConflictTest(unittest.TestCase):
    def test_audit_probe_both_value_and_supplier_empty_override_embedded(self) -> None:
        comp = {
            "id": "c1", "device_uuid": "d1",
            "embedded_attrs": {"Value": "10k", "Supplier Part": "C2"},
            "attrs": {"Value": "", "Supplier Part": ""},
        }
        ident = resolve_component_identity(comp, {})
        self.assertIsNone(ident["effective_identity"]["value"])
        self.assertIsNone(ident["effective_identity"]["supplier_part"])
        self.assertTrue(ident["effective_cleared"]["value"])
        self.assertTrue(ident["effective_cleared"]["supplier_part"])
        structured = {
            c["field"]: c for c in ident["conflicts"]
            if c.get("kind") == "embedded_vs_instance_attr" and c.get("explicit_empty")
        }
        self.assertEqual(set(structured), {"value", "supplier_part"})
        self.assertEqual(structured["value"]["embedded_attr"], "10k")
        self.assertEqual(structured["supplier_part"]["embedded_attr"], "C2")
        self.assertTrue(all(c["resolved"] is None for c in structured.values()))

    def test_instance_empty_overrides_nonempty_embedded_as_null_with_structured_conflict(self) -> None:
        comp = {
            "id": "p1", "device_uuid": "d1",
            "embedded_attrs": {
                "Value": "4.7kΩ", "Manufacturer Part": "MP_OLD", "Supplier Part": "C_EMBED_OLD",
            },
            "attrs": {"Supplier Part": ""},
            "supplier_part": "",
        }
        devices = {"d1": {"attributes": {"Supplier Part": "C_LIB_OLD", "Manufacturer Part": "MP_OLD"}}}
        ident = resolve_component_identity(comp, devices)
        self.assertIsNone(ident["effective_identity"]["supplier_part"])
        self.assertEqual(ident["effective_sources"]["supplier_part_source"], "instance_attr_explicit_empty")
        self.assertTrue(ident["effective_cleared"]["supplier_part"])
        self.assertFalse(ident["effective_cleared"]["value"])
        self.assertEqual(ident["effective_identity"]["value"], "4.7kΩ")
        self.assertEqual(ident["effective_identity"]["manufacturer_part"], "MP_OLD")
        self.assertEqual(ident["raw_sources"]["embedded_attrs"]["supplier_part"], "C_EMBED_OLD")

        override_conflicts = [
            c for c in ident["conflicts"]
            if c.get("kind") == "embedded_vs_instance_attr" and c.get("field") == "supplier_part"
        ]
        self.assertEqual(len(override_conflicts), 1)
        c = override_conflicts[0]
        self.assertTrue(c["explicit_empty"])
        self.assertEqual(c["embedded_attr"], "C_EMBED_OLD")
        self.assertEqual(c["instance_attr"], "")
        self.assertIsNone(c["resolved"])
        self.assertEqual(c["resolved_source"], "instance_attr_explicit_empty")
        self.assertEqual(c["reason"], "instance_attr_explicit_empty_overrides_embedded")
        # 器件库仍有值且固定绑定存在，同时披露旧库身份被清空的独立冲突。
        self.assertTrue(any(
            x.get("kind") == "explicit_empty_clear" and x.get("field") == "supplier_part"
            for x in ident["conflicts"]
        ))
        self.assertFalse(any(c.get("field") == "value" for c in ident["conflicts"]))

    def test_instance_empty_from_attrs_only_also_reports_conflict(self) -> None:
        comp = {
            "id": "p1", "device_uuid": "d1",
            "embedded_attrs": {"Supplier Part": "C_EMBED_OLD"},
            "attrs": {"Supplier Part": ""},
        }
        ident = resolve_component_identity(comp, {"d1": {"attributes": {}}})
        self.assertIsNone(ident["effective_identity"]["supplier_part"])
        conflict = next(c for c in ident["conflicts"] if c.get("kind") == "embedded_vs_instance_attr")
        self.assertIsNone(conflict["resolved"])
        self.assertTrue(conflict["explicit_empty"])
        self.assertNotIn("explicit_empty_clear", {c["kind"] for c in ident["conflicts"]})

    def test_null_or_missing_instance_still_inherits_embedded_without_override_conflict(self) -> None:
        for instance_value in (None,):
            comp = {
                "id": "p1", "device_uuid": "d1",
                "embedded_attrs": {"Supplier Part": "C_EMBED"},
                "attrs": {}, "supplier_part": instance_value,
            }
            ident = resolve_component_identity(comp, {"d1": {"attributes": {"Supplier Part": "C_LIB"}}})
            self.assertEqual(ident["effective_identity"]["supplier_part"], "C_EMBED")
            self.assertEqual(ident["effective_sources"]["supplier_part_source"], "embedded_attrs")
            self.assertFalse(ident["effective_cleared"]["supplier_part"])
            self.assertFalse(any(c.get("kind") == "embedded_vs_instance_attr" for c in ident["conflicts"]))

    def test_nonempty_instance_override_conflict_shape_unchanged(self) -> None:
        comp = {
            "id": "p1", "device_uuid": "d1",
            "embedded_attrs": {"Supplier Part": "C_EMBED"},
            "supplier_part": "C_INSTANCE",
        }
        ident = resolve_component_identity(comp, {"d1": {"attributes": {}}})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C_INSTANCE")
        conflict = next(c for c in ident["conflicts"] if c.get("kind") == "embedded_vs_instance_attr")
        self.assertEqual(conflict["resolved"], "C_INSTANCE")
        self.assertNotIn("explicit_empty", conflict)


if __name__ == "__main__":
    unittest.main()
