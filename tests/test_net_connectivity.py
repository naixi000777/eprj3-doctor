"""E007 未布线多焊盘网络：配置、保守边界、覆盖与公开真实样例。"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from eprj3_doctor.coverage import build_coverage  # noqa: E402
from eprj3_doctor.rules import CANONICAL_RULE_IDS, run_rules  # noqa: E402
from eprj3_doctor.rules_config import DEFAULT_RULES_CONFIG, load_rules_config  # noqa: E402

SAMPLE = REPO / "examples" / "unrouted-typec-555"


def _cfg(enabled: bool = True, **extra):
    cfg = copy.deepcopy(DEFAULT_RULES_CONFIG)
    cfg["rules"]["net_connectivity"].update({"enabled": enabled, **extra})
    return cfg


def _pad(pid: str, net: str, *, pcb: str = "P1", plated: bool = True, pad_type: str = "NORMAL"):
    return {
        "id": pid, "num": pid, "net_name": net, "pcb_uuid": pcb, "board_uuid": "B-" + pcb,
        "component_designator": "U" + pid, "center_x_mm": 1.0, "center_y_mm": 2.0,
        "center_x_mil": 39.37, "center_y_mil": 78.74, "file": "pcb/PCB1.epcb2", "line": 10,
        "plated": plated, "pad_type": pad_type,
    }


def _track(kind: str, net: str | None, *, pcb: str = "P1", tid: str | None = None):
    return {"id": tid or f"{kind}-{net or 'unknown'}", "type": kind, "net_name": net, "pcb_uuid": pcb}


def _hits(ir, cfg=None):
    report = run_rules(ir, cfg or _cfg())
    return [f for f in report["findings"] if f["rule_key"] == "net_connectivity"]


class E007ContractTests(unittest.TestCase):
    def test_registry_defaults_opt_in_and_config_validation(self) -> None:
        self.assertEqual(CANONICAL_RULE_IDS["net_connectivity"], "E007")
        self.assertEqual(list(DEFAULT_RULES_CONFIG["rules"]), list(CANONICAL_RULE_IDS))
        rule = DEFAULT_RULES_CONFIG["rules"]["net_connectivity"]
        self.assertEqual(rule["id"], "E007")
        self.assertIs(rule["enabled"], False)
        self.assertEqual(rule["severity"], "error")
        loaded = load_rules_config(config_path=str(SAMPLE / "net-connectivity.json"))
        self.assertIs(loaded["rules"]["net_connectivity"]["enabled"], True)
        # Unknown fields on the new rule fail closed through the existing schema gate.
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            p.write_text(json.dumps({"rules": {"net_connectivity": {"min_connectivity_mm": 0.1}}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_rules_config(config_path=str(p))

    def test_default_disabled_reports_disabled_not_executed_or_na(self) -> None:
        ir = {"pcb": {"pads": [_pad("1", "N"), _pad("2", "N")], "tracks": []}}
        report = run_rules(ir, copy.deepcopy(DEFAULT_RULES_CONFIG))
        self.assertEqual([f for f in report["findings"] if f["rule_key"] == "net_connectivity"], [])
        cov = build_coverage(ir, copy.deepcopy(DEFAULT_RULES_CONFIG), report)
        self.assertEqual(cov["rules"]["net_connectivity"]["rule_id"], "E007")
        self.assertEqual(cov["rules"]["net_connectivity"]["status"], "disabled")

    def test_two_pad_zero_track_net_reports_once_with_both_pads(self) -> None:
        ir = {"pcb": {"pads": [_pad("1", "SIG"), _pad("2", "SIG")], "tracks": []}}
        hits = _hits(ir)
        self.assertEqual(len(hits), 1)
        h = hits[0]
        self.assertEqual((h["rule_id"], h["severity"], h["location"]["net_name"]), ("E007", "error", "SIG"))
        self.assertIn("2 个铜焊盘", h["message"])
        self.assertIn("LINE/ARC/VIA", h["message"])
        self.assertEqual(h["extra"]["pad_count"], 2)
        self.assertEqual(h["extra"]["routed_object_count"], 0)
        self.assertEqual(h["extra"]["pad_ids"], ["1", "2"])
        self.assertEqual(h["extra"]["coverage_subset"], "multi_pad_nets_without_recognized_copper_routing")
        self.assertEqual(h["extra"]["pcb_uuid"], "P1")

    def test_single_pad_unassigned_and_noncopper_are_outside_scope(self) -> None:
        ir = {"pcb": {"pads": [
            _pad("one", "SINGLE"), _pad("blank1", ""), _pad("blank2", "   "),
            _pad("hole", "SINGLE", plated=False), _pad("hole2", "SINGLE", pad_type="HOLE"),
        ], "tracks": []}}
        self.assertEqual(_hits(ir), [])
        cov = build_coverage(ir, _cfg(), run_rules(ir, _cfg()))
        self.assertEqual(cov["rules"]["net_connectivity"]["status"], "na")

    def test_pcb_scopes_are_isolated_for_same_net_name(self) -> None:
        ir = {"pcb": {"pads": [
            _pad("a1", "GND", pcb="P1"), _pad("a2", "GND", pcb="P1"),
            _pad("b1", "GND", pcb="P2"), _pad("b2", "GND", pcb="P2"),
        ], "tracks": []}}
        hits = _hits(ir)
        self.assertEqual(len(hits), 2)
        self.assertEqual({h["extra"]["pcb_uuid"] for h in hits}, {"P1", "P2"})
        # A track on one board must not suppress the other board's same-named net.
        ir["pcb"]["tracks"] = [_track("LINE", "GND", pcb="P1")]
        hits = _hits(ir)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["extra"]["pcb_uuid"], "P2")

    def test_line_arc_or_via_marks_routing_started_and_suppresses_only_that_net(self) -> None:
        for kind in ("LINE", "ARC", "VIA"):
            with self.subTest(kind=kind):
                ir = {"pcb": {"pads": [_pad("1", "SIG"), _pad("2", "SIG"), _pad("3", "OTHER"), _pad("4", "OTHER")],
                              "tracks": [_track(kind, "SIG")]}}
                hits = _hits(ir)
                self.assertEqual([h["location"]["net_name"] for h in hits], ["OTHER"])
                self.assertEqual(hits[0]["extra"]["pad_count"], 2)

    def test_routing_started_is_conservative_lower_bound_not_full_connectivity(self) -> None:
        # A single track stub away from the two pads suppresses E007 by design;
        # the rule never claims that this partial copper is a complete connection.
        ir = {"pcb": {"pads": [_pad("1", "SIG"), _pad("2", "SIG")], "tracks": [_track("LINE", "SIG")]}}
        self.assertEqual(_hits(ir), [])
        cov = build_coverage(ir, _cfg(), run_rules(ir, _cfg()))
        self.assertEqual(cov["rules"]["net_connectivity"]["status"], "executed")
        self.assertEqual(cov["rules"]["net_connectivity"]["objects_checked"], 1)

    def test_unknown_or_unrelated_track_net_does_not_suppress_known_net(self) -> None:
        ir = {"pcb": {"pads": [_pad("1", "SIG"), _pad("2", "SIG")],
                      "tracks": [_track("LINE", None), _track("LINE", ""), _track("LINE", "OTHER")]}}
        self.assertEqual(len(_hits(ir)), 1)

    def test_severity_is_configurable_and_disabled_override_silences(self) -> None:
        ir = {"pcb": {"pads": [_pad("1", "SIG"), _pad("2", "SIG")], "tracks": []}}
        warning = _hits(ir, _cfg(severity="warning"))
        self.assertEqual((len(warning), warning[0]["severity"]), (1, "warning"))
        self.assertEqual(_hits(ir, _cfg(enabled=False)), [])


class PublicUnroutedBoardSampleTests(unittest.TestCase):
    def _check(self, *, config: bool) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(SRC) + os.pathsep + env.get("PYTHONPATH", "")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        cmd = [sys.executable, "-X", "utf8", "-m", "eprj3_doctor.cli", "check", str(SAMPLE / "project"), "--format", "json"]
        if config:
            cmd += ["--config", str(SAMPLE / "net-connectivity.json")]
        return subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)

    def test_public_sample_bytes_are_pinned_to_upstream_mit_commit(self) -> None:
        expected = {
            "typec_555_breath_led.eprj3": (1784, "69d3dbe3e446931b57d2529145f35cae3c4ddf963f61683118950348cd3ca84d"),
            "pcb/PCB1.epcb2": (148240, "a7be115c022e7d0eda0f6320d6668e43ea1009b5245a66f564e441ca69820a16"),
            "sch/Schematic1/P1.esch2": (258513, "f70e87ac5dd8193d3a399ce686203a1b6d7584d4c54ed2c33852b890851b4891"),
            "sch/Schematic1/Schematic1.ecfg": (308, "498357228cf9720c18e97dc475022bde070baaa9234ec7ce3917a2943ebf75c0"),
            "sch/Schematic1/Schematic1.evar": (0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        }
        actual = {p.relative_to(SAMPLE / "project").as_posix(): p for p in (SAMPLE / "project").rglob("*") if p.is_file()}
        self.assertEqual(set(actual), set(expected))
        for rel, (size, digest) in expected.items():
            data = actual[rel].read_bytes()
            self.assertEqual(len(data), size, rel)
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, rel)
        license_text = (SAMPLE / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Jeason Liu (linxi27667)", license_text)
        notice = (SAMPLE / "NOTICE.md").read_text(encoding="utf-8")
        for phrase in ("linxi27667/agent-eda-flow", "fb441236815e7c0d1c26ed79307064250c25a8cc", "逐字节相同"):
            self.assertIn(phrase, notice)

    def test_real_cli_opt_in_text_and_json_match_published_expectation(self) -> None:
        proc = self._check(config=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        report = json.loads(proc.stdout)
        oracle = json.loads((SAMPLE / "expected-summary.json").read_text(encoding="utf-8"))
        self.assertEqual(report["summary"], oracle["summary"])
        self.assertEqual(report["summary"]["error"], 8)
        self.assertEqual(report["summary"]["warning"], 9)
        self.assertEqual(report["summary"]["by_rule"], {"net_connectivity": 8, "silkscreen_clearance": 9})
        self.assertFalse(report["summary"]["passed"])
        self.assertEqual(report["coverage"]["rules"]["net_connectivity"], oracle["net_connectivity_coverage"])
        self.assertEqual(report["coverage"]["rules"]["net_connectivity"]["objects_checked"], 8)
        findings = [f for f in report["findings"] if f["rule_key"] == "net_connectivity"]
        self.assertEqual(len(findings), 8)
        compact = [{
            "net_name": f["location"]["net_name"], "severity": f["severity"], "designator": f["location"]["designator"],
            "file": f["location"]["file"].replace("\\", "/"), "line": f["location"]["line"],
            "x_mm": f["location"]["x_mm"], "y_mm": f["location"]["y_mm"],
            "pad_count": f["extra"]["pad_count"], "routed_object_count": f["extra"]["routed_object_count"],
            "pad_ids": f["extra"]["pad_ids"],
        } for f in findings]
        self.assertEqual(compact, oracle["e007_findings"])
        self.assertTrue(all(f["rule_id"] == "E007" and f["severity"] == "error" for f in findings))
        self.assertEqual(sum(f["extra"]["pad_count"] for f in findings), 26)
        self.assertTrue(all(f["extra"]["routed_object_count"] == 0 for f in findings))

    def test_default_check_stays_opt_in_and_does_not_falsely_claim_executed(self) -> None:
        proc = self._check(config=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["error"], 0)
        self.assertEqual(report["summary"]["warning"], 9)
        self.assertNotIn("net_connectivity", report["summary"]["by_rule"])
        cov = report["coverage"]["rules"]["net_connectivity"]
        self.assertEqual((cov["rule_id"], cov["status"], cov["objects_checked"]), ("E007", "disabled", 0))


if __name__ == "__main__":
    unittest.main()
