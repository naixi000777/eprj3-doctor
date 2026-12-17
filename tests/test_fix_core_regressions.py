"""核心正确性 / fail-closed 回归（FIX-01/02/03/11/12/13/28/30/31/32 + FIX-08 后端）。"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.cli import main as cli_main
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.impact import analyze_impact
from eprj3_doctor.log_parser import parse_log_line, parse_log_text
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import (
    _check_board_outline_missing,
    _check_clearance,
    _check_sch_pcb_consistency,
    _check_silkscreen_clearance,
    _check_testpoint_coverage,
    run_rules,
)
from eprj3_doctor.rules_config import load_rules_config

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "tests" / "fixtures"
GOOD = FIXTURES / "good-board" / "project"
MULTIBOARD = FIXTURES / "multiboard-scope" / "project"
NC_MINIMAL = FIXTURES / "nc-minimal" / "project"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"


def _append_records(path: Path, records: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n".join(records) + "\n", encoding="utf-8")


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli_main(args)
    return rc, out.getvalue(), err.getvalue()


def _coverage(ir: dict, cfg: dict | None = None) -> tuple[dict, dict, dict]:
    cfg = cfg if cfg is not None else load_rules_config()
    rep = run_rules(ir, cfg)
    return cfg, rep, build_coverage(ir, cfg, rep)


class Fix01TombstoneTest(unittest.TestCase):
    def test_both_official_tombstones_delete_and_update_winner(self) -> None:
        prefix = [
            '{"type":"DOCHEAD"}||{"docType":"SCH_PAGE","uuid":"p1","client":"c1"}|',
            '{"type":"ATTR","id":"a1","ticket":1}||{"parentId":"c1","key":"Designator","value":"R1"}|',
        ]
        for tombstone in (
            '{"type":"ATTR","id":"a1","ticket":7}|||',
            '{"type":"ATTR","id":"a1","ticket":7}||',
        ):
            with self.subTest(tombstone=tombstone):
                rec = parse_log_line(tombstone, index=2, file_line=3)
                self.assertIsNotNone(rec)
                self.assertIsNone(rec.parse_error)
                self.assertTrue(rec.is_deleted)
                sections = parse_log_text("\n".join([*prefix, tombstone]))
                sec = sections[0]
                self.assertEqual(sec.active_atoms("ATTR"), [])
                atom = next(a for a in sec.atoms if a.id == "a1")
                self.assertTrue(atom.deleted)
                self.assertEqual(atom.winner.ticket, 7)
                self.assertTrue(all(r.parse_error is None for r in sec.records))

    def test_good_board_has_zero_tombstone_parse_errors_and_is_full(self) -> None:
        ir = parse_eprj3_project(GOOD).to_dict()
        stats = ir["parse_stats"]
        self.assertEqual(stats["head_parse_error_records"], 0)
        self.assertEqual(stats["payload_parse_error_records"], 0)
        self.assertEqual(stats["malformed_record_lines"], 0)
        self.assertEqual(stats["parse_error_records"], 0)
        self.assertEqual(stats["records_recognized"], stats["records_encountered"])
        self.assertGreater(stats["deleted_records"], 0)
        self.assertEqual(ir["parse_warnings"], [])
        _, rep, cov = _coverage(ir, load_rules_config(profile="jlcpcb-precision"))
        self.assertEqual(cov["coverage_status"], "FULL")
        self.assertEqual(rep["summary"]["error"], 0)


class Fix02BadCandidateTest(unittest.TestCase):
    def test_higher_ticket_bad_payload_does_not_override_valid_atom(self) -> None:
        raw = "\n".join(
            [
                '{"type":"DOCHEAD"}||{"docType":"SCH_PAGE","uuid":"p1","client":"c1"}|',
                '{"type":"ATTR","id":"a1","ticket":1}||{"parentId":"c1","key":"Designator","value":"R1"}|',
                '{"type":"ATTR","id":"a1","ticket":99}||{"key":"Designator","value":"R1"',
            ]
        )
        sec = parse_log_text(raw)[0]
        self.assertEqual([(a.id, a.data["value"]) for a in sec.active_atoms("ATTR")], [("a1", "R1")])
        atom = next(a for a in sec.atoms if a.id == "a1")
        self.assertFalse(atom.quarantined)
        self.assertEqual(atom.winner.ticket, 1)
        self.assertEqual(len(atom.rejected_records), 1)
        self.assertEqual(atom.rejected_records[0].ticket, 99)

    def test_only_bad_candidate_is_quarantined_and_later_valid_lower_ticket_recovers(self) -> None:
        docs = '{"type":"DOCHEAD"}||{"docType":"SCH_PAGE","uuid":"p1","client":"c1"}|'
        bad = '{"type":"ATTR","id":"a1","ticket":99}||{"key":"Designator"'
        sec = parse_log_text("\n".join([docs, bad]))[0]
        self.assertEqual(sec.active_atoms("ATTR"), [])
        atom = next(a for a in sec.atoms if a.id == "a1")
        self.assertTrue(atom.quarantined)
        self.assertIsNone(atom.data)

        good_lower = '{"type":"ATTR","id":"a1","ticket":1}||{"parentId":"c1","key":"Designator","value":"R1"}|'
        sec2 = parse_log_text("\n".join([docs, bad, good_lower]))[0]
        atom2 = next(a for a in sec2.atoms if a.id == "a1")
        self.assertFalse(atom2.quarantined)
        self.assertEqual(atom2.winner.ticket, 1)
        self.assertEqual([a.data["value"] for a in sec2.active_atoms("ATTR")], ["R1"])

    def test_project_bad_attr_preserves_R1_and_degrades_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD, proj)
            p1 = proj / "sch" / "Schematic1" / "P1.esch2"
            bad = (
                '{"type":"ATTR","ticket":999999,"id":"50832a3e74969164"}||'
                '{"x":335,"y":-545,"value":"R1","key":"Designator"'
            )
            _append_records(p1, [bad])
            ir = parse_eprj3_project(proj).to_dict()
            r1 = [c for c in ir["schematics"]["components"] if c.get("designator") == "R1"]
            self.assertEqual(len(r1), 1)
            _, rep, cov = _coverage(ir)
            e002 = [f for f in rep["findings"] if f["rule_id"] == "E002"]
            self.assertFalse(any((f.get("location") or {}).get("designator") == "R1" for f in e002))
            self.assertFalse(rep["summary"]["passed"])
            self.assertNotEqual(cov["coverage_status"], "FULL")
            self.assertGreater(cov["payload_parse_error_records"], 0)
            skipped = [s for s in cov["skipped_objects"] if s.get("reason") == "payload_parse_error"]
            self.assertEqual(len(skipped), 1)
            self.assertEqual(skipped[0]["file"], "sch/Schematic1/P1.esch2")
            self.assertGreater(skipped[0]["line"], 0)
            parse_findings = [f for f in rep["findings"] if f["rule_key"] == "parse_integrity"]
            self.assertEqual(len(parse_findings), 1)
            self.assertTrue(parse_findings[0]["location"]["file"].endswith("P1.esch2"))


class Fix03ParseErrorsFailClosedTest(unittest.TestCase):
    def test_error_classification(self) -> None:
        payload_bad = parse_log_line('{"type":"ATTR","id":"x","ticket":2}||{"key":"x"', 0, 1)
        self.assertTrue(payload_bad.payload_error)
        self.assertIsNone(payload_bad.head_error)
        self.assertEqual(payload_bad.type, "ATTR")
        head_bad = parse_log_line('{not-json}||{}|', 1, 2)
        self.assertTrue(head_bad.head_error)
        self.assertEqual(head_bad.type, "")
        malformed = parse_log_line('{"type":"ATTR","id":"x","ticket":1}', 2, 3)
        self.assertTrue(malformed.malformed_error)
        self.assertTrue(malformed.parse_error)
        missing_type = parse_log_line('{"id":"x","ticket":1}||{}|', 3, 4)
        self.assertTrue(missing_type.malformed_error)

    def test_truncated_record_partial_and_cli_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD, proj)
            p1 = proj / "sch" / "Schematic1" / "P1.esch2"
            before = parse_eprj3_project(proj).to_dict()["parse_stats"]
            _append_records(p1, ['{"type":"ATTR","id":"broken","ticket":999}||{"key":"Value"'])
            ir = parse_eprj3_project(proj).to_dict()
            stats = ir["parse_stats"]
            self.assertEqual(stats["payload_parse_error_records"], 1)
            self.assertEqual(stats["malformed_record_lines"], 0)
            self.assertEqual(stats["parse_error_records"], 1)
            self.assertEqual(stats["records_recognized"], before["records_recognized"])
            self.assertEqual(stats["records_encountered"], before["records_encountered"] + 1)
            self.assertEqual(len(ir["parse_warnings"]), 1)
            self.assertIn("payload_parse_error", {s["reason"] for s in stats["skipped_objects"]})
            _, rep, cov = _coverage(ir)
            self.assertEqual(cov["coverage_status"], "PARTIAL")
            self.assertFalse(rep["summary"]["passed"])
            self.assertGreaterEqual(rep["summary"]["error"], 1)
            self.assertEqual(rep["summary"]["by_rule"].get("parse_integrity"), 1)
            rc, out, err = _run_cli(["check", str(proj), "--format", "json", "--no-color"])
            self.assertNotEqual(rc, 0)
            payload = json.loads(out)
            self.assertFalse(payload["summary"]["passed"])
            self.assertEqual(payload["coverage"]["coverage_status"], "PARTIAL")
            self.assertEqual(payload["coverage"]["parse_error_records"], 1)


class Fix11ProcurementIdentityTest(unittest.TestCase):
    def test_explicit_empty_supplier_wins_for_w002_and_bom(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD, proj)
            p1 = proj / "sch" / "Schematic1" / "P1.esch2"
            clear = (
                '{"type":"ATTR","ticket":999999,"id":"fix11_empty_supplier"}||'
                '{"value":"","key":"Supplier Part","parentId":"eb1ae846ee83c62c"}|'
            )
            _append_records(p1, [clear])
            ir = parse_eprj3_project(proj).to_dict()
            r1 = next(c for c in ir["schematics"]["components"] if c.get("designator") == "R1")
            self.assertEqual(r1["supplier_part"], "")
            _, rep, _ = _coverage(ir)
            w002 = [f for f in rep["findings"] if f["rule_id"] == "W002"]
            self.assertEqual([f["location"]["designator"] for f in w002], ["R1"])
            extra = w002[0]["extra"]
            self.assertEqual(extra["supplier_part"], "")
            self.assertEqual(extra["supplier_part_source"], "instance_attr_explicit_empty")
            self.assertTrue(extra["identity_cleared"]["supplier_part"])
            # MIT 派生板 R1 的采购身份仅来自实例 ATTR；清空后没有更低的库来源可冲突。
            self.assertEqual(extra["identity_conflicts"], [])
            r1_groups = [g for g in rep["bom"] if "R1" in g.get("designators", [])]
            self.assertEqual(len(r1_groups), 1)
            self.assertIsNone(r1_groups[0]["lcsc_part"])
            self.assertNotEqual(r1_groups[0]["lcsc_part"], "C23189")
            self.assertEqual(r1_groups[0]["supplier_part_source"], "instance_attr_explicit_empty")

    def test_normal_procurement_identity_still_works(self) -> None:
        rep = run_rules(parse_eprj3_project(GOOD).to_dict(), load_rules_config())
        self.assertEqual(rep["summary"]["total_findings"], 0)
        # MIT 派生 good-board 的采购身份来自实例 ATTR；R1 的原始 C23189 仍被正确识别。
        self.assertTrue(any(g["lcsc_part"] == "C23189" for g in rep["bom"]))


class Fix12KnownBoardTest(unittest.TestCase):
    def test_removed_board_declaration_is_not_compared_as_confirmed_board(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(MULTIBOARD, proj)
            idx_path = next(proj.glob("*.eprj3"))
            idx = json.loads(idx_path.read_text(encoding="utf-8"))
            ghost = "b0a2d00000000002"
            del idx["profile"]["boards"][ghost]
            idx_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
            ir = parse_eprj3_project(proj).to_dict()
            self.assertNotIn(ghost, ir["board_association"]["known_boards"])
            doc2 = next(d for d in ir["pcb"]["documents"] if d["title"] == "PCB2")
            self.assertIsNone(doc2["board_uuid"])
            self.assertEqual(doc2["raw_board_uuid"], ghost)
            for key in ("pads", "tracks", "board_outlines", "silkscreens"):
                ghost_objs = [o for o in ir["pcb"][key] if o.get("raw_board_uuid") == ghost]
                self.assertTrue(ghost_objs)
                self.assertTrue(all(o.get("board_uuid") is None for o in ghost_objs))
            _, rep, cov = _coverage(ir)
            e005 = [f for f in rep["findings"] if f["rule_id"] == "E005"]
            self.assertFalse(
                any(f["extra"].get("scope") == "extra_in_pcb" and f["extra"].get("board") == ghost for f in e005)
            )
            self.assertTrue(all(f["extra"].get("board") != ghost for f in e005 if f["extra"].get("board")))
            self.assertTrue(any(s.startswith("pcb:") for s in cov["board_association_unknown"]))
            self.assertTrue(any(s.startswith("sheet:") for s in cov["board_association_unknown"]))
            self.assertEqual(cov["coverage_status"], "PARTIAL")
            self.assertEqual(cov["rules"]["sch_pcb_consistency"]["status"], "executed")
            self.assertEqual(cov["rules"]["sch_pcb_consistency"]["objects_checked"], 19)

    def test_rule_filters_unknown_board_even_if_object_carries_board_uuid(self) -> None:
        sch = [
            {"id": "s1", "kind": "device", "designator": "R1", "board_uuid": "b1", "device_uuid": "d"},
            {"id": "s2", "kind": "device", "designator": "R2", "board_uuid": "ghost", "device_uuid": "d"},
        ]
        pcb = [
            {"id": "p1", "designator": "R1", "board_uuid": "b1"},
            {"id": "p2", "designator": "R2", "board_uuid": "ghost"},
        ]
        ir = {
            "schematics": {"components": sch, "pages": []},
            "pcb": {"components": pcb, "documents": [{"uuid": "d1", "title": "PCB1", "board_uuid": "b1"}]},
            "devices": {"d": {"attributes": {"Convert to PCB": "yes"}}},
            "board_association": {"known_boards": ["b1"], "unknown": ["sheet:ghost"]},
        }
        cfg = {"enabled": True, "id": "E005", "severity": "error"}
        findings = _check_sch_pcb_consistency(ir, cfg)
        self.assertFalse(any(f.extra.get("scope") == "extra_in_pcb" for f in findings))
        cov = build_coverage(ir, load_rules_config(), {"findings": []})
        self.assertEqual(cov["rules"]["sch_pcb_consistency"]["objects_checked"], 2)  # R1 sch + R1 pcb


class Fix13GeometryIsolationTest(unittest.TestCase):
    @staticmethod
    def _track(tid: str, net: str, board: str, x1: float = 0.0, y: float = 0.0) -> dict:
        return {
            "id": tid, "type": "LINE", "net_name": net, "layer_id": 1,
            "board_uuid": board, "pcb_uuid": "pcb-" + board,
            "start_x_mm": x1, "start_y_mm": y, "end_x_mm": x1 + 5.0, "end_y_mm": y, "width_mm": 0.2,
        }

    def test_e006_does_not_compare_tracks_from_different_boards(self) -> None:
        cfg = {"enabled": True, "min_clearance_mm": 0.15, "id": "E006", "severity": "error"}
        cross = {"pcb": {"tracks": [self._track("a", "NETA", "A"), self._track("b", "NETB", "B")]}}
        self.assertEqual(_check_clearance(cross, cfg), [])
        same_board = {"pcb": {"tracks": [
            self._track("a", "NETA", "A"), self._track("b", "NETB", "A", x1=0.1),
        ]}}
        findings = _check_clearance(same_board, cfg)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].rule_key, "clearance")

    def test_w001_uses_matching_board_outline_only(self) -> None:
        cfg = {"enabled": True, "pad_margin_mm": 0.05, "outline_margin_mm": 0.0,
               "id": "W001", "severity": "warning", "name": "W001"}
        silk = {
            "id": "s", "text": "R1", "layer_id": 3, "board_uuid": "B", "pcb_uuid": "pcb-B",
            "min_x_mm": 105.0, "min_y_mm": 105.0, "max_x_mm": 106.0, "max_y_mm": 106.0,
            "x_mm": 105.0, "y_mm": 105.0, "file": "pcb/B.epcb2", "line": 1,
        }
        outline_a = {"pcb_uuid": "pcb-A", "board_uuid": "A", "min_x_mm": 0.0, "min_y_mm": 0.0,
                     "max_x_mm": 10.0, "max_y_mm": 10.0}
        outline_b = {"pcb_uuid": "pcb-B", "board_uuid": "B", "min_x_mm": 100.0, "min_y_mm": 100.0,
                     "max_x_mm": 110.0, "max_y_mm": 110.0}
        ir = {"pcb": {"silkscreens": [silk], "pads": [], "board_outlines": [outline_a, outline_b]}}
        self.assertEqual(_check_silkscreen_clearance(ir, cfg), [])
        # 板 A 有板框、板 B 没有：不能因 A 的 outline 判定 B 的丝印“在板内”。
        ir2 = {"pcb": {"silkscreens": [silk], "pads": [], "board_outlines": [outline_a]}}
        self.assertEqual(_check_silkscreen_clearance(ir2, cfg), [])

    def test_w003_evaluates_each_pcb_document(self) -> None:
        cfg = {"enabled": True, "id": "W003", "severity": "warning", "name": "W003"}
        docs = [
            {"uuid": "dA", "title": "PCB1", "file": "pcb/PCB1.epcb2", "board_uuid": "A"},
            {"uuid": "dB", "title": "PCB2", "file": "pcb/PCB2.epcb2", "board_uuid": "B"},
        ]
        outline = {"pcb": "PCB1", "pcb_uuid": "dA", "board_uuid": "A",
                   "min_x_mm": 0.0, "min_y_mm": 0.0, "max_x_mm": 10.0, "max_y_mm": 10.0}
        findings = _check_board_outline_missing(
            {"pcb": {"documents": docs, "board_outlines": [outline]}}, cfg
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].extra["pcb"], "PCB2")
        self.assertEqual(findings[0].extra["pcb_uuid"], "dB")

    def test_w005_aggregates_per_board(self) -> None:
        cfg = {"enabled": True, "id": "W005", "severity": "info", "name": "W005",
               "net_patterns": [r"^GND$"]}
        pads = [
            {"id": "a1", "board_uuid": "A", "pcb_uuid": "pa", "net_name": "GND", "source": "footprint_instance",
             "layer_id": 1, "plated": True, "pad_type": "NORMAL", "num": "1"},
            {"id": "a2", "board_uuid": "A", "pcb_uuid": "pa", "net_name": "GND", "source": "standalone",
             "layer_id": 1, "plated": True, "pad_type": "NORMAL", "num": "TP"},
            {"id": "b1", "board_uuid": "B", "pcb_uuid": "pb", "net_name": "GND", "source": "footprint_instance",
             "layer_id": 1, "plated": True, "pad_type": "NORMAL", "num": "1"},
        ]
        ir = {"pcb": {"pads": pads, "tracks": []}}
        findings = _check_testpoint_coverage(ir, cfg)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].extra["board_uuid"], "B")
        self.assertEqual(findings[0].extra["pad_count"], 1)


class Fix28ImpactTest(unittest.TestCase):
    def test_multiboard_strict_board_selection_and_scope(self) -> None:
        ir = parse_eprj3_project(MULTIBOARD).to_dict()
        wrong = analyze_impact(ir, "R1", "WRONG_BOARD")
        self.assertFalse(wrong["found"])
        self.assertEqual(wrong["reason"], "not_found")
        ambiguous = analyze_impact(ir, "R1")
        self.assertFalse(ambiguous["found"])
        self.assertEqual(ambiguous["reason"], "ambiguous")
        pcb1 = analyze_impact(ir, "R1", "PCB1")
        pcb2 = analyze_impact(ir, "R1", "PCB2")
        self.assertTrue(pcb1["found"])
        self.assertTrue(pcb2["found"])
        self.assertNotEqual(pcb1["board_uuid"], pcb2["board_uuid"])
        vcc2 = next(n for n in pcb2["nets"] if n["net"] == "VCC")
        self.assertEqual(vcc2["pad_count"], 5)
        self.assertEqual(vcc2["track_count"], 0)
        self.assertNotEqual((vcc2["pad_count"], vcc2["track_count"]), (10, 0))
        # 以板 UUID / PCB 文档 UUID 指定同样严格解析。
        by_board_uuid = analyze_impact(ir, "R1", pcb2["board_uuid"])
        self.assertTrue(by_board_uuid["found"])
        self.assertEqual(by_board_uuid["component_id"], pcb2["component_id"])

    def test_single_board_impact_unchanged(self) -> None:
        ir = parse_eprj3_project(GOOD).to_dict()
        r = analyze_impact(ir, "R1")
        self.assertTrue(r["found"])
        self.assertEqual(r["pad_count"], 2)
        self.assertEqual(r["affected_nets"], ["PWR_LED_A", "VCC"])


class Fix30CacheTest(unittest.TestCase):
    @staticmethod
    def _ir(fp_present: bool) -> dict:
        return {
            "project": {"name": "cache-test"},
            "schematics": {"pages": [], "components": [{
                "id": "s1", "kind": "device", "designator": "R1", "device_uuid": "d1",
                "footprint_uuid": "fp1", "file": "sch/p.esch2", "line": 1,
            }]},
            "pcb": {"documents": [], "components": [], "pads": [], "tracks": [],
                    "silkscreens": [], "board_outlines": []},
            "devices": {"d1": {"title": "RES", "attributes": {"Supplier Part": "C25803"}}},
            "footprints": {"fp1": {"uuid": "fp1", "title": "R0603", "pad_count": 2}} if fp_present else {},
            "nets": [],
        }

    def test_cache_key_covers_footprints(self) -> None:
        cfg = load_rules_config()
        with_fp = run_rules(self._ir(True), cfg)
        without_fp = run_rules(self._ir(False), cfg)
        self.assertFalse(any(f["rule_id"] == "E003" for f in with_fp["findings"]))
        self.assertEqual([f["rule_id"] for f in without_fp["findings"]], ["E003"])

    def test_cache_returns_independent_deep_copies(self) -> None:
        cfg = load_rules_config()
        ir = self._ir(True)
        first = run_rules(ir, cfg)
        original_findings = copy.deepcopy(first["findings"])
        original_summary = copy.deepcopy(first["summary"])
        original_bom = copy.deepcopy(first["bom"])
        first["summary"]["error"] = 999
        first["findings"].append({"fake": True})
        first["bom"].append({"fake": True})
        first["coverage"] = {"fake": True}
        second = run_rules(ir, cfg)
        self.assertEqual(second["findings"], original_findings)
        self.assertEqual(second["summary"], original_summary)
        self.assertEqual(second["bom"], original_bom)
        self.assertEqual(len(second["bom"]), 1)
        self.assertNotIn("coverage", second)
        second["summary"]["passed"] = False
        third = run_rules(ir, cfg)
        self.assertTrue(third["summary"]["passed"])


class Fix31ActualCoverageTest(unittest.TestCase):
    def test_nc_minimal_e006_and_w004_are_na_not_executed(self) -> None:
        ir = parse_eprj3_project(NC_MINIMAL).to_dict()
        _, _, cov = _coverage(ir)
        for key in ("clearance", "annular_ring"):
            entry = cov["rules"][key]
            self.assertEqual(entry["status"], "na", entry)
            self.assertEqual(entry["objects_checked"], 0)
            self.assertTrue(entry["reason"])
        self.assertIn("LINE", cov["rules"]["clearance"]["reason"])
        self.assertIn("SMD", cov["rules"]["annular_ring"]["reason"])

    def test_pure_smd_w004_na(self) -> None:
        ir = {
            "pcb": {"pads": [{
                "id": "p1", "plated": True, "pad_type": "NORMAL", "width_mm": 1.0, "height_mm": 1.0,
                "hole_width_mm": 0.0, "hole_height_mm": 0.0,
            }], "tracks": []},
            "schematics": {"pages": [], "components": []}, "nets": [],
        }
        _, _, cov = _coverage(ir)
        self.assertEqual(cov["rules"]["annular_ring"]["status"], "na")
        self.assertEqual(cov["rules"]["annular_ring"]["objects_checked"], 0)

    def test_counts_match_actual_filtered_candidates(self) -> None:
        ir = parse_eprj3_project(GOOD).to_dict()
        cfg, _, cov = _coverage(ir, load_rules_config(profile="jlcpcb-precision"))
        # MIT 派生 good-board 实际有 2 条同层已知网络 LINE、2 个带圆孔电镀圆焊盘、
        # 10 个丝印、20 个参与 E005 比较的器件对象（10 原理图 + 10 PCB）。
        self.assertEqual(cov["rules"]["clearance"]["objects_checked"], 2)
        self.assertEqual(cov["rules"]["annular_ring"]["objects_checked"], 2)
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["objects_checked"], 10)
        self.assertEqual(cov["rules"]["sch_pcb_consistency"]["objects_checked"], 20)
        self.assertEqual(cov["rules"]["testpoint_coverage"]["status"], "executed")
        self.assertEqual(cov["rules"]["testpoint_coverage"]["objects_checked"], 2)


class Fix32And08ConfigTest(unittest.TestCase):
    def test_invalid_schema_raises_value_error(self) -> None:
        invalid_configs = [
            {"rules": None},
            {"rules": []},
            {"rules": {"clearance": None}},
            {"rules": {"clearance": {"enabled": 0}}},
            {"rules": {"clearance": {"enabled": "false"}}},
            {"rules": {"clearance": {"severity": "critical"}}},
            {"rules": {"clearance": {"severity": "<img src=x onerror=alert(1)>"}}},
            {"rules": {"clearance": {"min_clearance_mm": -0.1}}},
            {"rules": {"clearance": {"min_clearance_mm": True}}},
            {"rules": {"clearance": {"min_clearance_mm": "0.15"}}},
            {"rules": {"track_width_current": {"copper_oz": 0}}},
            {"rules": {"track_width_current": {"net_rules": "not-a-list"}}},
            {"rules": {"track_width_current": {"net_rules": [{"pattern": "[", "current_a": 1}]}}},
            {"rules": {"track_width_current": {"net_rules": [{"pattern": "^VCC$", "current_a": -1}]}}},
            {"rules": {"bom_and_lcsc_part": {"lcsc_pattern": "["}}},
            {"rules": {"bom_and_lcsc_part": {"lcsc_pattern": 123}}},
            {"rules": {"duplicate_or_missing_designator": {"placeholder_patterns": "?"}}},
            {"rules": {"duplicate_or_missing_designator": {"placeholder_patterns": ["["]}}},
            {"rules": {"clearance": {"unknown_field": 1}}},
            {"rules": {}, "unexpected_top": 1},
        ]
        with tempfile.TemporaryDirectory() as td:
            for i, payload in enumerate(invalid_configs):
                path = Path(td) / f"bad-{i}.json"
                path.write_text(json.dumps(payload), encoding="utf-8")
                with self.subTest(payload=payload):
                    with self.assertRaises(ValueError):
                        load_rules_config(path)

    def test_invalid_json_structures_cli_exit_2_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            payloads = [
                {"rules": None},
                {"rules": {"clearance": None}},
                {"rules": {"clearance": {"enabled": 0}}},
                {"rules": {"silkscreen_clearance": {"severity": "critical"}}},
                {"rules": {"clearance": {"min_clearance_mm": -1}}},
                {"rules": {"bom_and_lcsc_part": {"lcsc_pattern": "["}}},
            ]
            for i, payload in enumerate(payloads):
                cfg = td / f"bad-{i}.json"
                cfg.write_text(json.dumps(payload), encoding="utf-8")
                with self.subTest(payload=payload):
                    rc, out, err = _run_cli(["check", str(GOOD), "--config", str(cfg), "--no-color"])
                    self.assertEqual(rc, 2, msg=(out, err))
                    self.assertIn("[配置错误]", err)
                    self.assertNotIn("Traceback", err)
            # 非法 JSON 文本同样干净退出 2。
            broken = td / "broken.json"
            broken.write_text('{"rules": {', encoding="utf-8")
            rc, _, err = _run_cli(["check", str(GOOD), "--config", str(broken), "--no-color"])
            self.assertEqual(rc, 2)
            self.assertNotIn("Traceback", err)

    def test_project_rules_null_cli_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(GOOD, proj)
            (proj / ".eprj3doctor.json").write_text('{"rules": null}', encoding="utf-8")
            rc, _, err = _run_cli(["check", str(proj), "--no-color"])
            self.assertEqual(rc, 2)
            self.assertIn("[配置错误]", err)
            self.assertNotIn("Traceback", err)

    def test_unknown_severity_finding_is_counted_and_blocks_pass(self) -> None:
        ir = parse_eprj3_project(SILK_OVER_PAD).to_dict()
        cfg = load_rules_config()
        cfg["rules"]["silkscreen_clearance"]["severity"] = "<img src=x onerror=alert(1)>"
        rep = run_rules(ir, cfg)
        w001 = [f for f in rep["findings"] if f["rule_id"] == "W001"]
        self.assertTrue(w001)
        self.assertEqual(w001[0]["severity"], "<img src=x onerror=alert(1)>")
        self.assertGreaterEqual(rep["summary"]["unknown_severity"], len(w001))
        self.assertGreaterEqual(rep["summary"]["error"], len(w001))
        self.assertEqual(rep["summary"]["total_findings"], len(rep["findings"]))
        self.assertFalse(rep["summary"]["passed"])

    def test_non_bool_enabled_direct_call_consistent_between_engine_and_coverage(self) -> None:
        ir = parse_eprj3_project(SILK_OVER_PAD).to_dict()
        cfg = load_rules_config()
        cfg["rules"]["silkscreen_clearance"]["enabled"] = 0
        rep = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, rep)
        # 非法值不静默关闭检查：引擎与 coverage 均按启用处理并实际执行。
        self.assertTrue(any(f["rule_id"] == "W001" for f in rep["findings"]))
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["status"], "executed")
        self.assertNotIn("silkscreen_clearance", cov["effective_config"]["disabled_rules"])

    def test_literal_false_disables_in_both_engine_and_coverage(self) -> None:
        ir = parse_eprj3_project(SILK_OVER_PAD).to_dict()
        cfg = load_rules_config(profile="prototype-relaxed")
        rep = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, rep, profile="prototype-relaxed")
        self.assertFalse(any(f["rule_id"] == "W001" for f in rep["findings"]))
        self.assertEqual(cov["rules"]["silkscreen_clearance"]["status"], "disabled")
        self.assertIn("silkscreen_clearance", cov["effective_config"]["disabled_rules"])


if __name__ == "__main__":
    unittest.main()
