"""文档口径一致性回归（评审 P0.1）。

断言 README / ACCEPTANCE / AI_COMPAT_MATRIX 三入口的厂商数/模型数/运行数与
docs/compat-manifest.json 的 totals 完全一致；manifest 覆盖全部 ai-runs 归档（无未登记）；
每个 run 可追溯 fixture/model/时间/prompt_sha（prompt_sha 由归档独立重算核对）。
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
DOCS = {
    "README": REPO / "README.md",
    "ACCEPTANCE": REPO / "ACCEPTANCE.md",
    "AI_COMPAT_MATRIX": REPO / "docs" / "AI_COMPAT_MATRIX.md",
}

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

    def test_three_entries_match_manifest_totals(self) -> None:
        for label, path in DOCS.items():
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
        text = DOCS["AI_COMPAT_MATRIX"].read_text(encoding="utf-8")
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
