"""E001 显式 No Connect 语义测试（评审 P1.5）。"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO = Path(__file__).resolve().parents[1]
NC = REPO / "tests" / "fixtures" / "nc-minimal" / "project"
NATIVE = REPO / "tests" / "fixtures" / "client-native-minimal" / "project"


class NcSemanticsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_nc_pin_exempt_non_nc_still_reported(self) -> None:
        ir = parse_eprj3_project(NC).to_dict()
        pins = ir["schematics"]["pages"][0]["pins"]
        self.assertEqual([(p["pin_number"], p["nc"]) for p in pins], [("1", True), ("2", False)])
        report = run_rules(ir)
        pin_findings = [f for f in report["findings"] if f["rule_id"] == "E001" and (f.get("extra") or {}).get("pin_number") is not None]
        self.assertEqual(len(pin_findings), 1)
        self.assertEqual(pin_findings[0]["extra"]["pin_number"], "2")

    def test_removing_nc_restores_alert(self) -> None:
        d = self.tmp / "nonc"
        shutil.copytree(NC, d)
        esch = d / "sch" / "Schematic1" / "p1.esch2"
        lines = esch.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [ln for ln in lines if not ('"type":"ATTR"' in ln and '"NO_CONNECT"' in ln)]
        esch.write_text("".join(kept), encoding="utf-8")
        report = run_rules(parse_eprj3_project(d).to_dict())
        pin_findings = [f for f in report["findings"] if f["rule_id"] == "E001" and (f.get("extra") or {}).get("pin_number") is not None]
        self.assertEqual(len(pin_findings), 2)

    def test_empty_net_not_blanket_exempt(self) -> None:
        # 无 NC 的原生工程：两个悬空引脚都报（空网络不统一豁免）
        report = run_rules(parse_eprj3_project(NATIVE).to_dict())
        pin_findings = [f for f in report["findings"] if f["rule_id"] == "E001" and (f.get("extra") or {}).get("pin_number") is not None]
        self.assertEqual(len(pin_findings), 2)

    def test_nc_fixture_totals(self) -> None:
        report = run_rules(parse_eprj3_project(NC).to_dict())
        self.assertEqual(report["summary"]["error"], 4)
        self.assertEqual(report["summary"]["warning"], 1)


if __name__ == "__main__":
    unittest.main()
