"""RC3 第六轮评审 P0 工程级回归（先固化失败反例）。

P0-1：10kF 不得通过 10kΩ 电阻规格（量纲）。
P0-2：100pF 不得通过 470pF（小容量精确比较）。
P0-3：物料快照相对路径跨机器/中文/空格/异 cwd 复现 + 哈希绑定。
"""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.design_tests import run_design_tests, resolve_spec_resources
from eprj3_doctor.material_snapshot import load_snapshot, build_snapshot
from eprj3_doctor.project_parser import parse_eprj3_project

REPO = Path(__file__).resolve().parents[1]
SNAP = REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"


def _set_value(proj: Path, desig: str, value: str):
    ir = parse_eprj3_project(proj).to_dict()
    sch_id = next(c["id"] for c in ir["schematics"]["components"] if c.get("designator") == desig)
    pcb_id = next(c["id"] for c in ir["pcb"]["components"] if c.get("designator") == desig)
    for f, pid in [(proj / "sch" / "Schematic1" / "P1.esch2", sch_id), (proj / "pcb" / "PCB1.epcb2", pcb_id)]:
        lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
        for i, line in enumerate(lines):
            if '"type":"ATTR"' in line and f'"parentId":"{pid}"' in line and '"key":"Value"' in line:
                head, _, rest = line.partition("||")
                ds, sep, tail = rest.rpartition("|")
                d = json.loads(ds); d["value"] = value
                lines[i] = head + "||" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + sep + tail
                f.write_text("".join(lines), encoding="utf-8")
                break


@unittest.skipUnless(SNAP.is_file(), "物料快照不可用")
class P0ProjectRegression(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        try:
            from tests.abcd_fixture import build_variants
        except ModuleNotFoundError:
            from abcd_fixture import build_variants
        self.D = build_variants(self.tmp / "variants")["D"]

    def tearDown(self):
        self.td.cleanup()

    def test_p01_10kF_not_pass_resistor_spec(self):
        proj = self.tmp / "D_10kF"
        shutil.copytree(self.D, proj)
        _set_value(proj, "R1", "10kF")
        snap_sha = load_snapshot(SNAP)["snapshot_sha256"]
        spec = {"schema_version": "1.0", "tests": [
            {"id": "T003", "assert": "component_value_equals", "target": {"designator": "R1"}, "expected_value": "10k", "scope": "both"},
            {"id": "T007", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"},
             "material_snapshot": str(SNAP), "expected_snapshot_sha256": snap_sha}]}
        r = run_design_tests(spec, parse_eprj3_project(proj).to_dict())
        self.assertNotEqual(r["overall_status"], "PASS")  # 10kF 不得通过
        t007 = next(t for t in r["results"] if t["id"] == "T007")
        self.assertEqual(t007["status"], "FAIL")
        self.assertIn("dimension", t007["reason"])

    def test_p02_100pF_not_equal_470pF(self):
        proj = self.tmp / "D_100pF"
        shutil.copytree(self.D, proj)
        _set_value(proj, "C1", "100pF")
        spec = {"schema_version": "1.0", "tests": [
            {"id": "C", "assert": "component_value_equals", "target": {"designator": "C1"},
             "scope": "both", "expected_value": "470pF"}]}
        r = run_design_tests(spec, parse_eprj3_project(proj).to_dict())
        self.assertEqual(r["overall_status"], "FAIL")
        self.assertEqual(r["results"][0]["reason"], "value_mismatch")


class P03SnapshotPortability(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def test_relative_resource_resolved_from_spec_dir(self):
        shutil.copyfile(SNAP, self.tmp / "resistors.json")
        spec = {"schema_version": "1.0", "tests": [
            {"id": "T", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"},
             "material_snapshot": "resistors.json"}]}
        resolved = resolve_spec_resources(spec, self.tmp)
        ms = resolved["tests"][0]["material_snapshot"]
        self.assertTrue(Path(ms).is_absolute())
        self.assertTrue(Path(ms).is_file())

    def test_chinese_and_space_path(self):
        d = self.tmp / "中文 目录"
        d.mkdir()
        shutil.copyfile(SNAP, d / "resistors.json")
        spec = {"schema_version": "1.0", "tests": [
            {"id": "T", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"},
             "material_snapshot": "resistors.json"}]}
        resolved = resolve_spec_resources(spec, d)
        s = load_snapshot(resolved["tests"][0]["material_snapshot"])
        self.assertIn("C25804", s["parts"])

    def test_missing_file_error(self):
        spec = {"schema_version": "1.0", "tests": [
            {"id": "T", "assert": "procurement_spec_matches_design", "target": {"designator": "R1"},
             "material_snapshot": "nonexistent.json"}]}
        resolved = resolve_spec_resources(spec, self.tmp)
        from eprj3_doctor.design_tests import _assert_procurement_spec_matches_design
        # 直接加载缺失文件应抛错
        with self.assertRaises((OSError, ValueError)):
            load_snapshot(resolved["tests"][0]["material_snapshot"])

    def test_wrong_expected_binding_rejected(self):
        with self.assertRaises(ValueError):
            load_snapshot(SNAP, expected_sha256="0" * 64)

    def test_internal_hash_tamper_rejected(self):
        s = json.loads(SNAP.read_text(encoding="utf-8"))
        s["parts"]["C25804"]["value"] = "999k"
        p = self.tmp / "tampered.json"
        p.write_text(json.dumps(s), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_snapshot(p)

    def test_correct_binding_accepted(self):
        sha = load_snapshot(SNAP)["snapshot_sha256"]
        s = load_snapshot(SNAP, expected_sha256=sha)
        self.assertEqual(s["_verified_sha256"], sha)


if __name__ == "__main__":
    unittest.main()
