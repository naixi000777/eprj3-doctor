"""文档口径一致性回归（评审 P0.1）。

历史归档校验：AI_COMPAT_MATRIX 与 docs/compat-manifest.json 的旧口径保持一致，
manifest 覆盖全部旧 ai-runs 归档且每个 run 可追溯。

当前兼容性入口已改为 docs/MODEL_COMPATIBILITY.md；README/ACCEPTANCE 不再把
历史矩阵数字当作 v0.3.1 的当前结果，而是链接本轮脱敏回执与证据摘要。
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "docs" / "compat-manifest.json"
AI_RUNS = REPO / "docs" / "ai-runs"
LEGACY_DOCS = {"AI_COMPAT_MATRIX": REPO / "docs" / "AI_COMPAT_MATRIX.md"}
LEGACY_ENTRANCES = {
    "README": REPO / "README.md",
    "ACCEPTANCE": REPO / "ACCEPTANCE.md",
}
CURRENT_MODEL_DOC = REPO / "docs" / "MODEL_COMPATIBILITY.md"
CURRENT_MODEL_SUMMARY = REPO / "docs" / "model-runs-v0.3.1" / "summary.json"

# 三入口统一口径短语对应的提取正则。
PATTERNS = {
    "vendors": r"(\d+)\s*家厂商",
    "models": r"(\d+)\s*个模型",
    "total_runs": r"(\d+)\s*组运行",
    "common_benchmark_runs": r"(\d+)\s*组共同基准",
    "extra_model_runs": r"(\d+)\s*组额外模型补充",
}


def _prompt_sha12(messages: list) -> str:
    blob = json.dumps(messages, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:12]


def _load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _all_runs(m: dict) -> list[dict]:
    return [r for v in m["vendors"] for r in v["runs"]]


class DocCountConsistencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = _load_manifest()
        cls.totals = cls.m["totals"]

    def test_manifest_exists_and_schema(self) -> None:
        self.assertTrue(MANIFEST.is_file(), "缺少 docs/compat-manifest.json")
        self.assertEqual(self.m["schema_version"], 1)
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "bcm", REPO / "scripts" / "build_compat_manifest.py"
        )
        bcm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bcm)
        self.assertEqual(self.m["freeze_code_commit"], bcm.FREEZE_CODE_COMMIT)

    def test_legacy_matrix_still_matches_manifest_totals(self) -> None:
        for label, path in LEGACY_DOCS.items():
            text = path.read_text(encoding="utf-8")
            for key, pat in PATTERNS.items():
                with self.subTest(doc=label, metric=key):
                    hits = [int(x) for x in re.findall(pat, text)]
                    self.assertTrue(hits, f"{label} 缺少口径短语 {pat}")
                    for n in hits:
                        self.assertEqual(
                            n, self.totals[key],
                            f"{label} 的 {key}={n} 与 manifest totals={self.totals[key]} 不一致",
                        )

    def test_totals_internal_consistency(self) -> None:
        runs = _all_runs(self.m)
        t = self.totals
        self.assertEqual(t["common_benchmark_runs"] + t["extra_model_runs"], t["total_runs"])
        self.assertEqual(t["total_runs"], len(runs))
        self.assertEqual(t["vendors"], len(self.m["vendors"]))
        self.assertEqual(t["models"], len({r["model"] for r in runs}))
        self.assertEqual(t["common_benchmark_runs"], t["vendors"] * len(self.m["fixtures"]))

    def test_channel_disclosure_official_direct_zero(self) -> None:
        ct = self.m["channel_types"]
        self.assertEqual(ct["official_direct"]["runs"], 0, "官方直连必须如实披露为 0")
        self.assertEqual(ct["official_direct"]["vendors"], [])
        total = sum(c["runs"] for c in ct.values())
        self.assertEqual(total, self.totals["total_runs"])

    def test_matrix_channel_table_counts(self) -> None:
        text = LEGACY_DOCS["AI_COMPAT_MATRIX"].read_text(encoding="utf-8")
        ct = self.m["channel_types"]
        rows = {
            "third_party_openai_compatible_proxy": r"第三方 OpenAI 兼容代理[^\n]*\|\s*(\d+)\s*\|",
            "local_cli_adapter": r"本机 CLI 适配器[^\n]*\|\s*(\d+)\s*\|",
            "official_direct": r"官方直连[^\n]*\|\s*(\d+)\s*\|",
        }
        for key, pat in rows.items():
            with self.subTest(channel=key):
                m = re.search(pat, text)
                self.assertIsNotNone(m, f"矩阵缺少通道类型表行 {key}")
                self.assertEqual(int(m.group(1)), ct[key]["runs"])

    def test_current_docs_use_new_model_evidence_not_legacy_counts(self) -> None:
        root = (REPO / "docs" / "README_DETAILS.md").read_text(encoding="utf-8")
        acc = (REPO / "docs/history/ACCEPTANCE_v0.4.1_release_ledger.md").read_text(encoding="utf-8")
        for label, text in (("README", root), ("ACCEPTANCE", acc)):
            with self.subTest(doc=label):
                self.assertIn("docs/MODEL_COMPATIBILITY.md", text)
                for old_phrase in ("6 家厂商", "26 组运行", "24 组共同基准", "2 组额外模型补充"):
                    self.assertNotIn(old_phrase, text, f"{label} 仍引用旧口径")
                for removed_note in ("第三方网关", "厂商官方认证", "换渠道", "换型"):
                    self.assertNotIn(removed_note, text, f"{label} 仍保留已删除的过程/限定说明")
        self.assertIn("7 家厂商、7 个模型、28 次真实调用核心通过", root)
        # The landing page may reference the core 10/10 compatibility report, never legacy optional-layer call counts.
        landing = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("28 次真实调用", landing)
        if "10/10" in landing:
            self.assertIn("docs/MODEL_CORE_COMPATIBILITY.md", landing)
            self.assertIn("不调用可选 `--ai-report`", landing)
        core_report = (REPO / "docs" / "MODEL_CORE_COMPATIBILITY.md").read_text(encoding="utf-8")
        for phrase in ("10 家厂商、10 个明确模型", "10/10", "没有调用可选 `--ai-report`",
                       "`spec validate`", "`test`", "`regression`", "10 家/10 模型/10 次最终核心回应"):
            self.assertIn(phrase, core_report)
        self.assertTrue(CURRENT_MODEL_DOC.is_file())
        self.assertTrue(CURRENT_MODEL_SUMMARY.is_file())

    def test_current_model_summary_matches_receipts_and_is_honestly_labelled(self) -> None:
        import hashlib

        doc = CURRENT_MODEL_DOC.read_text(encoding="utf-8")
        summary = json.loads(CURRENT_MODEL_SUMMARY.read_text(encoding="utf-8"))
        self.assertEqual(summary["schema_version"], 2)
        self.assertEqual(summary["tool"]["version"], "0.3.1")
        self.assertEqual(summary["tool"]["wheel_sha256"], "2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047")
        self.assertEqual(summary["channel"]["base"], "https://uuapi.io/v1")
        self.assertEqual(summary["channel"]["protocol"], "OpenAI-compatible /chat/completions")
        self.assertEqual(summary["settings"]["temperature"], 0)
        self.assertEqual(summary["settings"]["ai_timeout_seconds"], 240)
        self.assertEqual(summary["settings"]["doctor_request_keys"], ["messages", "model", "temperature"])
        self.assertFalse(summary["settings"]["max_tokens_sent_by_doctor"])
        self.assertEqual(len(summary["vendors"]), 7)
        self.assertEqual(summary["totals"], {
            "vendors_with_four_core_passes": 7, "vendors_listed": 7, "runs_recorded": 28, "runs_core_pass": 28,
            "responses_saved": 28, "reasoning_texts_returned": 8, "runs_with_reasoning_token_count": 16,
        })
        self.assertEqual(len({v["model"] for v in summary["vendors"]}), 7)
        root = CURRENT_MODEL_SUMMARY.parent
        checked = 0
        for line in (root / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
            digest, rel = line.split("  ", 1)
            self.assertEqual(hashlib.sha256((root / rel).read_bytes()).hexdigest(), digest, rel)
            checked += 1
        # 28 raw AI logs + 28 byte-exact final responses + 8 returned reasoning texts + summary.json.
        self.assertEqual(checked, 65)
        self.assertEqual(len(list((root / "responses").iterdir())), 28)
        self.assertEqual(len(list((root / "reasoning").iterdir())), 8)
        notes = []
        prompts_by_fixture = {}
        reasoning_texts = 0
        reasoning_counts = 0
        for v in summary["vendors"]:
            self.assertTrue(v["complete"], v["vendor"])
            self.assertEqual(v["core_tests_passed"], 4)
            self.assertIn(v["model"], doc)
            for r in v["runs"]:
                self.assertEqual(r["overall"], "PASS")
                self.assertEqual(r["requested_model"], r["returned_model"])
                self.assertTrue(r["ai_call_pass"] and r["static_expectation_match"] and r["fact_check_pass"])
                self.assertEqual(r["finish_reason"], "stop")
                self.assertEqual(r["observed_static_exit"], r["expected_static_exit"])
                self.assertEqual(r["coverage_status"], "FULL")
                self.assertEqual(r["ai_timeout_seconds"], 240)
                self.assertEqual(r["request_keys"], ["messages", "model", "temperature"])
                self.assertEqual(r["temperature"], 0)
                self.assertFalse(r["max_tokens_sent_by_doctor"])
                self.assertTrue(r["requested_at_utc"] and r["request_id"] and r["elapsed_seconds"] > 0)
                self.assertTrue((root / r["raw_log"]).is_file())
                log = json.loads((root / r["raw_log"]).read_text(encoding="utf-8"))
                body = log["request_body"]
                self.assertEqual(sorted(body.keys()), ["messages", "model", "temperature"])
                self.assertEqual(body["model"], v["model"])
                self.assertEqual(log["model"], v["model"])
                self.assertEqual(body["temperature"], 0)
                messages_bytes = json.dumps(body["messages"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
                self.assertEqual(hashlib.sha256(messages_bytes).hexdigest(), r["messages_sha256"])
                self.assertEqual(summary["prompt_sha256_per_fixture"][r["fixture"]], r["messages_sha256"])
                prompts_by_fixture.setdefault(r["fixture"], set()).add(r["messages_sha256"])
                rb = log["response_body"]
                self.assertEqual(rb["model"], v["model"])
                self.assertEqual(rb["choices"][0]["finish_reason"], "stop")
                self.assertEqual(r["request_id"], rb["id"])
                self.assertEqual(r["usage"], rb["usage"])
                message_obj = rb["choices"][0]["message"]
                content = message_obj["content"]
                self.assertEqual(hashlib.sha256(content.encode("utf-8")).hexdigest(), r["response_sha256"])
                self.assertEqual((root / r["response_file"]).read_bytes(), content.encode("utf-8"))
                expected_reasoning = v["vendor"] in ("DeepSeek", "MiniMax")
                self.assertEqual(r["reasoning_text_available"], expected_reasoning)
                self.assertEqual(sorted(message_obj.keys()), r["response_message_fields"])
                if expected_reasoning:
                    reasoning_texts += 1
                    field = r["reasoning_text_field"]
                    self.assertIn(field, ("reasoning_content", "reasoning"))
                    reasoning = message_obj[field]
                    self.assertIsInstance(reasoning, str)
                    self.assertTrue(reasoning.strip())
                    self.assertEqual(r["reasoning_text_chars"], len(reasoning))
                    self.assertEqual(r["reasoning_text_sha256"], hashlib.sha256(reasoning.encode("utf-8")).hexdigest())
                    self.assertEqual((root / r["reasoning_file"]).read_bytes(), reasoning.encode("utf-8"))
                    if v["vendor"] == "DeepSeek":
                        self.assertEqual(message_obj["reasoning"], reasoning)
                        self.assertIn("reasoning.text", r["reasoning_details_types_returned"])
                else:
                    self.assertIsNone(r["reasoning_text_field"])
                    self.assertEqual(r["reasoning_text_chars"], 0)
                    self.assertIsNone(r["reasoning_text_sha256"])
                    self.assertIsNone(r["reasoning_file"])
                    self.assertNotIn("reasoning_content", message_obj)
                if r["reasoning_tokens_reported"] is not None:
                    reasoning_counts += 1
                    details = rb["usage"].get("completion_tokens_details") or {}
                    self.assertEqual(r["reasoning_tokens_reported"], details.get("reasoning_tokens"))
                if v["vendor"] in ("OpenAI", "Anthropic"):
                    self.assertIsNotNone(r["reasoning_tokens_reported"])
                if v["vendor"] in ("智谱 GLM", "Moonshot Kimi", "Google"):
                    self.assertIsNone(r["reasoning_tokens_reported"])
                if r["quality_note"] and "未见" not in r["quality_note"] and "未发现" not in r["quality_note"]:
                    notes.append((v["vendor"], r["fixture"], r["quality_note"]))
        self.assertEqual(reasoning_texts, 8)
        self.assertEqual(reasoning_counts, 16)
        self.assertEqual(len(prompts_by_fixture), 4)
        self.assertTrue(all(len(h) == 1 for h in prompts_by_fixture.values()))
        self.assertGreaterEqual(len(notes), 8)
        for model in ("deepseek-v4.1-flash-1214", "glm-5.4", "kimi-k3.1-pro", "minimax-m4", "gpt-5.6", "gemini-3.6-flash", "claude-sonnet-4-5-20250929"):
            self.assertIn(model, doc)
        process = (root / "PROCESS.md").read_text(encoding="utf-8")
        for phrase in ("41.05 / 58.17 / 90.42 / 48.84", "较严格的内容标准可把本组计为部分通过", "逐厂商质量备注", "原始最终回复", "实际返回 `reasoning`"):
            self.assertIn(phrase, doc)
        for phrase in ("相同测试条件", "执行与核验过程", "逐次过程台账", "原始回复与推理字段覆盖", "28 次", "8/28", "16/28"):
            self.assertIn(phrase, process)
        for removed in ("第三方网关", "官方直连", "厂商官方认证", "通道探测", "型号切换", "换渠道", "Haiku", "240.49"):
            self.assertNotIn(removed, doc)


class ManifestCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = _load_manifest()
        cls.runs = _all_runs(cls.m)

    def test_manifest_covers_all_archives(self) -> None:
        archive = {p.relative_to(REPO).as_posix() for p in AI_RUNS.glob("*.json")}
        registered = {r["file"] for r in self.runs}
        self.assertEqual(
            registered, archive,
            f"未登记={sorted(archive - registered)} 幻影={sorted(registered - archive)}",
        )

    def test_every_run_traceable(self) -> None:
        fixtures = set(self.m["fixtures"])
        sha_per_fx = self.m["prompt_sha_per_fixture"]
        for r in self.runs:
            with self.subTest(run=r["file"]):
                self.assertIn(r["fixture"], fixtures)
                self.assertTrue(r["model"], "model 为空")
                self.assertTrue(r["requested_at"], "requested_at 为空")
                self.assertTrue(r["request_id"], "request_id 为空（不可溯源）")
                self.assertIn(r["static_exit"], (0, 1))
                self.assertEqual(r["fact_check"], "OK")
                # prompt_sha 由归档独立重算核对，且与逐 fixture 表一致。
                p = REPO / r["file"]
                self.assertTrue(p.is_file(), f"归档缺失 {r['file']}")
                d = json.loads(p.read_text(encoding="utf-8"))
                recomputed = _prompt_sha12(d["request_body"]["messages"])
                self.assertEqual(r["prompt_sha12"], recomputed)
                self.assertEqual(r["prompt_sha12"], sha_per_fx[r["fixture"]])
                self.assertEqual(r["model"], d["model"])

    def test_prompt_sha_uniform_per_fixture(self) -> None:
        for fx, sha in self.m["prompt_sha_per_fixture"].items():
            shas = {r["prompt_sha12"] for r in self.runs if r["fixture"] == fx}
            self.assertEqual(shas, {sha}, f"fixture {fx} prompt SHA 跨厂商不一致")


if __name__ == "__main__":
    unittest.main()
