"""v0.2.1-2：V3 非法载荷 schema 隔离、墓碑保留与 DELETE_DOC 最终一致性回归。"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor.cli import main as cli_main
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.log_parser import parse_log_line, parse_log_text
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO_ROOT / "tests" / "fixtures" / "good-board" / "project"


def _compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _record(
    rec_type: str,
    rec_id: str | None,
    ticket: int | None,
    payload: Any,
    *,
    client: str | None = None,
    raw_payload: str | None = None,
) -> str:
    head: dict[str, Any] = {"type": rec_type}
    if rec_id is not None:
        head["id"] = rec_id
    if ticket is not None:
        head["ticket"] = ticket
    if client is not None:
        head["client"] = client
    body = raw_payload if raw_payload is not None else _compact(payload)
    return _compact(head) + "||" + body + "|"


DOCHEAD = _record(
    "DOCHEAD",
    None,
    None,
    {"docType": "SCH_PAGE", "uuid": "doc-schema-1", "client": "doc"},
)
GOOD_ATTR = _record(
    "ATTR", "a1", 10, {"parentId": "c1", "key": "Designator", "value": "R1"}
)

# 四类非对象 JSON 根：null / 数组 / 数字 / 字符串（均为合法 JSON，但不是合法载荷）。
INVALID_ROOTS: tuple[tuple[str, str, str], ...] = (
    ("null", "null", "null"),
    ("array", "[]", "list"),
    ("number", "2", "number"),
    ("string", '"abc"', "str"),
)

# 任务要求按记录类型覆盖的几何/图元/文档类型（非空 JSON 标量根一律拒绝）。
SCHEMA_RECORD_TYPES = (
    "ATTR",
    "COMPONENT",
    "PAD",
    "LINE",
    "ARC",
    "VIA",
    "POLY",
    "NET",
    "NETLABEL",
    "PORT",
    "PIN",
    "META",
    "STRING",
    "WIRE",
    "DOCHEAD",
    "DELETE_DOC",
)

VALID_PAYLOADS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("ATTR", {"parentId": "", "key": "Value", "value": None, "x": None, "valueVisible": False}),
    ("COMPONENT", {"x": 0, "y": 0, "rotation": 90, "isMirror": False, "attrs": {}}),
    (
        "PAD",
        {
            "centerX": 10.5,
            "centerY": -2,
            "netName": "GND",
            "layerId": 1,
            "defaultPad": {"padType": "ELLIPSE", "width": 60, "height": 60},
            "hole": {"holeType": "ROUND", "width": 20, "height": 20},
        },
    ),
    ("LINE", {"startX": 0, "startY": 0, "endX": 100, "endY": 50, "width": 6, "layerId": 1}),
    ("ARC", {"startX": 0, "startY": 0, "endX": 10, "endY": 20, "width": 6, "angle": 90}),
    ("VIA", {"centerX": 1, "centerY": 2, "holeDiameter": 12, "viaDiameter": 24}),
    ("POLY", {"layerId": 11, "polyType": "BOARD_OUTLINE", "width": 10, "path": ["R", 0, 0, 100, 50]}),
    (
        "POLY",
        {"groupId": "", "points": [{"x": -2, "y": 8}, {"x": -2, "y": -8}], "closed": False, "strokeWidth": None},
    ),
    (
        "POLY",
        {"groupId": "0", "layer": 4, "rotation": 0, "strokeWidth": 0, "ploys": [["R", 0, 0, 1, 1]]},
    ),
    (
        "NET",
        {
            "netType": None,
            "specialColor": None,
            "retLine": True,
            "differentialName": None,
            "isPositiveNet": False,
            "equalLengthGroupName": None,
        },
    ),
    ("NETLABEL", {"net": "VCC", "x": 100, "y": 100}),
    ("NETLABEL", {"name": "GND", "x": 0, "y": 0}),
    ("PORT", {"net": "FIX33_OK_NET", "x": "12.5", "y": -3.5}),
    ("PIN", {"x": -20, "y": 0, "length": 10, "rotation": 0, "pinShape": "NONE"}),
    (
        "META",
        {
            "title": "Page1",
            "attributes": {"@Page Name": "Page1"},
            "tags": [],
            "images": [],
            "docType": 20,
            "zIndex": None,
        },
    ),
    ("STRING", {"layerId": 3, "text": "OUT_TEXT", "x": -200, "y": -200, "fontSize": 45, "angle": 0}),
    # WIRE 的真实载荷可以只有样式字段或空对象，不能误判成非对象/缺少轨迹几何。
    ("WIRE", {}),
    ("NET", {"netName": "GND"}),
    ("DOCHEAD", {"docType": "PCB", "uuid": "p1", "client": "c1"}),
    ("DELETE_DOC", {"isDelete": True}),
)


def _append_records(path: Path, lines: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n".join(lines) + "\n", encoding="utf-8")


def _first_pcb_component(project: Path) -> tuple[Path, dict[str, Any]]:
    for path in sorted((project / "pcb").glob("*.epcb2")):
        for rec in (
            rec
            for sec in parse_log_text(path.read_text(encoding="utf-8"))
            for rec in sec.records
        ):
            if rec.type == "COMPONENT" and rec.parse_error is None and isinstance(rec.data, dict):
                return path, {"id": rec.id, "ticket": rec.ticket or 0, "data": rec.data}
    raise AssertionError("good-board 中未找到合法 COMPONENT")


class InvalidRootSchemaTest(unittest.TestCase):
    """null/数组/数字/字符串四类非法根：逐类型 100% 拒收，且永不当成删除。"""

    def test_four_invalid_root_categories_rejected_for_every_schema_type(self) -> None:
        attempts = 0
        rejected = 0
        for category, raw, actual_type in INVALID_ROOTS:
            for rec_type in SCHEMA_RECORD_TYPES:
                with self.subTest(category=category, rec_type=rec_type):
                    line = _record(rec_type, "x", 2, None, raw_payload=raw)
                    rec = parse_log_line(line, 0, 1)
                    self.assertIsNotNone(rec)
                    assert rec is not None
                    attempts += 1
                    self.assertFalse(rec.is_deleted, "非空 JSON 标量载荷不是删除墓碑")
                    self.assertFalse(rec.malformed_error)
                    self.assertTrue(rec.payload_error)
                    self.assertTrue(rec.parse_error)
                    self.assertEqual(rec.payload_error, rec.payload_schema_error)
                    self.assertIn("payload_schema_error", rec.payload_schema_error or "")
                    self.assertIn(f"{rec_type}.载荷", rec.payload_schema_error or "")
                    self.assertIn("期望 dict（JSON 对象）", rec.payload_schema_error or "")
                    self.assertIn(f"实际 {actual_type}", rec.payload_schema_error or "")
                    if rec.payload_schema_error:
                        rejected += 1
        self.assertEqual(attempts, len(INVALID_ROOTS) * len(SCHEMA_RECORD_TYPES))
        self.assertEqual(rejected, attempts, "四类非法根必须 100% 拒收")

    def test_unknown_record_type_scalar_root_also_rejected_but_object_accepted(self) -> None:
        bad = parse_log_line(_record("FUTURE_GEOMETRY", "f1", 2, None, raw_payload="[]"), 0, 1)
        self.assertTrue(bad and bad.payload_schema_error and "FUTURE_GEOMETRY.载荷" in bad.payload_schema_error)
        good = parse_log_line(_record("FUTURE_GEOMETRY", "f1", 2, {"x": 1}), 0, 1)
        self.assertTrue(good and good.parse_error is None and good.payload_schema_error is None)


class FieldSchemaTest(unittest.TestCase):
    """关键字段缺失/类型错误：错误含字段、期望、实际；同时进入 parse_error。"""

    def test_invalid_field_types_report_field_expected_actual(self) -> None:
        cases: tuple[tuple[str, dict[str, Any], str, str, str], ...] = (
            ("ATTR", {"parentId": 1, "key": "k", "value": "v"}, "ATTR.parentId", "str", "number"),
            ("ATTR", {"parentId": "c1", "key": False, "value": "v"}, "ATTR.key", "str", "bool"),
            ("ATTR", {"parentId": "c1", "key": "k", "value": []}, "ATTR.value", "str|null", "list"),
            ("ATTR", {"parentId": "c1", "key": "k", "value": "v", "x": []}, "ATTR.x", "number", "list"),
            ("COMPONENT", {"x": "abc", "y": 0}, "COMPONENT.x", "number", "str"),
            ("COMPONENT", {"x": 0, "y": [1, 2]}, "COMPONENT.y", "number", "list"),
            ("COMPONENT", {"x": 0, "y": 0, "attrs": []}, "COMPONENT.attrs", "dict", "list"),
            ("COMPONENT", {"x": 0, "y": 0, "isMirror": "yes"}, "COMPONENT.isMirror", "bool", "str"),
            ("PAD", {"centerX": "bad", "centerY": 0, "defaultPad": {"width": 1, "height": 1}}, "PAD.centerX", "number", "str"),
            (
                "PAD",
                {"centerX": 0, "centerY": 0, "defaultPad": {"width": {}, "height": 1}},
                "PAD.defaultPad.width",
                "number",
                "dict",
            ),
            ("PAD", {"centerX": 0, "centerY": 0}, "PAD.defaultPad", "dict", "missing"),
            ("LINE", {"startX": "NaN", "startY": 0, "endX": 1, "endY": 1}, "LINE.startX", "number", "str"),
            ("LINE", {"startX": 0, "startY": 0, "endX": 1, "endY": 1, "width": True}, "LINE.width", "number", "bool"),
            ("ARC", {"startX": 0, "startY": 0, "endX": 1}, "ARC.endY", "number", "missing"),
            ("VIA", {"centerX": 0, "centerY": 0, "holeDiameter": "x", "viaDiameter": 10}, "VIA.holeDiameter", "number", "str"),
            ("POLY", {"layerId": 11, "polyType": "BOARD_OUTLINE", "width": 10, "path": "R"}, "POLY.path", "list", "str"),
            ("POLY", {}, "POLY.几何字段", "非空几何结构", "missing"),
            ("NET", {"retLine": "true"}, "NET.retLine", "bool", "str"),
            ("NETLABEL", {"net": "GND", "x": [1], "y": 0}, "NETLABEL.x", "number", "list"),
            ("NETLABEL", {"net": [], "x": 0, "y": 0}, "NETLABEL.net", "str|null", "list"),
            ("PORT", {"name": 3, "x": 0, "y": 0}, "PORT.name", "str|null", "number"),
            ("PORT", {"net": "GND", "x": {"bad": 1}, "y": 0}, "PORT.x", "number", "dict"),
            ("PIN", {"x": 0, "y": 0, "rotation": "ninety"}, "PIN.rotation", "number", "str"),
            ("META", {"title": []}, "META.title", "str", "list"),
            ("META", {"title": "P1", "attributes": []}, "META.attributes", "dict", "list"),
            ("STRING", {"text": [], "x": 0, "y": 0}, "STRING.text", "str", "list"),
            ("STRING", {"text": "R1", "x": 0, "y": 0, "fontSize": "big"}, "STRING.fontSize", "number", "str"),
            ("WIRE", {"zIndex": "top"}, "WIRE.zIndex", "有限数（非 bool/NaN/Infinity）|null", "str"),
            ("DOCHEAD", {"docType": 20}, "DOCHEAD.docType", "str", "number"),
            ("DELETE_DOC", {"isDelete": "false"}, "DELETE_DOC.isDelete", "bool", "str"),
        )
        for rec_type, payload, field, expected, actual in cases:
            with self.subTest(rec_type=rec_type, field=field):
                rec = parse_log_line(_record(rec_type, "x", 2, payload), 0, 1)
                self.assertIsNotNone(rec)
                assert rec is not None
                self.assertIsNone(rec.head_error)
                self.assertIsNone(rec.malformed_error)
                self.assertFalse(rec.is_deleted)
                self.assertTrue(rec.payload_error)
                self.assertEqual(rec.payload_error, rec.payload_schema_error)
                self.assertEqual(rec.parse_error, rec.payload_schema_error)
                message = rec.payload_schema_error or ""
                self.assertIn("payload_schema_error", message)
                self.assertIn(field, message)
                self.assertIn(f"期望 {expected}", message)
                self.assertIn(f"实际 {actual}", message)

    def test_clearing_attr_parent_key_or_value_is_rejected(self) -> None:
        valid = {"parentId": "c1", "key": "Designator", "value": "R1"}
        for key in ("parentId", "key", "value"):
            with self.subTest(cleared=key):
                payload = dict(valid)
                del payload[key]
                rec = parse_log_line(_record("ATTR", "a1", 99, payload), 0, 1)
                self.assertTrue(rec and rec.payload_schema_error)
                self.assertIn(f"ATTR.{key}", rec.payload_schema_error or "")
                self.assertIn("missing（字段缺失）", rec.payload_schema_error or "")

    def test_all_valid_official_shaped_payloads_pass_without_false_positive(self) -> None:
        for index, (rec_type, payload) in enumerate(VALID_PAYLOADS):
            with self.subTest(rec_type=rec_type, index=index):
                rec = parse_log_line(_record(rec_type, f"v{index}", 1, payload), 0, 1)
                self.assertIsNotNone(rec)
                assert rec is not None
                self.assertIsNone(rec.payload_error)
                self.assertIsNone(rec.payload_schema_error)
                self.assertIsNone(rec.parse_error)
                self.assertFalse(rec.is_deleted)


class CandidateIsolationOrderTest(unittest.TestCase):
    """四类坏根 × 高低 ticket × 顺序：坏候选拒收 100%，合法旧值保留 100%。"""

    def test_bad_candidates_rejected_and_legal_values_retained_regardless_of_order(self) -> None:
        rejected = 0
        retained = 0
        total = 0
        for category, raw, _ in INVALID_ROOTS:
            for bad_ticket in (5, 20):
                for order in ("good-then-bad", "bad-then-good"):
                    with self.subTest(category=category, bad_ticket=bad_ticket, order=order):
                        bad = _record("ATTR", "a1", bad_ticket, None, raw_payload=raw)
                        lines = [DOCHEAD, GOOD_ATTR, bad] if order == "good-then-bad" else [DOCHEAD, bad, GOOD_ATTR]
                        sec = parse_log_text("\n".join(lines))[0]
                        total += 1
                        active = sec.active_atoms("ATTR")
                        if len(active) == 1 and active[0].winner.data["value"] == "R1":
                            retained += 1
                        self.assertEqual(len(active), 1)
                        atom = active[0]
                        self.assertEqual(atom.id, "a1")
                        self.assertEqual(atom.data, {"parentId": "c1", "key": "Designator", "value": "R1"})
                        self.assertFalse(atom.deleted)
                        self.assertFalse(atom.quarantined)
                        self.assertEqual(atom.winner.ticket, 10)
                        self.assertEqual(len(atom.rejected_records), 1)
                        rejected_rec = atom.rejected_records[0]
                        self.assertEqual(rejected_rec.ticket, bad_ticket)
                        self.assertFalse(rejected_rec.is_deleted)
                        self.assertTrue(rejected_rec.payload_schema_error)
                        self.assertIn("payload_schema_error", rejected_rec.payload_error or "")
                        self.assertIn("payload_schema_error", rejected_rec.parse_error or "")
                        if rejected_rec.payload_schema_error:
                            rejected += 1
        self.assertEqual(rejected, total, "坏候选必须全部被 schema 拒收")
        self.assertEqual(retained, total, "合法旧值必须全部保留")
        self.assertEqual(total, len(INVALID_ROOTS) * 2 * 2)

    def test_only_bad_candidate_is_quarantined_not_active_not_deleted(self) -> None:
        for rec_type, payload in (
            ("COMPONENT", {"x": "bad", "y": 0}),
            ("ATTR", {"parentId": "c1", "key": "Designator", "value": {"x": 1}}),
            ("STRING", {"text": "R1", "x": 0}),
        ):
            with self.subTest(rec_type=rec_type):
                bad = _record(rec_type, "only", 99, payload)
                sec = parse_log_text("\n".join([DOCHEAD, bad]))[0]
                self.assertEqual(sec.active_atoms(), [])
                self.assertFalse(sec.deleted)
                atom = next(a for a in sec.atoms if a.id == "only")
                self.assertTrue(atom.quarantined)
                self.assertFalse(atom.deleted)
                self.assertIsNone(atom.data)
                self.assertEqual(atom.winner.ticket, 99)
                self.assertEqual(len(atom.rejected_records), 1)
                self.assertTrue(atom.rejected_records[0].payload_schema_error)

    def test_later_valid_lower_ticket_replaces_quarantined_atom(self) -> None:
        bad = _record("COMPONENT", "c1", 99, {"x": None, "y": None})
        still_bad = _record("COMPONENT", "c1", 50, {"x": 0})  # 低票但同样缺 y，仍不得成为 winner
        sec = parse_log_text("\n".join([DOCHEAD, bad, still_bad]))[0]
        comp = next(a for a in sec.atoms if a.id == "c1")
        self.assertTrue(comp.quarantined)
        self.assertEqual(comp.winner.ticket, 99)
        self.assertEqual(len(comp.rejected_records), 2)
        self.assertEqual(sec.active_atoms("COMPONENT"), [])

        good_comp = _record("COMPONENT", "c1", 1, {"x": 12.5, "y": -3.5})
        sec2 = parse_log_text("\n".join([DOCHEAD, bad, good_comp]))[0]
        comp2 = next(a for a in sec2.atoms if a.id == "c1")
        self.assertFalse(comp2.quarantined)
        self.assertFalse(comp2.deleted)
        self.assertEqual(comp2.winner.ticket, 1)
        self.assertEqual(comp2.data, {"x": 12.5, "y": -3.5})
        self.assertEqual(len(comp2.rejected_records), 1)
        self.assertEqual([a.id for a in sec2.active_atoms("COMPONENT")], ["c1"])


class TombstonePreservationTest(unittest.TestCase):
    """合法空载荷墓碑（head||/|||）保持无错、is_deleted、可覆盖旧票。"""

    def test_both_empty_payload_tombstone_forms_remain_valid(self) -> None:
        for suffix in ("|||", "||"):
            with self.subTest(suffix=suffix):
                line = '{"type":"ATTR","id":"a1","ticket":23}' + suffix
                rec = parse_log_line(line, 2, 3)
                self.assertIsNotNone(rec)
                assert rec is not None
                self.assertEqual(rec.data_raw, "")
                self.assertIsNone(rec.data)
                self.assertTrue(rec.is_deleted)
                self.assertTrue(rec.has_separator)
                self.assertIsNone(rec.head_error)
                self.assertIsNone(rec.payload_error)
                self.assertIsNone(rec.payload_schema_error)
                self.assertIsNone(rec.parse_error)

                sec = parse_log_text("\n".join([DOCHEAD, GOOD_ATTR, line]))[0]
                self.assertEqual(sec.active_atoms("ATTR"), [])
                atom = next(a for a in sec.atoms if a.id == "a1")
                self.assertTrue(atom.deleted)
                self.assertFalse(atom.quarantined)
                self.assertEqual(atom.winner.ticket, 23)
                self.assertEqual(atom.rejected_records, [])
                self.assertIsNone(atom.winner.payload_schema_error)

    def test_parse_json_failure_keeps_original_payload_error_without_schema_error(self) -> None:
        rec = parse_log_line('{"type":"ATTR","id":"a1","ticket":2}||{"parentId":', 0, 1)
        self.assertTrue(rec and rec.payload_error and rec.parse_error)
        self.assertIn("内层载荷 JSON 解析失败", rec.payload_error or "")
        self.assertIsNone(rec.payload_schema_error)
        self.assertFalse(rec.is_deleted)


class DeleteDocMergeTest(unittest.TestCase):
    """DELETE_DOC：ticket 更高、同票 doc/记录 client 更小最终一致；非法/重复不覆盖。"""

    def _deleted(self, deletes: list[tuple[int, bool, str | None]], doc_client: str = "doc") -> tuple[bool, list[Any]]:
        doc = _record("DOCHEAD", None, None, {"docType": "SCH_PAGE", "uuid": "doc-delete", "client": doc_client})
        meta = _record("META", "META", 1, {"title": "P"})
        records = [doc, meta]
        for ticket, flag, client in deletes:
            records.append(_record("DELETE_DOC", None, ticket, {"isDelete": flag}, client=client))
        sec = parse_log_text("\n".join(records))[0]
        return sec.deleted, sec.records

    def test_higher_ticket_delete_true_cannot_be_resurrected_by_lower_ticket_false(self) -> None:
        for deletes in (
            [(5, True, None), (3, False, None)],
            [(3, False, None), (5, True, None)],
        ):
            with self.subTest(deletes=deletes):
                deleted, _ = self._deleted(deletes)
                self.assertTrue(deleted)

    def test_higher_ticket_false_overrides_lower_ticket_true(self) -> None:
        for deletes in (
            [(5, False, None), (3, True, None)],
            [(3, True, None), (5, False, None)],
        ):
            with self.subTest(deletes=deletes):
                deleted, _ = self._deleted(deletes)
                self.assertFalse(deleted)

    def test_same_ticket_smaller_effective_client_wins_in_both_orders(self) -> None:
        cases = (
            # doc client = b；记录自身 client=a 更小 → false 胜。
            ("b", [(5, True, None), (5, False, "a")], False),
            ("b", [(5, False, "a"), (5, True, None)], False),
            # doc client = z；两条记录自身 client 都给出，x<y → false 胜。
            ("z", [(5, True, "y"), (5, False, "x")], False),
            ("z", [(5, False, "x"), (5, True, "y")], False),
            # 记录 1 走 doc client=a，记录 2 自身 client=b>a → true 胜。
            ("a", [(5, True, None), (5, False, "b")], True),
            ("a", [(5, False, "b"), (5, True, None)], True),
        )
        for doc_client, deletes, expected in cases:
            with self.subTest(doc_client=doc_client, deletes=deletes):
                deleted, _ = self._deleted(deletes, doc_client=doc_client)
                self.assertEqual(deleted, expected)

    def test_duplicate_same_priority_first_valid_candidate_is_not_overwritten(self) -> None:
        deleted, _ = self._deleted([(5, True, None), (5, False, None)])
        self.assertTrue(deleted)
        deleted, _ = self._deleted([(5, False, None), (5, True, None)])
        self.assertFalse(deleted)

    def test_invalid_delete_doc_never_overrides_valid_decision(self) -> None:
        for invalid_payload in (None, [], 2, "abc", {"isDelete": "false"}, {"isDelete": 0}, {"isDelete": None}, {}):
            raw = invalid_payload if isinstance(invalid_payload, str) else None
            # 字符串 "abc" 要作为非法 JSON 字符串根，而不是 Python 字符串被 json.dumps 成合法 str 根。
            if isinstance(invalid_payload, str):
                raw, payload = '"abc"', None
            else:
                payload = invalid_payload
            bad = _record("DELETE_DOC", None, 99, payload, raw_payload=raw)
            for initial, expected in ((True, True), (False, False)):
                with self.subTest(invalid=invalid_payload, initial=initial):
                    doc = _record("DOCHEAD", None, None, {"docType": "SCH_PAGE", "uuid": "d", "client": "doc"})
                    good = _record("DELETE_DOC", None, 5, {"isDelete": initial})
                    for order in ((doc, good, bad), (doc, bad, good)):
                        sec = parse_log_text("\n".join(order))[0]
                        self.assertEqual(sec.deleted, expected)
                        invalid_recs = [r for r in sec.records if r.type == "DELETE_DOC" and r.payload_schema_error]
                        self.assertEqual(len(invalid_recs), 1)
                        self.assertFalse(invalid_recs[0].is_deleted)

    def test_only_invalid_delete_doc_keeps_document_alive_and_is_quarantined(self) -> None:
        doc = _record("DOCHEAD", None, None, {"docType": "SCH_PAGE", "uuid": "d", "client": "doc"})
        meta = _record("META", "META", 1, {"title": "P"})
        bad = _record("DELETE_DOC", "del1", 99, {"isDelete": "true"})
        sec = parse_log_text("\n".join([doc, meta, bad]))[0]
        self.assertFalse(sec.deleted)
        self.assertEqual([a.id for a in sec.active_atoms("META")], ["META"])
        atom = next(a for a in sec.atoms if a.id == "del1")
        self.assertTrue(atom.quarantined)
        self.assertFalse(atom.deleted)
        self.assertTrue(atom.winner.payload_schema_error)
        self.assertIn("DELETE_DOC.isDelete", atom.winner.payload_schema_error or "")


class ProjectFailClosedTest(unittest.TestCase):
    """好板副本注入高票坏载荷/清字段：不覆盖旧值、不假绿；coverage/PARSE/CLI 全链路阻断。"""

    def _assert_project_not_green(
        self,
        proj: Path,
        before_stats: dict[str, Any],
        expected_errors: int,
        *,
        recognized_delta: int = 0,
        encountered_delta: int | None = None,
    ) -> dict[str, Any]:
        ir = parse_eprj3_project(proj).to_dict()
        stats = ir["parse_stats"]
        self.assertEqual(stats["payload_parse_error_records"], expected_errors)
        self.assertEqual(stats["parse_error_records"], expected_errors)
        self.assertEqual(stats["head_parse_error_records"], 0)
        self.assertEqual(stats["malformed_record_lines"], 0)
        expected_recognized = before_stats["records_recognized"] + recognized_delta
        self.assertEqual(stats["records_recognized"], expected_recognized)
        self.assertEqual(
            stats["records_encountered"],
            before_stats["records_encountered"]
            + (expected_errors if encountered_delta is None else encountered_delta),
        )

        cfg = load_rules_config(project_dir=proj)
        rep = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, rep)
        self.assertEqual(cov["coverage_status"], "PARTIAL")
        self.assertNotEqual(cov["coverage_status"], "FULL")
        self.assertEqual(cov["payload_parse_error_records"], expected_errors)
        self.assertEqual(cov["parse_error_records"], expected_errors)
        self.assertEqual(cov["records_recognized"], expected_recognized)
        self.assertFalse(rep["summary"]["passed"])
        self.assertGreaterEqual(rep["summary"]["error"], expected_errors)
        parse_findings = [f for f in rep["findings"] if f["rule_key"] == "parse_integrity"]
        self.assertEqual(len(parse_findings), expected_errors)
        for finding in parse_findings:
            self.assertEqual(finding["severity"], "error")
            self.assertIn("payload_schema_error", finding["message"])
        skipped = [s for s in cov["skipped_objects"] if s.get("reason") == "payload_parse_error"]
        self.assertEqual(len(skipped), expected_errors)
        for entry in skipped:
            self.assertIn("payload_schema_error", entry.get("parse_error") or "")

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli_main(["check", str(proj), "--format", "json"])
        self.assertEqual(rc, 1, msg=err.getvalue())
        payload = json.loads(out.getvalue())
        self.assertFalse(payload["summary"]["passed"])
        self.assertEqual(payload["coverage"]["coverage_status"], "PARTIAL")
        return ir

    def test_high_ticket_bad_candidate_preserves_legal_component_and_degrades_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD_BOARD, proj)
            before_ir = parse_eprj3_project(proj).to_dict()
            before_stats = before_ir["parse_stats"]
            self.assertEqual(before_stats["parse_error_records"], 0)
            pcb_path, comp = _first_pcb_component(proj)
            bad = _record("COMPONENT", comp["id"], comp["ticket"] + 1000, {"x": "abc", "y": [1, 2]})
            _append_records(pcb_path, [bad])

            after_ir = self._assert_project_not_green(proj, before_stats, 1)
            before_comp = next(c for c in before_ir["pcb"]["components"] if c["id"] == comp["id"])
            after_comp = next(c for c in after_ir["pcb"]["components"] if c["id"] == comp["id"])
            self.assertEqual(after_comp, before_comp, "高票坏 COMPONENT 不得覆盖合法旧组件")

    def test_good_board_copy_with_cleared_fields_cannot_fake_green(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD_BOARD, proj)
            before_ir = parse_eprj3_project(proj).to_dict()
            before_stats = before_ir["parse_stats"]
            self.assertEqual(before_stats["parse_error_records"], 0)
            pcb_path, comp = _first_pcb_component(proj)
            lines = pcb_path.read_text(encoding="utf-8").splitlines()
            replaced = 0
            for i, line in enumerate(lines):
                head_text = line.split("||", 1)[0]
                try:
                    head = json.loads(head_text)
                except json.JSONDecodeError:
                    continue
                if head.get("type") == "COMPONENT" and head.get("id") == comp["id"]:
                    lines[i] = _record("COMPONENT", comp["id"], comp["ticket"] or 0, {})
                    replaced += 1
                    break
            self.assertEqual(replaced, 1, "应精确定位 good-board 的合法组件记录")
            pcb_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            after_ir = self._assert_project_not_green(
                proj, before_stats, 1, recognized_delta=-1, encountered_delta=0
            )
            self.assertFalse(
                any(c["id"] == comp["id"] for c in after_ir["pcb"]["components"]),
                "清空 x/y 的坏组件必须隔离，不得以默认 0 坐标进入 active 结果",
            )
            skipped = after_ir["parse_stats"]["skipped_objects"]
            schema_entries = [s for s in skipped if "payload_schema_error" in (s.get("parse_error") or "")]
            self.assertEqual(len(schema_entries), 1)
            message = schema_entries[0]["parse_error"]
            self.assertIn("COMPONENT.x", message)
            self.assertIn("missing（字段缺失）", message)

    def test_high_ticket_bad_attr_does_not_clear_existing_designator(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD_BOARD, proj)
            before_ir = parse_eprj3_project(proj).to_dict()
            before_stats = before_ir["parse_stats"]
            before_designators = sorted(
                c["designator"] for c in before_ir["schematics"]["components"] if c.get("kind") == "device"
            )
            target: Any = None
            sch_path: Path | None = None
            # 多页文件枚举顺序由文件系统决定；按路径排序并扫描所有页，避免平台差异。
            for candidate_path in sorted((proj / "sch").rglob("*.esch2")):
                for sec in parse_log_text(candidate_path.read_text(encoding="utf-8")):
                    target = next(
                        (
                            r
                            for r in sec.records
                            if r.type == "ATTR"
                            and isinstance(r.data, dict)
                            and r.data.get("key") == "Designator"
                            and isinstance(r.data.get("value"), str)
                            and r.data["value"] in before_designators
                        ),
                        None,
                    )
                    if target is not None:
                        break
                if target is not None:
                    sch_path = candidate_path
                    break
            self.assertIsNotNone(target)
            self.assertIsNotNone(sch_path)
            assert target is not None
            assert sch_path is not None
            bad = _record(
                "ATTR",
                target.id,
                (target.ticket or 0) + 1000,
                {"key": "Designator", "value": []},
            )
            _append_records(sch_path, [bad])
            after_ir = self._assert_project_not_green(proj, before_stats, 1)
            after_designators = sorted(
                c["designator"] for c in after_ir["schematics"]["components"] if c.get("kind") == "device"
            )
            self.assertEqual(after_designators, before_designators)
            self.assertIn(target.data["value"], after_designators)


if __name__ == "__main__":
    unittest.main()
