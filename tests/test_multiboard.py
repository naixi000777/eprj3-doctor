"""多板位号 Board 级作用域测试（评审 P1.4）。"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO = Path(__file__).resolve().parents[1]
MB = REPO / "tests" / "fixtures" / "multiboard-scope" / "project"
GOOD = REPO / "tests" / "fixtures" / "good-board" / "project"


class MultiboardScopeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_cross_board_same_designator_not_duplicate(self) -> None:
        ir = parse_eprj3_project(MB).to_dict()
        boards = {c.get("board_uuid") for c in ir["schematics"]["components"] if c["kind"] == "device"}
        self.assertEqual(len(boards), 2)
        r1 = [c for c in ir["schematics"]["components"] if c.get("designator") == "R1"]
        self.assertEqual(len({c["board_uuid"] for c in r1}), 2)
        report = run_rules(ir)
        # 跨板 R1 不报重复：E002 仅来自 Board1 内人为重复（2 条），且都在同一 board
        e002 = [f for f in report["findings"] if f["rule_id"] == "E002"]
        self.assertEqual(len(e002), 2)

    def test_same_board_duplicate_detected(self) -> None:
        report = run_rules(parse_eprj3_project(MB).to_dict())
        e002 = [f for f in report["findings"] if f["rule_id"] == "E002"]
        self.assertTrue(all(f["location"]["designator"] == "R1" for f in e002))
        self.assertEqual(report["summary"]["error"], 3)

    def test_e005_board_scoped(self) -> None:
        report = run_rules(parse_eprj3_project(MB).to_dict())
        e005 = [f for f in report["findings"] if f["rule_id"] == "E005"]
        self.assertEqual(len(e005), 1)
        self.assertEqual(e005[0]["extra"]["scope"], "extra_in_pcb")
        self.assertTrue(e005[0]["extra"].get("board"))

    def test_unknown_association_marked_not_silent(self) -> None:
        d = self.tmp / "unk"
        shutil.copytree(MB, d)
        idx_path = next(d.glob("*.eprj3"))
        import json

        idx = json.loads(idx_path.read_text(encoding="utf-8"))
        # 移除 Board2 的 schematic 关联 → 关联不明
        sch2 = [u for u, s in idx["profile"]["schematics"].items() if s.get("board") == "b0a2d00000000002"]
        for u in sch2:
            del idx["profile"]["schematics"][u]
        idx_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
        ir = parse_eprj3_project(d).to_dict()
        self.assertTrue(ir["board_association"]["unknown"])
        from eprj3_doctor.coverage import build_coverage
        from eprj3_doctor.rules_config import load_rules_config

        cov = build_coverage(ir, load_rules_config(), run_rules(ir))
        self.assertEqual(cov["coverage_status"], "PARTIAL")
        self.assertTrue(cov["board_association_unknown"])

    def test_single_board_no_regression(self) -> None:
        ir = parse_eprj3_project(GOOD).to_dict()
        s = ir["summary"]
        self.assertEqual((s["schematic_device_components"], s["schematic_raw_components"], s["pcb_pads"], s["pcb_tracks"]), (10, 37, 28, 2))
        self.assertEqual(run_rules(ir)["summary"]["total_findings"], 0)


if __name__ == "__main__":
    unittest.main()
