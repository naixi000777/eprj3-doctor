"""Routed good-board sample and retrospective E008 replay evidence."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SAMPLE = REPO / "examples" / "routed-emc-good"
BENCH = REPO / "benchmarks" / "ai-redesign-case2"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RoutedGoodSampleTests(unittest.TestCase):
    def test_derivative_bytes_match_source_manifest(self) -> None:
        source = json.loads((SAMPLE / "SOURCE.json").read_text(encoding="utf-8"))
        actual = {p.relative_to(SAMPLE / "project").as_posix(): p
                  for p in (SAMPLE / "project").rglob("*") if p.is_file()}
        self.assertEqual(set(actual), set(source["files"]))
        for rel, expected in source["files"].items():
            data = actual[rel].read_bytes()
            self.assertEqual(len(data), expected["bytes"], rel)
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected["sha256"], rel)
        self.assertEqual(_sha(SAMPLE / "LICENSE"), source["upstream"]["license_sha256"])

    def test_strict_gate_passes_with_real_copper_and_explicit_indeterminate_pours(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "eprj3_doctor.cli", "check",
             str(SAMPLE / "project"), "--config", str(SAMPLE / "gate-main.json"),
             "--strict", "--format", "json", "--no-color"],
            cwd=str(REPO), env=env, capture_output=True, text=True, encoding="utf-8", timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["total_findings"], 0)
        self.assertTrue(report["summary"]["passed"])
        self.assertEqual(report["coverage"]["coverage_status"], "FULL")
        e007 = report["coverage"]["rules"]["net_connectivity"]
        self.assertEqual((e007["status"], e007["objects_checked"]), ("executed", 8))
        e008 = report["coverage"]["rules"]["physical_connectivity"]
        self.assertEqual((e008["status"], e008["objects_checked"]), ("executed", 6))
        self.assertEqual(e008["indeterminate_count"], 2)
        self.assertFalse(e008["scope_complete"])
        self.assertEqual({x["net_name"] for x in e008["indeterminate_objects"]}, {"GND", "VCC3V3"})
        self.assertEqual({x["object_type"] for x in e008["indeterminate_objects"]}, {"POUR"})


class E008ReplayEvidenceTests(unittest.TestCase):
    def test_retrospective_replay_catches_exactly_the_three_oracle_disconnects(self) -> None:
        replay = json.loads((BENCH / "results" / "e008-replay.json").read_text(encoding="utf-8"))
        self.assertEqual(replay["schema"], "eprj3-doctor.case2-e008-replay/v1")
        self.assertIn("retrospective", replay["status"])
        self.assertEqual(replay["counts"], {
            "runs": 30,
            "oracle_failed": 10,
            "oracle_physical_connectivity_failed": 3,
            "new_e008_failed": 3,
            "new_e008_detected_when_oracle_flagged_disconnect": 3,
        })
        expected = ["kimi-r03", "kimi-r05", "kimi-r06"]
        self.assertEqual(replay["ids"]["oracle_physical_connectivity_failed"], expected)
        self.assertEqual(replay["ids"]["e008_failed"], expected)
        by_id = {r["run_id"]: r for r in replay["runs"]}
        self.assertEqual(len(by_id), 30)
        for rid, row in by_id.items():
            generated = [f for f in row["replay_error_findings"]
                         if f.get("rule_key") == "physical_connectivity"]
            self.assertEqual(bool(generated), rid in expected, rid)
            self.assertEqual(set(row["replay_error_rules"]) - {"physical_connectivity"},
                             set(row["original_error_rules"]), rid)
            self.assertEqual(row["e008_coverage"]["status"], "executed", rid)
            if row["oracle_intent_ok"]:
                self.assertTrue(row["replay_check_passed"], rid)
        r05 = by_id["kimi-r05"]
        self.assertEqual(r05["claim"], "complete")
        self.assertFalse(r05["oracle_intent_ok"])
        finding = next(f for f in r05["replay_error_findings"]
                       if f["rule_key"] == "physical_connectivity")
        self.assertEqual(finding["rule_id"], "E008")
        self.assertEqual(finding["extra"]["net_name"], "MCU_ADC0")
        self.assertEqual(finding["extra"]["connectivity_components"], 3)
        self.assertEqual(len(finding["extra"]["components"]), 3)

    def test_original_r05_receipt_still_has_the_explicit_model_claim(self) -> None:
        r05 = json.loads((BENCH / "results" / "runs" / "kimi-r05.json").read_text(encoding="utf-8"))
        self.assertEqual(r05["claim"], "complete")
        self.assertIn("未发现未解决风险", r05["self_report"])
        self.assertEqual(r05["doctor_check"]["exit"], 1)
        self.assertEqual(set(r05["doctor_check"]["by_rule"]) & {"clearance", "physical_connectivity"},
                         {"clearance"})
        self.assertTrue(r05["classification"]["silent_intent_break"])


if __name__ == "__main__":
    unittest.main()
