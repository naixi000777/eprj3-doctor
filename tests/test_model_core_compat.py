"""Seven real vendor responses must be scored by Doctor's deterministic assertions/regression path."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BENCH = REPO / "benchmarks" / "model-core-compat"
RESULTS = BENCH / "results"
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

import run_compat  # noqa: E402


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class ModelCoreCompatibilityEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
        cls.rows = {r["vendor_id"]: r for r in cls.summary["vendors"]}

    def test_real_responses_cover_seven_distinct_vendors_and_seven_models(self) -> None:
        planned = {m["id"]: m for m in run_compat.MODELS}
        self.assertEqual(len(planned), 10)
        self.assertEqual(set(self.rows), set(planned))
        self.assertEqual(len({r["requested_model"] for r in self.rows.values()}), 10)
        self.assertEqual(len({r["vendor"] for r in self.rows.values()}), 10)
        self.assertEqual(self.summary["counts"], {
            "vendors": 10, "response_complete": 10, "identity_match": 10, "core_compatibility_pass": 10,
            "core_pass_vendors": ["deepseek", "glm", "kimi", "minimax", "gpt", "gemini", "claude", "qwen", "ling", "doubao"], "failed_vendors": [],
        })

    def test_receipts_are_real_complete_and_hash_bound(self) -> None:
        for mid, row in self.rows.items():
            with self.subTest(vendor=mid):
                spec = next(m for m in run_compat.MODELS if m["id"] == mid)
                path = RESULTS / "responses" / f"{mid}.json"
                raw = path.read_bytes()
                self.assertEqual(_sha(raw), row["response_file_sha256"])
                record = json.loads(raw.decode("utf-8"))
                self.assertEqual(record["http_status"], 200)
                self.assertIsNone(record["error"])
                self.assertEqual(record["model_requested"], spec["model"])
                self.assertEqual(record["requested_at_utc"], row["requested_at_utc"])
                self.assertGreater(row["elapsed_s"], 0)
                body = record["response_body"]
                choice = body["choices"][0]
                self.assertEqual(choice["finish_reason"], "stop")
                self.assertEqual(body["model"], spec["model"])
                self.assertEqual(row["returned_model"], spec["model"])
                content = choice["message"]["content"]
                self.assertEqual(len(content), row["response_chars"])
                self.assertEqual(run_compat.sha(content), row["response_sha256"])
                self.assertIsNotNone(run_compat.parse_candidate(content)[0])
                self.assertNotRegex(raw.decode("utf-8"), r"(?:sk|ark)-[A-Za-z0-9_-]{16,}")

    def test_each_candidate_maps_to_exact_five_core_assertions(self) -> None:
        for mid, row in self.rows.items():
            with self.subTest(vendor=mid):
                self.assertEqual(Counter(row["semantic_by_id"].values()), Counter(run_compat.EXPECTED_TESTS))
                self.assertEqual(len(row["semantic_by_id"]), 5)
                authored = json.loads((RESULTS / "core" / mid / "authored-spec.json").read_text(encoding="utf-8"))
                self.assertEqual(len(authored["tests"]), 5)
                self.assertEqual(authored["baseline"], json.loads((REPO / "examples/declarative-acceptance/acceptance/design-tests.json").read_text(encoding="utf-8"))["baseline"])
                self.assertTrue(all(criteria for criteria in row["criteria"].values()), row["criteria"])
                self.assertTrue(row["core_compatibility_pass"])

    def test_core_cli_stages_distinguish_damage_without_overblocking(self) -> None:
        expected = {
            "initial-test": (0, "PASS", {"total": 5, "pass": 5, "fail": 0, "inconclusive": 0, "error": 0, "skip": 0}),
            "benign-regression": (0, "PASS", {"total": 5, "pass": 5, "fail": 0, "inconclusive": 0, "error": 0, "skip": 0}),
            "damaged-regression": (1, "FAIL", {"total": 5, "pass": 1, "fail": 4, "inconclusive": 0, "error": 0, "skip": 0}),
            "restored-regression": (0, "PASS", {"total": 5, "pass": 5, "fail": 0, "inconclusive": 0, "error": 0, "skip": 0}),
        }
        for mid, row in self.rows.items():
            for stage, (exit_code, overall, counts) in expected.items():
                with self.subTest(vendor=mid, stage=stage):
                    got = row["stages"][stage]
                    self.assertEqual((got["exit_code"], got["overall_status"], got["counts"]), (exit_code, overall, counts))
                    raw = json.loads((RESULTS / "core" / mid / f"{stage}.json").read_text(encoding="utf-8"))
                    self.assertEqual(raw, got["raw_json"])
            damaged = row["stages"]["damaged-regression"]
            by_semantic = {x["semantic"]: (x["status"], x["reason"]) for x in damaged["assertions"]}
            self.assertEqual(by_semantic, {
                "J1_POSITION": ("FAIL", "position_out_of_tolerance"),
                "U1_POSITION": ("PASS", "position_within_tolerance"),
                "GND_WIDTH": ("FAIL", "track_width_below_min"),
                "J1_VCC": ("FAIL", "pad_net_changed"),
                "NO_NEW_FINDINGS": ("FAIL", "new_findings"),
            })
            # No optional AI interpretation was invoked by the core stage runner.
            self.assertNotIn("ai_analysis", json.dumps(row["stages"], ensure_ascii=False))

    def test_frozen_task_report_and_manifest_are_consistent(self) -> None:
        prompt = (BENCH / "prompt.txt").read_bytes()
        self.assertEqual(self.summary["task"]["prompt_sha256"], _sha(prompt))
        self.assertEqual(self.summary["tool"]["version"], "0.4.2")
        self.assertNotIn("--ai-report", (BENCH / "run_compat.py").read_text(encoding="utf-8").replace("no optional AI interpretation", ""))
        lines = (RESULTS / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
        actual = sorted(p.relative_to(RESULTS).as_posix() for p in RESULTS.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
        listed = {}
        for line in lines:
            digest, rel = line.split("  ", 1)
            listed[rel] = digest
        self.assertEqual(sorted(listed), actual)
        for rel, digest in listed.items():
            self.assertEqual(_sha((RESULTS / rel).read_bytes()), digest, rel)
        report = (REPO / "docs" / "MODEL_CORE_COMPATIBILITY.md").read_text(encoding="utf-8")
        for phrase in ("10 家厂商、10 个明确模型，最终 10/10", "没有调用可选 `--ai-report`", "初始 `test`",
                       "破坏性 `regression`", "恢复后 `regression`", "results/responses", "results/core",
                       "不是模型能力排名", "10 家/10 模型/10 次最终核心回应"):
            self.assertIn(phrase, report)
        for vendor in self.rows.values():
            self.assertIn(vendor["requested_model"], report)


if __name__ == "__main__":
    unittest.main()
