"""阶段 2 规则引擎“好 / 坏”对照测试与报告/退出码验证。"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.cli import main as cli_main
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO_ROOT / "tests" / "fixtures" / "eprj3-example"


def _copy_good_board(tmp_root: Path, name: str) -> Path:
    dest = tmp_root / name
    shutil.copytree(GOOD_BOARD, dest)
    return dest


def _mutate_file_lines(file_path: Path, mutator) -> None:
    lines = [l if l.endswith("\n") else l + "\n" for l in file_path.read_text(encoding="utf-8").splitlines(keepends=True)]
    new_lines = [l if l.endswith("\n") else l + "\n" for l in mutator(lines)]
    file_path.write_text("".join(new_lines), encoding="utf-8")


class RulesGoodAndBadCasesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_good_board_has_zero_findings(self) -> None:
        ir = parse_eprj3_project(GOOD_BOARD).to_dict()
        report = run_rules(ir)
        self.assertEqual(report["summary"]["total_findings"], 0)
        self.assertEqual(report["summary"]["error"], 0)
        self.assertEqual(report["summary"]["warning"], 0)
        self.assertTrue(report["summary"]["passed"])

    def test_bad_01_unconnected_net_and_dangling_pin(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_01")
        # 1) 将 P1 中 R1 向左移动 100，使其引脚脱离导线
        _mutate_file_lines(
            bad / "sch" / "Schematic1" / "P1.esch2",
            lambda ls: [
                l.replace('"x":325,"y":-545', '"x":225,"y":-545') if '"id":"6797984a16179876"' in l else l
                for l in ls
            ],
        )
        # 2) 将 PCB 独立焊盘网络清空
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l.replace('"netName":"GND"', '"netName":""') if '"id":"9cf03a61a5f6a497"' in l else l
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "unconnected_net_or_pin"]
        self.assertGreaterEqual(len(hits), 3)  # R1 两引脚悬空 + 1 个未分配网络焊盘
        self.assertTrue(any(f["location"]["designator"] == "R1" for f in hits))
        self.assertTrue(all(f["location"]["file"] and f["location"]["line"] for f in hits))

    def test_bad_02_duplicate_and_missing_designator(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_02")
        # P1 中把 R2 改为 R1（重复），P2 中把 R5 改为 R?（缺失）
        _mutate_file_lines(
            bad / "sch" / "Schematic1" / "P1.esch2",
            lambda ls: [
                l.replace('"value":"R2"', '"value":"R1"') if '"key":"Designator"' in l and '"value":"R2"' in l else l
                for l in ls
            ],
        )
        _mutate_file_lines(
            bad / "sch" / "Schematic1" / "P2.esch2",
            lambda ls: [
                l.replace('"value":"R5"', '"value":"R?"') if '"key":"Designator"' in l and '"value":"R5"' in l else l
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "duplicate_or_missing_designator"]
        self.assertGreaterEqual(len(hits), 3)
        self.assertTrue(any("重复" in f["message"] and f["location"]["designator"] == "R1" for f in hits))
        self.assertTrue(any("缺失" in f["message"] and f["location"]["designator"] == "R?" for f in hits))

    def test_bad_03_missing_footprint(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_03")
        # 将 PCB 中 C1 的 Footprint 属性置空
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l.replace('"value":"b266ee7639f584b0"', '"value":""')
                if '"id":"af904f310668056ee17"' in l
                else l
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "missing_footprint"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["location"]["designator"], "C1")
        self.assertEqual(hits[0]["location"]["file"], "pcb/PCB1.epcb2")

    def test_bad_04_silkscreen_on_pad_and_out_of_board(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_04")
        # 将 C1 丝印移到焊盘中心，并新增一条板框外丝印 STRING
        extra_string = (
            '{"type":"STRING","ticket":9999,"id":"bad_silk_out"}||'
            '{"partitionId":"","groupId":0,"locked":false,"zIndex":1,"layerId":3,'
            '"x":-200,"y":-200,"text":"OUT_TEXT","fontFamily":"default","fontSize":45,'
            '"strokeWidth":6,"bold":0,"italic":0,"origin":"LEFT_BOTTOM","angle":0,'
            '"reverse":false,"expansion":0,"mirror":false}|\n'
        )
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l.replace('"x":261.2182,"y":230.3888', '"x":288.889,"y":284.33')
                if '"id":"af904f310668056ee18"' in l
                else l
                for l in ls
            ]
            + [extra_string],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "silkscreen_clearance"]
        issues = {h["extra"]["issue"] for h in hits}
        self.assertIn("silk_on_pad", issues)
        self.assertIn("silk_out_of_board", issues)

    def test_bad_05_track_width_current_mismatch(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_05")
        thin_vcc_line = (
            '{"type":"LINE","ticket":9998,"id":"bad_thin_vcc"}||'
            '{"partitionId":"","groupId":0,"netName":"VCC","layerId":1,'
            '"startX":300,"startY":300,"endX":500,"endY":300,"width":5,'
            '"locked":false,"zIndex":-1}|\n'
        )
        _mutate_file_lines(bad / "pcb" / "PCB1.epcb2", lambda ls: ls + [thin_vcc_line])
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "track_width_current"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["location"]["net_name"], "VCC")
        self.assertAlmostEqual(hits[0]["extra"]["actual_width_mm"], 0.127, places=3)

    def test_bad_06_missing_lcsc_part_in_bom(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_06")
        # 将工程内所有 UMK105CG181JV-F DEVICE 的 Supplier Part 清空
        for rel in (
            Path("sch/Schematic1/P1.esch2"),
            Path("sch/Schematic1/P2.esch2"),
            Path("sch/Schematic1/P3.esch2"),
            Path("pcb/PCB1.epcb2"),
        ):
            _mutate_file_lines(
                bad / rel,
                lambda ls: [
                    l.replace('"Supplier Part":"C2176712"', '"Supplier Part":""')
                    if '"title":"UMK105CG181JV-F"' in l
                    else l
                    for l in ls
                ],
            )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "bom_and_lcsc_part"]
        self.assertEqual(len(hits), 3)  # C1, C2, C3
        self.assertEqual({h["location"]["designator"] for h in hits}, {"C1", "C2", "C3"})

    def test_bad_07_sch_pcb_designator_mismatch(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_07")
        # PCB 中 C3 的位号属性改为 C99：原理图侧 C3 缺失 + PCB 侧 C99 多余
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l.replace('"value":"C3"', '"value":"C99"') if '"id":"28ce0dbf19655c97e18"' in l else l
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "sch_pcb_consistency"]
        self.assertEqual(len(hits), 2)
        self.assertEqual({h["extra"]["scope"] for h in hits}, {"missing_in_pcb", "extra_in_pcb"})
        self.assertEqual({h["location"]["designator"] for h in hits}, {"C3", "C99"})
        self.assertTrue(all(h["location"]["file"] and h["location"]["line"] for h in hits))

    def test_bad_08_missing_board_outline(self) -> None:
        bad = _copy_good_board(self.tmp_dir, "bad_08")
        # 删除唯一的 BOARD_OUTLINE POLY 记录
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [l for l in ls if '"id":"06bf6d5071462681"' not in l],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "board_outline_missing"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["severity"], "warning")
        self.assertEqual(hits[0]["location"]["file"], "pcb/PCB1.epcb2")

    def test_native_unannotated_device_reports_e002(self) -> None:
        # 客户端原生最小工程：未标注器件（Designator=null）必须报 E002，不得静默漏报
        native = REPO_ROOT / "tests" / "fixtures" / "client-native-minimal" / "project"
        report = run_rules(parse_eprj3_project(native).to_dict())
        e002 = [f for f in report["findings"] if f["rule_id"] == "E002"]
        self.assertEqual(len(e002), 1)
        self.assertIn("缺失", e002[0]["message"])
        self.assertEqual(report["summary"]["error"], 5)
        self.assertEqual(report["summary"]["warning"], 1)

    def test_custom_config_override_and_cli_reports_and_exit_codes(self) -> None:
        # 1) 好板 CLI check -> 退出码 0，产出 JSON 与 Markdown 报告
        json_out = self.tmp_dir / "good_report.json"
        md_out = self.tmp_dir / "good_report.md"
        rc_good = cli_main(
            ["check", str(GOOD_BOARD), "--no-color", "--json-out", str(json_out), "--md-out", str(md_out)]
        )
        self.assertEqual(rc_good, 0)
        self.assertTrue(json_out.is_file())
        self.assertTrue(md_out.is_file())
        self.assertIn("工程体检报告", md_out.read_text(encoding="utf-8"))

        # 2) 坏板（error）CLI check -> 退出码 1
        bad = _copy_good_board(self.tmp_dir, "bad_cli")
        thin_vcc_line = (
            '{"type":"LINE","ticket":9998,"id":"bad_thin_vcc"}||'
            '{"partitionId":"","groupId":0,"netName":"VCC","layerId":1,'
            '"startX":300,"startY":300,"endX":500,"endY":300,"width":5,'
            '"locked":false,"zIndex":-1}|\n'
        )
        _mutate_file_lines(bad / "pcb" / "PCB1.epcb2", lambda ls: ls + [thin_vcc_line])
        rc_bad = cli_main(["check", str(bad), "--no-color"])
        self.assertEqual(rc_bad, 1)

        # 3) 通过自定义配置文件关闭 track_width_current -> 恢复返回 0
        cfg_file = self.tmp_dir / "custom_rules.json"
        cfg_file.write_text(
            json.dumps({"rules": {"track_width_current": {"enabled": False}}}),
            encoding="utf-8",
        )
        loaded = load_rules_config(cfg_file)
        self.assertFalse(loaded["rules"]["track_width_current"]["enabled"])
        rc_disabled = cli_main(["check", str(bad), "--config", str(cfg_file), "--no-color"])
        self.assertEqual(rc_disabled, 0)


if __name__ == "__main__":
    unittest.main()
