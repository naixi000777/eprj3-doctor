"""阶段 1 解析器与校验器单元测试。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from eprj3_doctor.log_parser import parse_log_text
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.units import pcb_to_mil, pcb_to_mm, sch_to_mil, sch_to_mm
from eprj3_doctor.validator import validate_project_sources, validate_source_file

REPO_ROOT = Path(__file__).resolve().parents[1]
MIT_EXAMPLE = REPO_ROOT / "tests" / "fixtures" / "mit-example"
CLIENT_NATIVE_PROJECT = REPO_ROOT / "tests" / "fixtures" / "client-native-minimal" / "project"


class UnitsTest(unittest.TestCase):
    def test_schematic_units_are_10mil(self) -> None:
        self.assertEqual(sch_to_mil(10), 100.0)
        self.assertAlmostEqual(sch_to_mm(10), 2.54, places=6)

    def test_pcb_units_are_mil(self) -> None:
        self.assertEqual(pcb_to_mil(100), 100.0)
        self.assertAlmostEqual(pcb_to_mm(100), 2.54, places=6)


class LogParserConsistencyTest(unittest.TestCase):
    def test_eventual_consistency_and_deletion(self) -> None:
        raw = "\n".join(
            [
                '{"type":"DOCHEAD"}||{"docType":"SCH_PAGE","uuid":"aaaaaaaaaaaaaaaa","client":"c2"}|',
                '{"type":"META","id":"META","ticket":1}||{"title":"Page1"}|',
                # ticket 更大胜出
                '{"type":"ATTR","id":"a1","ticket":2}||{"parentId":"p1","key":"Name","value":"old"}|',
                '{"type":"ATTR","id":"a1","ticket":5}||{"parentId":"p1","key":"Name","value":"new"}|',
                # ticket 相同时，client 更小者胜出
                '{"type":"ATTR","id":"a2","ticket":3,"client":"c9"}||{"parentId":"p1","key":"Val","value":"lose"}|',
                '{"type":"ATTR","id":"a2","ticket":3,"client":"c1"}||{"parentId":"p1","key":"Val","value":"win"}|',
                # 内层为空字符串视为删除
                '{"type":"ATTR","id":"a3","ticket":1}||{"parentId":"p1","key":"Tmp","value":"1"}|',
                '{"type":"ATTR","id":"a3","ticket":2}|||',
                # 第二段文档被 DELETE_DOC 删除
                '{"type":"DOCHEAD"}||{"docType":"SCH_PAGE","uuid":"bbbbbbbbbbbbbbbb","client":"c1"}|',
                '{"type":"META","id":"META","ticket":1}||{"title":"DeletedPage"}|',
                '{"type":"DELETE_DOC","ticket":2}||{"isDelete":true}|',
            ]
        )
        sections = parse_log_text(raw)
        self.assertEqual(len(sections), 2)

        sec0 = sections[0]
        self.assertFalse(sec0.deleted)
        attrs = {a.id: a.data["value"] for a in sec0.active_atoms("ATTR")}
        self.assertEqual(attrs, {"a1": "new", "a2": "win"})

        sec1 = sections[1]
        self.assertTrue(sec1.deleted)


class MITExampleParserTest(unittest.TestCase):
    def test_parse_mit_example_matches_fixture_counts(self) -> None:
        parsed = parse_eprj3_project(MIT_EXAMPLE)
        summary = parsed.data["summary"]

        # 与 MIT 派生样本（typec-breath-led 的最小丝印位置修改）的真实解析结果一致
        self.assertEqual(summary["schematic_pages"], 1)
        self.assertEqual(summary["schematic_device_components"], 10)
        self.assertEqual(summary["schematic_raw_components"], 37)
        self.assertEqual(summary["schematic_nets"], 8)

        self.assertEqual(summary["pcb_documents"], 1)
        self.assertEqual(summary["pcb_components"], 10)
        self.assertEqual(summary["pcb_pads"], 26)
        self.assertEqual(summary["pcb_tracks"], 0)
        self.assertEqual(summary["pcb_nets"], 8)

        net_names = [n["name"] for n in parsed.data["nets"]]
        self.assertEqual(
            net_names,
            ["BREATH_LED_A", "CTRL_CAP", "DISCH_N", "GND", "PWM_OUT", "PWR_LED_A", "TIM_RC", "VBUS5V"],
        )

        # 确认中间 JSON 可完整序列化
        dumped = json.loads(parsed.dumps())
        self.assertEqual(dumped["schema_version"], "eprj3-doctor.ir/v1")
        self.assertEqual(dumped["pcb"]["tracks"], [])


class ClientNativeProjectTest(unittest.TestCase):
    """客户端原生新建工程回归：未标注器件（磁盘 Designator=null）不得静默漏判。"""

    def test_unannotated_device_is_counted(self) -> None:
        ir = parse_eprj3_project(CLIENT_NATIVE_PROJECT).to_dict()
        summary = ir["summary"]
        self.assertEqual(summary["schematic_pages"], 1)
        self.assertEqual(summary["schematic_device_components"], 1)
        self.assertEqual(summary["schematic_raw_components"], 2)
        self.assertEqual(summary["pcb_pads"], 2)
        self.assertEqual(summary["pcb_nets"], 2)
        devices = [c for c in ir["schematics"]["components"] if c["kind"] == "device"]
        self.assertEqual(len(devices), 1)
        self.assertIsNone(devices[0]["designator"])
        self.assertTrue(devices[0]["device_uuid"])


class ValidateSourceIntegrationTest(unittest.TestCase):
    def test_validate_mit_pcb_and_sch(self) -> None:
        pcb_res = validate_source_file(
            MIT_EXAMPLE / "pcb" / "PCB1.epcb2",
            lenient=True,
            quiet=True,
        )
        # 上游 easyeda-format-skill dd668f5 对该冻结 MIT 样本报 0 error；
        # 86e4d56 起将 PRIMITIVE.color 收紧为非空 string，对样本中 5 条 color=null 记录报 SCHEMA_TYPE。
        pcb_problems = pcb_res.problems
        pcb_errors = [
            p for p in (pcb_problems.values() if isinstance(pcb_problems, dict) else pcb_problems)
            if isinstance(p, dict) and p.get("severity") == "error"
        ]
        self.assertEqual(pcb_res.error_count, len(pcb_errors))
        if pcb_errors:
            self.assertEqual(len(pcb_errors), 5, msg=f"非预期的 PCB 错误数量: {pcb_errors}")
            for err in pcb_errors:
                self.assertEqual(err.get("code"), "SCHEMA_TYPE", msg=str(err))
                msg = str(err.get("message", ""))
                self.assertIn("color", msg)
                self.assertIn("null", msg)
        else:
            self.assertTrue(pcb_res.ok)
            self.assertEqual(pcb_res.error_count, 0)

        sch_res = validate_source_file(
            MIT_EXAMPLE / "sch" / "Schematic1" / "P1.esch2",
            lenient=True,
            quiet=True,
        )
        # MIT 原始样本 P1 含一张内嵌位图引用，上游未随文件提供 BLOB；官方校验器
        # 如实报 1 条 REF_DANGLING。我们只接受这一已知来源限制，其余 error 必须为 0。
        problems = sch_res.problems
        errors = [p for p in (problems.values() if isinstance(problems, dict) else problems)
                  if isinstance(p, dict) and p.get("severity") == "error"]
        self.assertEqual(sch_res.error_count, len(errors))
        self.assertEqual([p.get("code") for p in errors], ["REF_DANGLING"])
        self.assertIn("BLOB", errors[0].get("message", ""))

    def test_validate_minimal_clean_sch_page(self) -> None:
        tmp_file = REPO_ROOT / "tests" / "_tmp_clean_page.esch2"
        try:
            tmp_file.write_text(
                "\n".join(
                    [
                        '{"type":"DOCHEAD"}||{"docType":"SCH","uuid":"1111111111111111","client":"c1"}|',
                        '{"type":"META","id":"META","ticket":1}||{"title":"MainSch","source":"","board":"","zIndex":1,"folder":""}|',
                        '{"type":"DOCHEAD"}||{"docType":"SCH_PAGE","uuid":"2222222222222222","client":"c1"}|',
                        '{"type":"META","id":"META","ticket":1}||{"schematic":"1111111111111111","title":"Page1","source":"","zIndex":1,"folder":""}|',
                        '{"type":"CANVAS","id":"CANVAS","ticket":1}||{"originX":0,"originY":0}|',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            res = validate_source_file(tmp_file, quiet=True)
            self.assertTrue(res.ok, msg=f"validate-source.js 意外报错: {res.problems}")
            self.assertEqual(res.error_count, 0)
        finally:
            if tmp_file.exists():
                tmp_file.unlink()

    def test_validate_project_sources_collects_all_files(self) -> None:
        report = validate_project_sources(MIT_EXAMPLE, lenient=True, quiet=True)
        self.assertEqual(report["files_checked"], 2)


if __name__ == "__main__":
    unittest.main()
