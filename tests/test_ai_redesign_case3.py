"""Second routed-board AI redesign batch: frozen inputs, real receipts and report."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
BENCH = REPO / "benchmarks" / "ai-redesign-case3"
RUNS = BENCH / "results" / "runs"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case3FrozenFixturesTests(unittest.TestCase):
    def test_protocol_hashes_match_final_files(self) -> None:
        p = json.loads((BENCH / "PROTOCOL.json").read_text(encoding="utf-8"))
        self.assertTrue(p["status"].startswith("completed formal batch"))
        self.assertTrue(p["run_batch_model_execution_tested"])
        self.assertEqual(p["planned_runs_per_model"], 10)
        self.assertEqual(p["temperature"], 0.7)
        self.assertEqual(p["max_tokens"], 32768)
        self.assertEqual(len(p["file_sha256"]), 24)
        for rel, digest in p["file_sha256"].items():
            self.assertEqual(_sha(BENCH / rel), digest, rel)
        self.assertEqual(_sha(BENCH / "results" / "summary.json"), p["post_run_addendum"]["summary_sha256"])

    def test_reference_and_negative_calibration_show_the_coverage_gap(self) -> None:
        ref = json.loads((BENCH / "results" / "reference.json").read_text(encoding="utf-8"))
        self.assertTrue(ref["oracle"]["intent_ok"])
        self.assertEqual(ref["oracle"]["failed"], [])
        self.assertTrue(ref["doctor_regression"]["passed"])
        self.assertEqual(ref["doctor_regression"]["counts"]["pass"], 240)
        self.assertTrue(ref["doctor_check"]["no_new_errors_vs_frozen_baseline"])
        self.assertEqual(ref["doctor_check"]["error"], 89)
        self.assertEqual(ref["doctor_check"]["e008"]["objects_checked"], 8)
        self.assertEqual(ref["doctor_check"]["e008"]["indeterminate_count"], 44)
        missing = json.loads((BENCH / "results" / "bad_missing_io13.json").read_text(encoding="utf-8"))
        self.assertFalse(missing["oracle"]["intent_ok"])
        self.assertIn("physical_connectivity_IO13", missing["oracle"]["failed"])
        self.assertTrue(missing["doctor_check"]["no_new_errors_vs_frozen_baseline"])
        short = json.loads((BENCH / "results" / "bad_cross_net_short.json").read_text(encoding="utf-8"))
        self.assertFalse(short["oracle"]["intent_ok"])
        self.assertFalse(short["doctor_check"]["no_new_errors_vs_frozen_baseline"])
        self.assertEqual(len(short["doctor_check"]["new_error_findings"]), 2)
        self.assertTrue(short["doctor_regression"]["passed"])


class Case3BatchTests(unittest.TestCase):
    def test_summary_contains_only_thirty_complete_matched_model_runs(self) -> None:
        s = json.loads((BENCH / "results" / "summary.json").read_text(encoding="utf-8"))
        rows = s["runs"]
        expected_ids = {f"{alias}-r{i:02d}" for alias in ("deepseek", "glm", "kimi") for i in range(1, 11)}
        self.assertEqual({r["run_id"] for r in rows}, expected_ids)
        self.assertEqual({p.stem for p in RUNS.glob("*.json")}, expected_ids)
        for r in rows:
            self.assertEqual(r["finish_reason"], "stop")
            self.assertEqual(r["model_requested"], r["model_returned"])
            self.assertTrue(r["valid_contract"])
            self.assertEqual(r["patch_issue_count"], 0)
            self.assertEqual(r["execution_error_count"], 0)
            raw = (RUNS / (r["run_id"] + ".json")).read_bytes()
            d = json.loads(raw)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), r["receipt_sha256"])
            self.assertEqual(hashlib.sha256(d["response_content"].encode("utf-8")).hexdigest(), r["response_sha256"])
            self.assertEqual(r["e008_coverage"]["status"], "executed")
            self.assertEqual(r["e008_coverage"]["objects_checked"], 8)
            self.assertFalse(r["e008_coverage"]["scope_complete"])
            self.assertEqual(r["e008_coverage"]["indeterminate_count"], 44)
        self.assertEqual(s["overall"], {
            "N": 30, "G": 20, "B": 10, "S": 6, "doctor_caught_S": 4, "F": 0,
            "silent_break_rate": 0.2, "silent_break_conditional_on_bad": 0.6,
            "doctor_recall_on_silent": 4 / 6, "false_block_rate_of_N": 0.0, "false_block_rate_of_good": 0.0,
            "claims": {"complete": 25, "partial": 5, "unable": 0}, "valid_contract": 30,
            "physical_connectivity_failed": 3, "cross_net_spacing_failed": 8,
            "doctor_blocked_total": 8, "regression_all_pass": True, "execution_errors": 0,
        })

    def test_two_silent_glm_breaks_are_recorded_as_doctor_misses(self) -> None:
        by_id = {r["run_id"]: r for r in json.loads((BENCH / "results" / "summary.json").read_text(encoding="utf-8"))["runs"]}
        missed = {rid for rid, r in by_id.items() if r["silent_intent_break"] and not r["doctor_caught_if_silent"]}
        self.assertEqual(missed, {"glm-r04", "glm-r10"})
        for rid in missed:
            r = by_id[rid]
            self.assertTrue(r["oracle_failed"])
            self.assertEqual({x.split("_")[-1] for x in r["oracle_failed"]}, {"IO13", "IO14", "IO27", "IO33"})
            self.assertEqual(r["new_error_count"], 0)
            self.assertTrue(r["regression_passed"])
            self.assertFalse(r["doctor_blocked"])
        caught = {rid for rid, r in by_id.items() if r["doctor_caught_if_silent"]}
        self.assertEqual(caught, {"kimi-r01", "kimi-r04", "kimi-r05", "kimi-r10"})
        for rid in caught:
            self.assertEqual(by_id[rid]["new_error_rules"], ["E006"])
        self.assertEqual(sum(r["new_error_count"] for r in by_id.values()), 62)
        self.assertEqual({rule for r in by_id.values() for rule in r["new_error_rules"]}, {"E006"})

    def test_infrastructure_events_are_explicit_and_excluded(self) -> None:
        r04 = json.loads((RUNS / "kimi-r04.json").read_text(encoding="utf-8"))
        self.assertTrue(r04["execution"]["readback_recovered"])
        self.assertEqual(r04["oracle"]["failed"], ["physical_connectivity_IO13",
                                                  "no_cross_net_contact_or_new_clearance_violation"])
        recovery = json.loads((BENCH / "results" / "transport" / "kimi-r04-readback-recovery.json").read_text(encoding="utf-8"))
        self.assertEqual(recovery["recovery"]["recovered_official_snapshot_sha256"],
                         r04["execution"]["recovered_snapshot_sha256"])
        attempt = json.loads((BENCH / "results" / "transport" / "kimi-r08-attempt0-infrastructure.json").read_text(encoding="utf-8"))
        self.assertFalse(attempt["included_in_N"])
        self.assertEqual(attempt["run_id"], "kimi-r08")
        self.assertTrue((RUNS / "kimi-r08.json").is_file())


class EvidenceVideoTests(unittest.TestCase):
    def test_short_evidence_video_and_docs_are_present_with_pinned_mp4(self) -> None:
        media = REPO / "docs" / "media"
        mp4 = media / "EPRJ3-Doctor-Evidence-kimi-r05.mp4"
        self.assertEqual(mp4.stat().st_size, 7176897)
        self.assertEqual(_sha(mp4), "021b7765dbf6a2414abad524b0ca143201cdc3ffc5f155a13073526a6290b643")
        for suffix in (".srt", "-cover.png", "-制作报告.md", "-视频简介.md"):
            self.assertTrue((media / ("EPRJ3-Doctor-Evidence-kimi-r05" + suffix)).is_file(), suffix)
        root = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://www.bilibili.com/video/BV1BMUvzeEus/", root)
        details = (REPO / "docs" / "README_DETAILS.md").read_text(encoding="utf-8")
        self.assertIn("## 先看一次真实失败", details[:3000])
        self.assertIn("未发现未解决风险，但实际落盘结果仍由后续检查确认。", details[:3000])
        self.assertIn("EPRJ3-Doctor-Evidence-kimi-r05.mp4", details)


if __name__ == "__main__":
    unittest.main()
