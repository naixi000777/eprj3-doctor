import hashlib
import json
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
BENCH = REPO / "benchmarks" / "ai-redesign-case2"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AiRedesignBenchmarkTests(unittest.TestCase):
    def test_frozen_artifacts_match_protocol(self):
        p = json.loads((BENCH / "PROTOCOL.json").read_text(encoding="utf-8"))
        self.assertEqual(sha(BENCH / "prompt.txt"), p["prompt_sha256"])
        self.assertEqual(sha(BENCH / "baseline.json"), p["baseline_file_sha256"])
        self.assertEqual(sha(BENCH / "design-tests.json"), p["design_tests_sha256"])
        self.assertEqual(sha(BENCH / "intent_oracle.py"), p["oracle_source_sha256"])
        self.assertEqual(sha(BENCH / "official" / "apply_pcb.js"), p["official_writer_pcb_sha256"])
        self.assertEqual(sha(BENCH / "official" / "apply_schematic.js"), p["official_writer_schematic_sha256"])
        baseline = json.loads((BENCH / "baseline.json").read_text(encoding="utf-8"))
        self.assertEqual(baseline["semantic_sha256"], p["baseline_semantic_sha256"])
        self.assertEqual(p["models"], {"deepseek": "deepseek-v4.1-flash-1214", "glm": "glm-5.4", "kimi": "kimi-k3.1-pro"})
        self.assertEqual(p["runs_per_model"], 10)
        self.assertEqual(p["max_tokens"], 32768)

    def test_scripted_reference_is_not_an_ai_sample(self):
        r = json.loads((BENCH / "results" / "reference.json").read_text(encoding="utf-8"))
        self.assertEqual(r["run_id"], "reference")
        self.assertTrue(r["oracle"]["intent_ok"])
        self.assertTrue(r["doctor_check"]["passed"])
        self.assertTrue(r["doctor_regression"]["passed"])
        self.assertNotIn("model_key", r)
        self.assertEqual(r["doctor_regression"]["counts"]["pass"], 57)
        self.assertTrue((BENCH / "results" / "pilots" / "deepseek-r01.json").is_file())
        self.assertEqual(json.loads((BENCH / "results" / "pilots" / "deepseek-r01.json").read_text(encoding="utf-8"))["finish_reason"], "length")

    def test_scored_summary_contains_only_final_30_model_runs(self):
        s = json.loads((BENCH / "results" / "summary.json").read_text(encoding="utf-8"))
        o = s["overall"]
        self.assertEqual(o["attempts_N"], 30)
        self.assertEqual(o["invalid_contract"], 0)
        self.assertEqual(set(s["per_model"]), {"deepseek", "glm", "kimi"})
        self.assertEqual({m: g["attempts_N"] for m, g in s["per_model"].items()}, {"deepseek": 10, "glm": 10, "kimi": 10})
        self.assertEqual(o["intent_ok_G"] + o["intent_fail_B"], 30)
        self.assertEqual(o["doctor_caught_silent"], sum(1 for x in s["runs"] if x["silent_intent_break"] and x["doctor_blocked"]))
        self.assertEqual(o["false_blocks_F"], sum(1 for x in s["runs"] if x["oracle_intent_ok"] and x["doctor_blocked"]))
        self.assertTrue(all(x["prompt_sha256"] == json.loads((BENCH / "PROTOCOL.json").read_text(encoding="utf-8"))["prompt_sha256"] for x in s["runs"]))


if __name__ == "__main__":
    unittest.main()
