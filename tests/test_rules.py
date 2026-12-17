"""阶段 2 规则引擎“好 / 坏”对照测试与报告/退出码验证。"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.cli import main as cli_main
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
MIT_EXAMPLE = REPO_ROOT / "tests" / "fixtures" / "mit-example"


def _copy_mit_example(tmp_root: Path, name: str) -> Path:
    dest = tmp_root / name
    shutil.copytree(MIT_EXAMPLE, dest)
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

    def test_mit_example_has_zero_findings(self) -> None:
        ir = parse_eprj3_project(MIT_EXAMPLE).to_dict()
        report = run_rules(ir)
        self.assertEqual(report["summary"]["total_findings"], 0)
        self.assertEqual(report["summary"]["error"], 0)
        self.assertEqual(report["summary"]["warning"], 0)
        self.assertTrue(report["summary"]["passed"])

    def test_bad_01_unconnected_net_and_dangling_pin(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_01")
        # 1) 将 P1 中 R1 向右移动 100（原理图坐标），使其两引脚脱离导线
        _mutate_file_lines(
            bad / "sch" / "Schematic1" / "P1.esch2",
            lambda ls: [
                l.replace('"x":660,"y":1200', '"x":760,"y":1200')
                if '"type":"COMPONENT"' in l and '"id":"eb1ae846ee83c62c"' in l
                else l
                for l in ls
            ],
        )
        # 2) 将 PCB 中 J1 的 1 号焊盘网络清空（修改真实的 PAD_NET 记录）
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l.replace('"padNet":"VBUS5V"', '"padNet":""')
                if '"type":"PAD_NET"' in l
                and '\\"PAD_NET\\",\\"57492103ba51e62b\\",\\"1\\",\\"e1\\"' in l
                else l
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "unconnected_net_or_pin"]
        self.assertEqual(len(hits), 3)  # R1 两引脚悬空 + J1:1 一个未分配网络焊盘
        dangling = [f for f in hits if f["location"]["designator"] == "R1"]
        self.assertEqual({f["extra"]["pin_number"] for f in dangling}, {"1", "2"})
        self.assertTrue(all("悬空未连接" in f["message"] for f in dangling))
        unassigned = [f for f in hits if f["location"]["designator"] == "J1"]
        self.assertEqual(len(unassigned), 1)
        self.assertIn("未分配网络", unassigned[0]["message"])
        self.assertEqual(unassigned[0]["extra"]["pad_id"], "57492103ba51e62b:e1")
        self.assertTrue(all(f["location"]["file"] and f["location"]["line"] for f in hits))

    def test_bad_02_duplicate_and_missing_designator(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_02")
        # 同一页 P1 中把 R2 改为 R1（重复），把 R3 的实例位号改为 R?（缺失）
        _mutate_file_lines(
            bad / "sch" / "Schematic1" / "P1.esch2",
            lambda ls: [
                (
                    l.replace('"value":"R2"', '"value":"R1"')
                    if '"key":"Designator"' in l
                    and '"parentId":"aaed9a0886e06b0e"' in l
                    and '"value":"R2"' in l
                    else l.replace('"value":"R3"', '"value":"R?"')
                    if '"key":"Designator"' in l
                    and '"parentId":"8ed1a0aa3c33d788"' in l
                    and '"value":"R3"' in l
                    else l
                )
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "duplicate_or_missing_designator"]
        self.assertEqual(len(hits), 3)  # 重复 R1 的两处原理图器件 + 缺失 R? 的一处
        duplicates = [f for f in hits if "重复" in f["message"]]
        self.assertEqual(len(duplicates), 2)
        self.assertEqual({f["location"]["designator"] for f in duplicates}, {"R1"})
        missing = [f for f in hits if "缺失" in f["message"]]
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0]["location"]["designator"], "R?")
        self.assertTrue(all(f["location"]["file"] and f["location"]["line"] for f in hits))

    def test_bad_03_missing_footprint(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_03")
        # 将 PCB 中 C1 实例的 Footprint 属性置空（保留原理图 C1 不变）
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l.replace('"value":"f11fd053052c204d"', '"value":""')
                if '"type":"ATTR"' in l and '"id":"1de0f43175bc7d3ee17"' in l
                else l
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "missing_footprint"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["location"]["designator"], "C1")
        self.assertEqual(hits[0]["location"]["file"], "pcb/PCB1.epcb2")
        self.assertEqual(hits[0]["extra"]["scope"], "pcb")

    def test_bad_04_silkscreen_on_pad_and_out_of_board(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_04")
        # 将派生板 C1 丝印移回其原始焊盘位置，并新增一条板框外丝印 STRING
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
                l.replace('"x":860,"y":620', '"x":860,"y":520')
                if '"type":"ATTR"' in l and '"id":"1de0f43175bc7d3ee18"' in l
                else l
                for l in ls
            ]
            + [extra_string],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "silkscreen_clearance"]
        issues = {h["extra"]["issue"] for h in hits}
        self.assertEqual(len(hits), 2)
        self.assertEqual(issues, {"silk_on_pad", "silk_out_of_board"})
        on_pad = next(h for h in hits if h["extra"]["issue"] == "silk_on_pad")
        self.assertEqual(on_pad["location"]["designator"], "C1")
        self.assertEqual(on_pad["extra"]["silk_text"], "C1")
        out = next(h for h in hits if h["extra"]["issue"] == "silk_out_of_board")
        self.assertEqual(out["extra"]["silk_text"], "OUT_TEXT")

    def test_bad_05_track_width_current_mismatch(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_05")
        thin_vbus_line = (
            '{"type":"LINE","ticket":9998,"id":"bad_thin_vbus"}||'
            '{"partitionId":"","groupId":0,"netName":"VBUS5V","layerId":1,'
            '"startX":300,"startY":300,"endX":500,"endY":300,"width":5,'
            '"locked":false,"zIndex":-1}|\n'
        )
        _mutate_file_lines(bad / "pcb" / "PCB1.epcb2", lambda ls: ls + [thin_vbus_line])
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "track_width_current"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["location"]["net_name"], "VBUS5V")
        self.assertAlmostEqual(hits[0]["extra"]["actual_width_mm"], 0.127, places=3)

    def test_bad_06_missing_lcsc_part_in_bom(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_06")
        # 将 4 个 RES 器件实例（R1~R4）的实例级 Supplier Part 清空
        res_instance_attrs = {
            "e_comp_attr_R1_1",
            "e_comp_attr_R2_4",
            "e_comp_attr_R3_7",
            "e_comp_attr_R4_10",
        }

        def clear_res_supplier_parts(ls: list[str]) -> list[str]:
            changed: list[str] = []
            for line in ls:
                if '"type":"ATTR"' in line and any(
                    f'"id":"{attr_id}"' in line for attr_id in res_instance_attrs
                ):
                    line, count = re.subn(r'"value":"C\d+"', '"value":""', line)
                    self.assertEqual(count, 1)
                changed.append(line)
            return changed

        _mutate_file_lines(bad / "sch" / "Schematic1" / "P1.esch2", clear_res_supplier_parts)
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "bom_and_lcsc_part"]
        self.assertEqual(len(hits), 4)  # R1、R2、R3、R4
        self.assertEqual({h["location"]["designator"] for h in hits}, {"R1", "R2", "R3", "R4"})
        self.assertTrue(all("当前: ''" in f["message"] for f in hits))

    def test_bad_07_sch_pcb_designator_mismatch(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_07")
        # PCB 中 D2 的实例位号改为 D99：原理图侧 D2 缺失 + PCB 侧 D99 多余
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l.replace('"value":"D2"', '"value":"D99"')
                if '"type":"ATTR"' in l and '"id":"151a83fe4492de2baf3a71ab4f0f93e0"' in l
                else l
                for l in ls
            ],
        )
        report = run_rules(parse_eprj3_project(bad).to_dict())
        hits = [f for f in report["findings"] if f["rule_key"] == "sch_pcb_consistency"]
        self.assertEqual(len(hits), 2)
        self.assertEqual(
            {h["extra"]["scope"]: h["location"]["designator"] for h in hits},
            {"missing_in_pcb": "D2", "extra_in_pcb": "D99"},
        )
        self.assertTrue(all(h["location"]["file"] and h["location"]["line"] for h in hits))

    def test_bad_08_missing_board_outline(self) -> None:
        bad = _copy_mit_example(self.tmp_dir, "bad_08")
        # 删除唯一的 BOARD_OUTLINE POLY 记录
        _mutate_file_lines(
            bad / "pcb" / "PCB1.epcb2",
            lambda ls: [
                l
                for l in ls
                if not (
                    '"type":"POLY"' in l
                    and '"id":"06bf6d5071462681"' in l
                    and '"polyType":"BOARD_OUTLINE"' in l
                )
            ],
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
        # 1) MIT 干净派生板 CLI check -> 退出码 0，产出 JSON 与 Markdown 报告
        json_out = self.tmp_dir / "good_report.json"
        md_out = self.tmp_dir / "good_report.md"
        rc_good = cli_main(
            ["check", str(MIT_EXAMPLE), "--no-color", "--json-out", str(json_out), "--md-out", str(md_out)]
        )
        self.assertEqual(rc_good, 0)
        self.assertTrue(json_out.is_file())
        self.assertTrue(md_out.is_file())
        self.assertIn("工程体检报告", md_out.read_text(encoding="utf-8"))

        # 2) 坏板（error）CLI check -> 退出码 1
        bad = _copy_mit_example(self.tmp_dir, "bad_cli")
        thin_vbus_line = (
            '{"type":"LINE","ticket":9998,"id":"bad_thin_vbus"}||'
            '{"partitionId":"","groupId":0,"netName":"VBUS5V","layerId":1,'
            '"startX":300,"startY":300,"endX":500,"endY":300,"width":5,'
            '"locked":false,"zIndex":-1}|\n'
        )
        _mutate_file_lines(bad / "pcb" / "PCB1.epcb2", lambda ls: ls + [thin_vbus_line])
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
