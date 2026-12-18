"""v0.2.1 rules residual regressions: BOM identity keys, physical PCB scope, stable rule IDs."""

from __future__ import annotations

import copy
import unittest
from typing import Any

from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.rules import CANONICAL_RULE_IDS, run_rules
from eprj3_doctor.rules_config import DEFAULT_RULES_CONFIG, load_rules_config


# ---------------------------------------------------------------------------
# BOM / W002 grouping
# ---------------------------------------------------------------------------


def _bom_ir(
    components: list[dict[str, Any]],
    devices: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if devices is None:
        devices = {"d1": {"title": "RES", "attributes": {"Supplier Part": "C210"}}}
    return {
        "schema_version": "eprj3-doctor.ir/v1",
        "project": {"name": "v021-bom", "format": "folder"},
        "schematics": {"components": components, "pages": []},
        "pcb": {
            "components": [],
            "pads": [],
            "tracks": [],
            "silkscreens": [],
            "documents": [],
            "board_outlines": [],
        },
        "devices": devices,
        "nets": [],
        "parse_stats": {
            "documents_discovered": 1,
            "documents_parsed": 1,
            "records_recognized": len(components),
        },
    }


def _bom_comp(cid: str, designator: str, **identity: Any) -> dict[str, Any]:
    comp: dict[str, Any] = {
        "id": cid,
        "kind": "device",
        "designator": designator,
        "device_uuid": "d1",
        "footprint_uuid": "fp0603",
        "file": "sch/Schematic1/P1.esch2",
        "line": 1,
        "x_mm": 0.0,
        "y_mm": 0.0,
    }
    comp.update(identity)
    return comp


def _bom_rows(ir: dict[str, Any]) -> list[dict[str, Any]]:
    return run_rules(ir)["bom"]


def _row_for(rows: list[dict[str, Any]], designator: str) -> dict[str, Any]:
    matches = [row for row in rows if designator in row.get("designators", [])]
    if len(matches) != 1:
        raise AssertionError(f"{designator} should be in exactly one BOM row, got {matches}")
    return matches[0]


class BomGroupingRegressionTest(unittest.TestCase):
    def test_same_supplier_and_footprint_different_value_not_merged(self) -> None:
        ir = _bom_ir(
            [
                _bom_comp("c1", "R1", value="4.7kΩ", manufacturer_part="MPN-A"),
                _bom_comp("c2", "R2", value="10kΩ", manufacturer_part="MPN-A"),
            ]
        )
        rows = _bom_rows(ir)
        self.assertEqual(len(rows), 2)
        r1, r2 = _row_for(rows, "R1"), _row_for(rows, "R2")
        self.assertIsNot(r1, r2)
        self.assertEqual((r1["quantity"], r1["designators"], r1["value"]), (1, ["R1"], "4.7kΩ"))
        self.assertEqual((r2["quantity"], r2["designators"], r2["value"]), (1, ["R2"], "10kΩ"))
        self.assertEqual({r1["lcsc_part"], r2["lcsc_part"]}, {"C210"})

    def test_same_value_different_mpn_not_merged(self) -> None:
        ir = _bom_ir(
            [
                _bom_comp("c1", "R1", value="4.7kΩ", manufacturer_part="MPN-A"),
                _bom_comp("c2", "R2", value="4.7kΩ", manufacturer_part="MPN-B"),
            ]
        )
        rows = _bom_rows(ir)
        self.assertEqual(len(rows), 2)
        r1, r2 = _row_for(rows, "R1"), _row_for(rows, "R2")
        self.assertEqual((r1["quantity"], r1["manufacturer_part"]), (1, "MPN-A"))
        self.assertEqual((r2["quantity"], r2["manufacturer_part"]), (1, "MPN-B"))

    def test_electrically_equivalent_resistance_representations_group(self) -> None:
        ir = _bom_ir(
            [
                _bom_comp("c1", "R1", value="4.7kΩ", manufacturer_part="MPN-A"),
                _bom_comp("c2", "R2", value="4K7", manufacturer_part="MPN-A"),
                _bom_comp("c3", "R3", value="4700Ω", manufacturer_part="MPN-A"),
            ]
        )
        rows = _bom_rows(ir)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["quantity"], 3)
        self.assertEqual(rows[0]["designators"], ["R1", "R2", "R3"])
        self.assertEqual(rows[0]["manufacturer_part"], "MPN-A")
        self.assertEqual(rows[0]["lcsc_part"], "C210")

    def test_dimension_and_uninterpretable_text_are_not_mixed(self) -> None:
        ir = _bom_ir(
            [
                _bom_comp("c1", "R1", value="100nF", manufacturer_part="MPN-A"),
                _bom_comp("c2", "R2", value="0.1uF", manufacturer_part="MPN-A"),
                _bom_comp("c3", "R3", value="100n", manufacturer_part="MPN-A"),
                _bom_comp("c4", "R4", value="RED", manufacturer_part="MPN-A"),
                _bom_comp("c5", "R5", value="BLUE", manufacturer_part="MPN-A"),
            ]
        )
        rows = _bom_rows(ir)
        cap = _row_for(rows, "R1")
        self.assertEqual(set(cap["designators"]), {"R1", "R2"})
        self.assertEqual(cap["quantity"], 2)
        self.assertEqual(_row_for(rows, "R3")["quantity"], 1)
        self.assertEqual(_row_for(rows, "R4")["designators"], ["R4"])
        self.assertEqual(_row_for(rows, "R5")["designators"], ["R5"])
        self.assertIsNot(_row_for(rows, "R3"), cap)
        self.assertEqual(len(rows), 4)

    def test_missing_and_empty_values_use_stable_distinct_keys(self) -> None:
        ir = _bom_ir(
            [
                _bom_comp("c1", "R1", value="4.7kΩ", manufacturer_part="MPN-A"),
                _bom_comp("c2", "R2", manufacturer_part="MPN-A"),
                _bom_comp("c3", "R3", value="", manufacturer_part="MPN-A"),
                _bom_comp("c4", "R4", value="   ", manufacturer_part="MPN-A"),
                _bom_comp("c5", "R5", value="None", manufacturer_part="MPN-A"),
                _bom_comp("c6", "R6", value="RED", manufacturer_part="MPN-A"),
            ]
        )
        first = _bom_rows(ir)
        second = _bom_rows(copy.deepcopy(ir))
        self.assertEqual(first, second)
        self.assertEqual(len(first), 5)
        self.assertEqual(_row_for(first, "R1")["designators"], ["R1"])
        missing = _row_for(first, "R2")
        self.assertEqual(missing["designators"], ["R2"])
        self.assertEqual(missing["quantity"], 1)
        explicit_empty = _row_for(first, "R3")
        self.assertEqual(set(explicit_empty["designators"]), {"R3", "R4"})
        self.assertEqual(explicit_empty["quantity"], 2)
        self.assertIsNot(missing, explicit_empty)
        # 文本 "None"/"RED" 不得与缺失/清空哨兵碰撞。
        self.assertEqual(_row_for(first, "R5")["designators"], ["R5"])
        self.assertEqual(_row_for(first, "R6")["designators"], ["R6"])
        self.assertNotEqual(missing, _row_for(first, "R5"))
        self.assertNotEqual(explicit_empty, _row_for(first, "R5"))

    def test_missing_and_empty_mpn_are_distinct_and_do_not_mix_variants(self) -> None:
        ir = _bom_ir(
            [
                _bom_comp("c1", "R1", value="4.7kΩ", manufacturer_part="MPN-A"),
                _bom_comp("c2", "R2", value="4.7kΩ"),
                _bom_comp("c3", "R3", value="4.7kΩ", manufacturer_part=""),
                _bom_comp("c4", "R4", value="10kΩ"),
                _bom_comp("c5", "R5", value="4.7kΩ", manufacturer_part="None"),
            ]
        )
        rows = _bom_rows(ir)
        self.assertEqual(len(rows), 5)
        self.assertEqual(_row_for(rows, "R1")["designators"], ["R1"])
        missing_mpn = _row_for(rows, "R2")
        self.assertEqual(missing_mpn["designators"], ["R2"])
        self.assertEqual(missing_mpn["quantity"], 1)
        self.assertIsNone(missing_mpn["manufacturer_part"])
        empty_mpn = _row_for(rows, "R3")
        self.assertEqual(empty_mpn["designators"], ["R3"])
        self.assertEqual(empty_mpn["quantity"], 1)
        self.assertIsNone(empty_mpn["manufacturer_part"])
        self.assertIsNot(missing_mpn, empty_mpn)
        self.assertEqual(_row_for(rows, "R4")["designators"], ["R4"])
        self.assertEqual(_row_for(rows, "R5")["designators"], ["R5"])
        self.assertEqual(_row_for(rows, "R5")["manufacturer_part"], "None")

    def test_bom_keys_follow_resolve_component_identity_explicit_empty_override(self) -> None:
        devices = {
            "d1": {
                "title": "RES",
                "attributes": {
                    "Supplier Part": "C210",
                    "Value": "4.7kΩ",
                    "Manufacturer Part": "MPN-LIB",
                },
            }
        }
        ir = _bom_ir(
            [
                _bom_comp("c1", "R1"),
                _bom_comp("c2", "R2", value=""),
                _bom_comp("c3", "R3", manufacturer_part=""),
                _bom_comp("c4", "R4"),
            ],
            devices=devices,
        )
        report = run_rules(ir)
        rows = report["bom"]
        self.assertEqual(len(rows), 3)
        inherited = _row_for(rows, "R1")
        self.assertEqual(set(inherited["designators"]), {"R1", "R4"})
        self.assertEqual(inherited["quantity"], 2)
        self.assertEqual((inherited["value"], inherited["manufacturer_part"]), ("4.7kΩ", "MPN-LIB"))
        cleared_value = _row_for(rows, "R2")
        self.assertEqual(cleared_value["designators"], ["R2"])
        self.assertEqual(cleared_value["manufacturer_part"], "MPN-LIB")
        self.assertEqual(cleared_value["lcsc_part"], "C210")
        self.assertEqual(cleared_value["value"], "")
        cleared_mpn = _row_for(rows, "R3")
        self.assertEqual(cleared_mpn["designators"], ["R3"])
        self.assertEqual(cleared_mpn["value"], "4.7kΩ")
        self.assertIsNone(cleared_mpn["manufacturer_part"])
        self.assertEqual(cleared_mpn["lcsc_part"], "C210")
        self.assertEqual(_hits(report, "bom_and_lcsc_part"), [])


# ---------------------------------------------------------------------------
# physical PCB document scope
# ---------------------------------------------------------------------------


def _doc(uuid: str, board: str | None, title: str) -> dict[str, Any]:
    return {"uuid": uuid, "board_uuid": board, "title": title, "file": f"pcb/{title}.epcb2"}


def _track(
    tid: str,
    net: str,
    board: str | None,
    pcb_uuid: str | None,
    *,
    x: float = 0.0,
    y: float = 0.0,
) -> dict[str, Any]:
    return {
        "id": tid,
        "type": "LINE",
        "net_name": net,
        "layer_id": 1,
        "board_uuid": board,
        "pcb_uuid": pcb_uuid,
        "file": f"pcb/{pcb_uuid or board}.epcb2",
        "line": 10,
        "start_x_mm": x,
        "start_y_mm": y,
        "end_x_mm": x + 5.0,
        "end_y_mm": y,
        "width_mm": 0.2,
    }


def _pad(
    pid: str,
    board: str | None,
    pcb_uuid: str | None,
    net: str,
    x: float,
    y: float,
    *,
    source: str = "footprint_instance",
    width: float = 1.0,
) -> dict[str, Any]:
    return {
        "id": pid,
        "board_uuid": board,
        "pcb_uuid": pcb_uuid,
        "net_name": net,
        "source": source,
        "width_mm": width,
        "height_mm": width,
        "hole_width_mm": 0.0,
        "hole_height_mm": 0.0,
        "layer_id": 1,
        "plated": True,
        "pad_type": "NORMAL",
        "num": "1",
        "component_designator": "TP1" if source == "standalone" else "U1",
        "center_x_mm": x,
        "center_y_mm": y,
        "center_x_mil": x / 0.0254,
        "center_y_mil": y / 0.0254,
        "file": f"pcb/{pcb_uuid or board}.epcb2",
        "line": 20,
    }


def _silk(
    sid: str,
    board: str | None,
    pcb_uuid: str | None,
    bounds: tuple[float, float, float, float],
    *,
    text: str | None = None,
) -> dict[str, Any]:
    x1, y1, x2, y2 = bounds
    return {
        "id": sid,
        "text": text or sid,
        "layer_id": 3,
        "board_uuid": board,
        "pcb_uuid": pcb_uuid,
        "min_x_mm": x1,
        "min_y_mm": y1,
        "max_x_mm": x2,
        "max_y_mm": y2,
        "x_mm": x1,
        "y_mm": y1,
        "x_mil": x1 / 0.0254,
        "y_mil": y1 / 0.0254,
        "file": f"pcb/{pcb_uuid or board}.epcb2",
        "line": 30,
    }


def _outline(
    board: str | None,
    pcb_uuid: str | None,
    bounds: tuple[float, float, float, float],
    *,
    title: str | None = None,
) -> dict[str, Any]:
    x1, y1, x2, y2 = bounds
    outline: dict[str, Any] = {
        "board_uuid": board,
        "min_x_mm": x1,
        "min_y_mm": y1,
        "max_x_mm": x2,
        "max_y_mm": y2,
        "file": f"pcb/{pcb_uuid or board}.epcb2",
        "line": 40,
    }
    if pcb_uuid is not None:
        outline["pcb_uuid"] = pcb_uuid
    if title is not None:
        outline["pcb"] = title
    return outline


def _pcb_ir(
    *,
    documents: list[dict[str, Any]] | None = None,
    tracks: list[dict[str, Any]] | None = None,
    pads: list[dict[str, Any]] | None = None,
    silkscreens: list[dict[str, Any]] | None = None,
    outlines: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": "eprj3-doctor.ir/v1",
        "project": {"name": "v021-pcb-scope", "format": "folder"},
        "schematics": {"components": [], "pages": []},
        "devices": {},
        "footprints": {},
        "nets": [],
        "pcb": {
            "components": [],
            "pads": list(pads or []),
            "tracks": list(tracks or []),
            "silkscreens": list(silkscreens or []),
            "documents": list(documents or []),
            "board_outlines": list(outlines or []),
        },
        "parse_stats": {
            "documents_discovered": len(documents or []),
            "documents_parsed": len(documents or []),
            "records_recognized": 1,
        },
    }


def _hits(report: dict[str, Any], rule_key: str) -> list[dict[str, Any]]:
    return [f for f in report["findings"] if f["rule_key"] == rule_key]


class PhysicalPcbDocumentScopeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load_rules_config()
        self.cfg["rules"]["testpoint_coverage"]["enabled"] = True

    def test_same_board_two_docs_coincident_tracks_are_isolated(self) -> None:
        docs = [_doc("docA", "b-shared", "PCB-A"), _doc("docB", "b-shared", "PCB-B")]
        line_a = _track("line_a", "VCC", "b-shared", "docA")
        line_b = _track("line_b", "GND", "b-shared", "docB")
        ir = _pcb_ir(documents=docs, tracks=[line_a, line_b])
        report = run_rules(ir, self.cfg)
        self.assertEqual(_hits(report, "clearance"), [])
        cov = build_coverage(ir, self.cfg, report)
        self.assertEqual(cov["rules"]["clearance"]["status"], "executed")
        self.assertEqual(cov["rules"]["clearance"]["objects_checked"], 2)
        self.assertEqual(cov["rules"]["clearance"]["rule_id"], "E006")

        # 正对照：同一物理文档内的重合异网 LINE 仍必须命中 E006。
        line_a2 = _track("line_a2", "GND", "b-shared", "docA")
        same_doc = _pcb_ir(documents=docs, tracks=[line_a, line_a2])
        hits = _hits(run_rules(same_doc, self.cfg), "clearance")
        self.assertEqual(len(hits), 1)
        self.assertEqual(set(hits[0]["extra"]["pair_ids"]), {"line_a", "line_a2"})
        self.assertEqual(hits[0]["rule_id"], "E006")

    def test_different_boards_and_legacy_fallback_remain_isolated(self) -> None:
        docs = [_doc("docA", "board-A", "PCB-A"), _doc("docB", "board-B", "PCB-B")]
        lines = [
            _track("a", "VCC", "board-A", "docA"),
            _track("b", "GND", "board-B", "docB"),
        ]
        self.assertEqual(_hits(run_rules(_pcb_ir(documents=docs, tracks=lines), self.cfg), "clearance"), [])

        # 旧合成 IR 无 pcb_uuid：不同 board 仍隔离，同 board 仍按旧语义同域比较。
        legacy_a = _track("legacy_a", "VCC", "legacy-board-A", None)
        legacy_b = _track("legacy_b", "GND", "legacy-board-B", None)
        self.assertEqual(
            _hits(run_rules(_pcb_ir(tracks=[legacy_a, legacy_b]), self.cfg), "clearance"), []
        )
        legacy_same = _track("legacy_same", "GND", "legacy-board-A", None)
        legacy_hits = _hits(run_rules(_pcb_ir(tracks=[legacy_a, legacy_same]), self.cfg), "clearance")
        self.assertEqual(len(legacy_hits), 1)
        self.assertEqual(set(legacy_hits[0]["extra"]["pair_ids"]), {"legacy_a", "legacy_same"})

        # board UUID 与另一文档的 pcb UUID 即使字面相同，也属于不同作用域命名空间。
        colliding_real = _track("colliding_real", "VCC", "real-board", "same-id")
        colliding_legacy = _track("colliding_legacy", "GND", "same-id", None)
        self.assertEqual(
            _hits(run_rules(_pcb_ir(tracks=[colliding_real, colliding_legacy]), self.cfg), "clearance"),
            [],
        )

    def test_same_board_missing_outline_not_masked_by_other_document(self) -> None:
        docs = [_doc("docA", "b-shared", "PCB-A"), _doc("docB", "b-shared", "PCB-B")]
        outline_a = _outline("b-shared", "docA", (0.0, 0.0, 10.0, 10.0))
        ir = _pcb_ir(documents=docs, outlines=[outline_a])
        report = run_rules(ir, self.cfg)
        hits = _hits(report, "board_outline_missing")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["rule_id"], "W003")
        self.assertEqual(hits[0]["extra"]["pcb_uuid"], "docB")
        self.assertEqual(hits[0]["extra"]["board_uuid"], "b-shared")
        cov = build_coverage(ir, self.cfg, report)
        self.assertEqual(cov["rules"]["board_outline_missing"]["status"], "executed")
        self.assertEqual(cov["rules"]["board_outline_missing"]["objects_checked"], 2)
        self.assertEqual(cov["rules"]["board_outline_missing"]["rule_id"], "W003")

        # 反向同样不掩盖 A。
        outline_b = _outline("b-shared", "docB", (100.0, 100.0, 110.0, 110.0))
        reverse = _hits(
            run_rules(_pcb_ir(documents=docs, outlines=[outline_b]), self.cfg),
            "board_outline_missing",
        )
        self.assertEqual([f["extra"]["pcb_uuid"] for f in reverse], ["docA"])

        # 没带 pcb_uuid 的旧 outline 有自身标题，也不能按同 board 同时满足两份结构化文档。
        legacy_titled = _outline("b-shared", None, (0.0, 0.0, 10.0, 10.0), title="PCB-A")
        legacy_hits = _hits(
            run_rules(_pcb_ir(documents=docs, outlines=[legacy_titled]), self.cfg),
            "board_outline_missing",
        )
        self.assertEqual([f["extra"]["pcb_uuid"] for f in legacy_hits], ["docB"])

    def test_different_boards_outline_isolation_preserved(self) -> None:
        docs = [_doc("docA", "board-A", "PCB-A"), _doc("docB", "board-B", "PCB-B")]
        outline_a = _outline("board-A", "docA", (0.0, 0.0, 10.0, 10.0))
        hits = _hits(
            run_rules(_pcb_ir(documents=docs, outlines=[outline_a]), self.cfg),
            "board_outline_missing",
        )
        self.assertEqual([f["extra"]["pcb_uuid"] for f in hits], ["docB"])

    def test_silkscreen_compares_only_with_its_own_document_pads_and_outline(self) -> None:
        docs = [_doc("docA", "b-shared", "PCB-A"), _doc("docB", "b-shared", "PCB-B")]
        outline_a = _outline("b-shared", "docA", (0.0, 0.0, 10.0, 10.0))
        outline_b = _outline("b-shared", "docB", (100.0, 100.0, 110.0, 110.0))
        silk_a = _silk("silk_a", "b-shared", "docA", (2.0, 2.0, 4.0, 4.0))
        silk_b = _silk("silk_b", "b-shared", "docB", (102.0, 102.0, 104.0, 104.0))
        # 焊盘故意放在另一文档丝印的坐标上：跨文档不得互报 silk_on_pad。
        pad_a = _pad("pad_a", "b-shared", "docA", "GND", 103.0, 103.0, width=2.0)
        pad_b = _pad("pad_b", "b-shared", "docB", "GND", 3.0, 3.0, width=2.0)
        ir = _pcb_ir(
            documents=docs,
            pads=[pad_a, pad_b],
            silkscreens=[silk_a, silk_b],
            outlines=[outline_a, outline_b],
        )
        report = run_rules(ir, self.cfg)
        self.assertEqual(_hits(report, "silkscreen_clearance"), [])
        cov = build_coverage(ir, self.cfg, report)
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["status"], "executed")
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["objects_checked"], 2)
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["rule_id"], "W001")

        # A 有框、B 缺框：B 丝印不得拿 A 的框判出界。
        only_a = _pcb_ir(
            documents=docs,
            pads=[pad_a, pad_b],
            silkscreens=[silk_a, silk_b],
            outlines=[outline_a],
        )
        self.assertEqual(_hits(run_rules(only_a, self.cfg), "silkscreen_clearance"), [])

        # B 自己的丝印超出 B 自己的框时仍按本文档报 W001。
        out_b = _silk("out_b", "b-shared", "docB", (200.0, 200.0, 201.0, 201.0))
        bad = _pcb_ir(
            documents=docs,
            pads=[pad_a, pad_b],
            silkscreens=[silk_a, silk_b, out_b],
            outlines=[outline_a, outline_b],
        )
        hits = _hits(run_rules(bad, self.cfg), "silkscreen_clearance")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["rule_id"], "W001")
        self.assertEqual(hits[0]["extra"]["issue"], "silk_out_of_board")
        self.assertEqual(hits[0]["extra"]["silk_text"], "out_b")
        self.assertEqual(hits[0]["location"]["file"], "pcb/docB.epcb2")

    def test_testpoint_coverage_aggregates_per_physical_document(self) -> None:
        docs = [_doc("docA", "b-shared", "PCB-A"), _doc("docB", "b-shared", "PCB-B")]
        pads = [
            _pad("a_regular", "b-shared", "docA", "GND", 1.0, 1.0),
            _pad("a_tp", "b-shared", "docA", "GND", 2.0, 2.0, source="standalone"),
            _pad("b_regular", "b-shared", "docB", "GND", 1.0, 1.0),
        ]
        ir = _pcb_ir(documents=docs, pads=pads)
        report = run_rules(ir, self.cfg)
        hits = _hits(report, "testpoint_coverage")
        self.assertEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual(hit["rule_id"], "W005")
        self.assertEqual(hit["extra"]["pcb_uuid"], "docB")
        self.assertEqual(hit["extra"]["board_uuid"], "b-shared")
        self.assertEqual(hit["extra"]["pad_count"], 1)
        self.assertEqual(hit["extra"]["scope"], "docB")
        cov = build_coverage(ir, self.cfg, report)
        self.assertEqual(cov["rules"]["testpoint_coverage"]["status"], "executed")
        self.assertEqual(cov["rules"]["testpoint_coverage"]["objects_checked"], 2)
        self.assertEqual(cov["rules"]["testpoint_coverage"]["rule_id"], "W005")

        # 不同 board 仍隔离，且 W005 同样按各自文档给出建议。
        docs_b = [_doc("docA", "board-A", "PCB-A"), _doc("docB", "board-B", "PCB-B")]
        pads_b = [
            _pad("a_tp", "board-A", "docA", "GND", 2.0, 2.0, source="standalone"),
            _pad("b_regular", "board-B", "docB", "GND", 1.0, 1.0),
        ]
        other_ir = _pcb_ir(documents=docs_b, pads=pads_b)
        other_hits = _hits(run_rules(other_ir, self.cfg), "testpoint_coverage")
        self.assertEqual([f["extra"]["pcb_uuid"] for f in other_hits], ["docB"])
        self.assertEqual(
            build_coverage(other_ir, self.cfg, run_rules(other_ir, self.cfg))["rules"][
                "testpoint_coverage"
            ]["objects_checked"],
            2,
        )


# ---------------------------------------------------------------------------
# immutable built-in rule IDs
# ---------------------------------------------------------------------------


def _id_test_ir() -> dict[str, Any]:
    # W001 silk-over-pad + W003 missing outline，均实际产生 finding。
    doc = _doc("doc1", "b1", "PCB1")
    silk = _silk("s_silk", "b1", "doc1", (0.0, 0.0, 2.0, 2.0))
    pad = _pad("p_pad", "b1", "doc1", "GND", 1.0, 1.0, width=1.0)
    return _pcb_ir(documents=[doc], pads=[pad], silkscreens=[silk])


class RuleIdCanonicalizationTest(unittest.TestCase):
    def test_default_mapping_is_complete_unique_and_matches_registry(self) -> None:
        default = DEFAULT_RULES_CONFIG["rules"]
        ids = [rc["id"] for rc in default.values()]
        self.assertEqual(len(ids), 13)
        self.assertEqual(len(set(ids)), 13)
        self.assertEqual(list(default), list(CANONICAL_RULE_IDS))
        self.assertEqual({key: rc["id"] for key, rc in default.items()}, CANONICAL_RULE_IDS)

    def test_configured_id_spoof_cannot_rename_or_impersonate(self) -> None:
        ir = _id_test_ir()
        cfg = load_rules_config()
        cfg["rules"]["silkscreen_clearance"]["id"] = "BENIGN-ID"
        cfg["rules"]["board_outline_missing"]["id"] = "W001"
        # 输入配置保留用户值，但引擎不把它当授权身份。
        self.assertEqual(cfg["rules"]["silkscreen_clearance"]["id"], "BENIGN-ID")
        report = run_rules(ir, cfg)
        self.assertNotIn("BENIGN-ID", {f["rule_id"] for f in report["findings"]})
        w001 = [f for f in report["findings"] if f["rule_id"] == "W001"]
        self.assertTrue(w001)
        self.assertTrue(all(f["rule_key"] == "silkscreen_clearance" for f in w001))
        outline = [f for f in report["findings"] if f["rule_key"] == "board_outline_missing"]
        self.assertTrue(outline)
        self.assertTrue(all(f["rule_id"] == "W003" for f in outline))

        cov = build_coverage(ir, cfg, report)
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["rule_id"], "W001")
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["status"], "executed")
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["objects_checked"], 1)
        self.assertEqual(cov["rules"]["board_outline_missing"]["rule_id"], "W003")
        self.assertEqual(cov["rules"]["board_outline_missing"]["status"], "executed")
        self.assertEqual(cov["rules"]["board_outline_missing"]["objects_checked"], 1)
        coverage_ids = [entry["rule_id"] for entry in cov["rules"].values()]
        self.assertEqual(coverage_ids, list(CANONICAL_RULE_IDS.values()))
        self.assertEqual(len(coverage_ids), len(set(coverage_ids)))

    def test_partial_or_reordered_config_keeps_all_builtin_ids_and_coverage(self) -> None:
        ir = _id_test_ir()
        partial = {"rules": {"board_outline_missing": {"id": "W001"}}}
        partial_report = run_rules(ir, partial)
        self.assertEqual(
            {f["rule_id"] for f in partial_report["findings"] if f["rule_key"] == "silkscreen_clearance"},
            {"W001"},
        )
        self.assertEqual(
            {f["rule_id"] for f in partial_report["findings"] if f["rule_key"] == "board_outline_missing"},
            {"W003"},
        )
        partial_cov = build_coverage(ir, partial, partial_report)
        self.assertEqual(list(partial_cov["rules"]), list(CANONICAL_RULE_IDS))
        self.assertEqual(
            [entry["rule_id"] for entry in partial_cov["rules"].values()],
            list(CANONICAL_RULE_IDS.values()),
        )
        self.assertEqual(partial_cov["rules"]["clearance"]["rule_id"], "E006")
        self.assertEqual(partial_cov["rules"]["testpoint_coverage"]["rule_id"], "W005")
        self.assertEqual(partial_cov["rules"]["testpoint_coverage"]["status"], "disabled")

        full = load_rules_config()
        full["rules"] = dict(reversed(list(full["rules"].items())))
        for key, rc in full["rules"].items():
            rc["id"] = f"spoof-{key}"
        report = run_rules(ir, full)
        cov = build_coverage(ir, full, report)
        self.assertEqual(list(cov["rules"]), list(CANONICAL_RULE_IDS))
        self.assertEqual(
            [entry["rule_id"] for entry in cov["rules"].values()],
            list(CANONICAL_RULE_IDS.values()),
        )
        self.assertTrue(_hits(report, "silkscreen_clearance"))
        self.assertTrue(_hits(report, "board_outline_missing"))

    def test_unimplemented_extra_rule_cannot_claim_builtin_id_in_coverage(self) -> None:
        ir = _id_test_ir()
        cfg = load_rules_config()
        cfg["rules"]["my_custom_rule"] = {"id": "W001", "enabled": True, "severity": "warning"}
        report = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, report)
        self.assertEqual(len(cov["rules"]), len(CANONICAL_RULE_IDS) + 1)
        extra = cov["rules"]["my_custom_rule"]
        self.assertEqual(extra["rule_id"], "UNIMPLEMENTED:my_custom_rule")
        self.assertEqual(extra["status"], "na")
        self.assertEqual(extra["objects_checked"], 0)
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["rule_id"], "W001")
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["status"], "executed")
        all_ids = [entry["rule_id"] for entry in cov["rules"].values()]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        self.assertNotIn("my_custom_rule", report["summary"]["by_rule"])

    def test_legal_overrides_still_apply_while_ids_stay_canonical(self) -> None:
        ir = _id_test_ir()
        cfg = load_rules_config()
        silkscreen = cfg["rules"]["silkscreen_clearance"]
        silkscreen.update(
            {
                "id": "MY-SILK",
                "name": "自定义丝印规则",
                "severity": "info",
                "enabled": True,
                "pad_margin_mm": 0.05,
            }
        )
        report = run_rules(ir, cfg)
        hits = _hits(report, "silkscreen_clearance")
        self.assertTrue(hits)
        for hit in hits:
            self.assertEqual(hit["rule_id"], "W001")
            self.assertEqual(hit["rule_name"], "自定义丝印规则")
            self.assertEqual(hit["severity"], "info")
        cov = build_coverage(ir, cfg, report)
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["rule_id"], "W001")
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["status"], "executed")
        self.assertNotIn("silkscreen_clearance", cov["effective_config"]["disabled_rules"])

        disabled = load_rules_config()
        disabled["rules"]["silkscreen_clearance"].update({"id": "MY-SILK", "enabled": False})
        disabled_report = run_rules(ir, disabled)
        self.assertEqual(_hits(disabled_report, "silkscreen_clearance"), [])
        disabled_cov = build_coverage(ir, disabled, disabled_report)
        self.assertEqual(disabled_cov["rules"]["silkscreen_clearance"]["rule_id"], "W001")
        self.assertEqual(disabled_cov["rules"]["silkscreen_clearance"]["status"], "disabled")
        self.assertIn("silkscreen_clearance", disabled_cov["effective_config"]["disabled_rules"])


if __name__ == "__main__":
    unittest.main()
