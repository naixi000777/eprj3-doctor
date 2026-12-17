"""证据完整性测试（FIX-10）。

两层覆盖：
1. 临时目录负向测试：缺失/篡改/未登记/重复/坏清单、真实清单篡改副本、
   对账账本缺项/原始件损坏、--write 门禁、矩阵悬浮/未登记/缺格/计数/过期行；
2. 真实仓库回归：当前清单、兼容矩阵、31 项对账账本必须通过，当前矩阵与生成器
   全量复算一致，CI 必须实际调用仓库证据门禁（不是只测函数）。
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("verify_evidence", REPO_ROOT / "scripts" / "verify_evidence.py")
ve = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ve)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class EvidenceIntegrityNegativeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.targets = ["ev"]
        (self.repo / "ev").mkdir()
        self.manifest = self.repo / "checksums.sha256"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_manifest(self, entries: list[tuple[str, str]]) -> None:
        self.manifest.write_text("\n".join(f"{d}  {r}" for d, r in entries) + "\n", encoding="utf-8")

    def test_ok(self) -> None:
        f = self.repo / "ev" / "a.txt"
        f.write_text("hello", encoding="utf-8")
        self._write_manifest([(ve.sha256(f), "ev/a.txt")])
        self.assertEqual(ve.evaluate(self.repo, self.manifest, self.targets), [])

    def test_missing(self) -> None:
        self._write_manifest([("deadbeef", "ev/absent.txt")])
        bad = ve.evaluate(self.repo, self.manifest, self.targets)
        self.assertIn("MISSING ev/absent.txt", bad)

    def test_mismatch_tampered(self) -> None:
        f = self.repo / "ev" / "a.txt"
        f.write_text("original", encoding="utf-8")
        self._write_manifest([(ve.sha256(f), "ev/a.txt")])
        f.write_text("TAMPERED", encoding="utf-8")
        bad = ve.evaluate(self.repo, self.manifest, self.targets)
        self.assertIn("MISMATCH ev/a.txt", bad)

    def test_untracked(self) -> None:
        f = self.repo / "ev" / "a.txt"
        f.write_text("hello", encoding="utf-8")
        self._write_manifest([])  # 空清单：文件存在但未登记
        bad = ve.evaluate(self.repo, self.manifest, self.targets)
        self.assertIn("UNTRACKED ev/a.txt", bad)

    def test_duplicate_path(self) -> None:
        f = self.repo / "ev" / "a.txt"
        f.write_text("hello", encoding="utf-8")
        d = ve.sha256(f)
        self._write_manifest([(d, "ev/a.txt"), (d, "ev/a.txt")])
        bad = ve.evaluate(self.repo, self.manifest, self.targets)
        self.assertIn("DUPLICATE_PATH ev/a.txt", bad)

    def test_manifest_absent(self) -> None:
        bad = ve.evaluate(self.repo, self.repo / "no-manifest", self.targets)
        self.assertIn("MANIFEST_ABSENT", bad)

    def test_detect_duplicate_paths_helper(self) -> None:
        self.assertEqual(ve.detect_duplicate_paths(["a", "b", "a", "c", "b"]),
                         ["DUPLICATE_PATH a", "DUPLICATE_PATH b"])
        self.assertEqual(ve.detect_duplicate_paths(["a", "b"]), [])

    def test_regenerable_classification(self) -> None:
        self.assertTrue(ve.is_regenerable("docs/rc2-html-sample/pass.html"))
        self.assertTrue(ve.is_regenerable("docs/rc2-real-projects/case2.json"))
        self.assertTrue(ve.is_regenerable("benchmarks/agent_blind/results/script_simulation/summary.json"))
        self.assertFalse(ve.is_regenerable("docs/rc2-drc-crosscheck/cases/01/drc-raw.json"))
        self.assertFalse(ve.is_regenerable("docs/ai-runs/google-adapter-identity.txt"))
        self.assertFalse(ve.is_regenerable("benchmarks/agent_blind/results/real_agent/task_07.json"))

    def test_malformed_manifest_line_is_reported_not_crashing(self) -> None:
        f = self.repo / "ev" / "a.txt"
        f.write_text("hello", encoding="utf-8")
        self.manifest.write_text("not-a-manifest-line\n", encoding="utf-8")
        bad = ve.evaluate(self.repo, self.manifest, self.targets)
        self.assertTrue(any(x.startswith("MALFORMED_MANIFEST line 1") for x in bad))
        self.assertIn("UNTRACKED ev/a.txt", bad)

    def test_unsafe_path_is_rejected(self) -> None:
        self._write_manifest([("0" * 64, "../outside.txt")])
        bad = ve.evaluate(self.repo, self.manifest, self.targets)
        self.assertTrue(any(x.startswith("UNSAFE_PATH line 1") for x in bad))


class RepositoryEvidenceTest(unittest.TestCase):
    """真实仓库清单/矩阵/对账：直接跑仓库数据，不是只跑函数。"""

    def test_real_manifest_matrix_and_reconciliation_pass(self) -> None:
        checksums, _rels, issues = ve.parse_manifest(ve.MANIFEST)
        self.assertEqual(issues, [], "真实 checksums 清单存在格式/路径问题")
        self.assertEqual(ve.evaluate(REPO_ROOT, ve.MANIFEST, ve.TARGETS), [])
        bad: list[str] = []
        ve.check_matrix(checksums, bad, repo=REPO_ROOT)
        self.assertEqual(bad, [], "真实仓库兼容矩阵未通过")
        self.assertEqual(ve.check_reconciliation(REPO_ROOT), [])

    def test_real_manifest_catches_tampered_file_without_touching_repo(self) -> None:
        """用真实清单+真实受管文件副本验证：改一字节即 MISMATCH，真实证据不被修改。"""
        rel = "docs/ai-runs/glm-5.4-good-board.json"
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / rel
            dst.parent.mkdir(parents=True)
            dst.write_bytes((REPO_ROOT / rel).read_bytes() + b" ")
            # targets=[] 只核对真实清单条目，不把临时目录其它缺件误报为 UNTRACKED。
            bad = ve.evaluate(Path(td), ve.MANIFEST, [])
            self.assertIn(f"MISMATCH {rel}", bad)

    def test_reconciliation_ledger_classification_counts(self) -> None:
        rec = json.loads((REPO_ROOT / "evidence" / "reconciliation.json").read_text(encoding="utf-8"))
        entries = rec["entries"]
        self.assertEqual(len(entries), 31)
        rerun = [e for e in entries if e["category"] == "rc3_rerun_overwrite"]
        redacted = [e for e in entries if e["category"].startswith("redaction_")]
        self.assertEqual(len(rerun), 24)
        self.assertEqual(len(redacted), 7)
        self.assertEqual(len({e["path"] for e in entries}), 31)
        for e in entries:
            self.assertNotEqual(e["old_sha256"], e["new_sha256"])
            self.assertTrue(e["archived_original"].startswith("evidence/archive/"))
            self.assertEqual(len(e["anchor_commit"]), 40)
        self.assertEqual(
            {e["path"].rsplit("/", 1)[-1] for e in redacted},
            {
                "google-adapter-identity.txt",
                "detect.txt",
                "open.txt",
                "run-log.json",
                "after-project.apply-manifest.json",
                "inspector-check-bad.json",
                "inspector-check-good.json",
            },
        )

    def test_current_matrix_records_mixed_run_sets_and_channel_change(self) -> None:
        m = json.loads((REPO_ROOT / "docs" / "compat-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["schema_version"], 1)
        self.assertEqual(
            m["totals"],
            {"vendors": 6, "models": 7, "common_benchmark_runs": 24, "extra_model_runs": 2, "total_runs": 26},
        )
        self.assertEqual(m["run_sets"]["rc2-historical"]["runs"], 14)
        self.assertEqual(m["run_sets"]["rc3-rerun"]["runs"], 12)
        self.assertIn("mixed:rc2=", m["freeze_code_commit"])
        ct = m["channel_types"]
        self.assertEqual(ct["third_party_openai_compatible_proxy"]["runs"], 14)
        self.assertEqual(ct["local_reverse_proxy"]["runs"], 8)
        self.assertEqual(ct["local_reverse_proxy"]["vendors"], ["Moonshot Kimi", "Qwen (Alibaba)"])
        runs = [r for v in m["vendors"] for r in v["runs"]]
        self.assertEqual(len(runs), 26)
        for r in runs:
            p = REPO_ROOT / r["file"]
            self.assertEqual(r["archive_sha256"], ve.sha256(p), r["file"])
            self.assertIn(r["run_set"], ("rc2-historical", "rc3-rerun"))
            if r["run_set"] == "rc3-rerun":
                self.assertEqual(r["freeze_code_commit"], "704abfbb6ad0d63c0f86fd621d5656d3daaf4ee4")
            else:
                self.assertEqual(r["freeze_code_commit"], "c287c768936e2ba87a3ec150c8842e5104a4fb48")

    def test_current_matrix_matches_full_generator_recompute(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "build_compat_manifest_for_test", REPO_ROOT / "scripts" / "build_compat_manifest.py"
        )
        bcm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bcm)
        generated = bcm.build_manifest()
        committed = json.loads((REPO_ROOT / "docs" / "compat-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, generated, "docs/compat-manifest.json 与真实归档重算不一致")

    def test_ci_invokes_repository_evidence_gate(self) -> None:
        ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("python scripts/verify.py --all", ci)
        self.assertIn("run: python scripts/verify.py --all", ci)
        self.assertIn("working-directory: extensions/lceda", ci)
        self.assertIn("npm ci", ci)
        self.assertIn("npm run verify", ci)


class ReconciliationGateTest(unittest.TestCase):
    """对账账本与 --write 门禁：旧哈希必须对应归档原件，新哈希必须对应当前文件。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.rel = "ev/a.txt"
        self.old = b"old evidence bytes\n"
        self.new = b"new evidence bytes\n"
        self.old_sha = _sha(self.old)
        self.new_sha = _sha(self.new)
        self.legacy_rel = "evidence/archive/legacy/checksums.old.sha256"
        self.legacy_bytes = f"{self.old_sha}  {self.rel}\n".encode("utf-8")
        self.archived_rel = "evidence/archive/base/ev/a.txt"
        self.reconciliation = self.repo / "evidence" / "reconciliation.json"
        self.manifest = self.repo / "evidence" / "checksums.sha256"
        (self.repo / self.rel).parent.mkdir(parents=True)
        (self.repo / self.rel).write_bytes(self.new)
        (self.repo / self.archived_rel).parent.mkdir(parents=True)
        (self.repo / self.archived_rel).write_bytes(self.old)
        (self.repo / self.legacy_rel).parent.mkdir(parents=True)
        (self.repo / self.legacy_rel).write_bytes(self.legacy_bytes)
        self.rec = {
            "schema_version": 1,
            "legacy_manifest": {
                "path": self.legacy_rel,
                "sha256": _sha(self.legacy_bytes),
                "source_commit": "a" * 40,
            },
            "entries": [{
                "path": self.rel,
                "category": "test_change",
                "old_sha256": self.old_sha,
                "new_sha256": self.new_sha,
                "archived_original": self.archived_rel,
                "anchor_commit": "a" * 40,
                "explanation": "test fixture",
            }],
        }
        self._save_rec()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _save_rec(self) -> None:
        self.reconciliation.parent.mkdir(parents=True, exist_ok=True)
        self.reconciliation.write_text(json.dumps(self.rec, ensure_ascii=False), encoding="utf-8")

    def _check(self) -> list[str]:
        return ve.check_reconciliation(self.repo, self.reconciliation)

    def _run_write(self) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = ve.write_manifest(self.repo, self.manifest, ["ev"], self.reconciliation)
        return rc, out.getvalue()

    def test_valid_ledger_passes(self) -> None:
        self.assertEqual(self._check(), [])

    def test_missing_entry_is_undocumented_change(self) -> None:
        self.rec["entries"] = []
        self._save_rec()
        bad = self._check()
        self.assertIn(f"RECONCILIATION UNDOCUMENTED_CHANGE {self.rel}", bad)

    def test_current_file_changed_after_ledger(self) -> None:
        (self.repo / self.rel).write_bytes(self.new + b"tamper")
        bad = self._check()
        self.assertIn(f"RECONCILIATION NEW_SHA_MISMATCH {self.rel}", bad)

    def test_archive_original_tampered(self) -> None:
        (self.repo / self.archived_rel).write_bytes(self.old + b"tamper")
        bad = self._check()
        self.assertIn(f"RECONCILIATION ORIGINAL_SHA_MISMATCH {self.rel}", bad)

    def test_archive_original_missing(self) -> None:
        (self.repo / self.archived_rel).unlink()
        bad = self._check()
        self.assertIn(f"RECONCILIATION MISSING_ORIGINAL {self.rel} -> {self.archived_rel}", bad)

    def test_legacy_manifest_digest_bound(self) -> None:
        bad = self._check()
        self.assertEqual(bad, [])
        (self.repo / self.legacy_rel).write_bytes(self.legacy_bytes + b"\n")
        bad = self._check()
        self.assertIn("RECONCILIATION LEGACY_MANIFEST_SHA_MISMATCH", bad)

    def test_write_refuses_unreconciled_change_and_leaves_manifest(self) -> None:
        self.manifest.write_text(f"{self.old_sha}  {self.rel}\n", encoding="utf-8")
        before = self.manifest.read_bytes()
        self.rec["entries"] = []
        self._save_rec()
        rc, out = self._run_write()
        self.assertEqual(rc, 1)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertIn(f"UNDOCUMENTED_CHANGE {self.rel}", out)

    def test_write_refuses_stale_new_sha_in_ledger(self) -> None:
        self.manifest.write_text(f"{self.old_sha}  {self.rel}\n", encoding="utf-8")
        before = self.manifest.read_bytes()
        self.rec["entries"][0]["new_sha256"] = "0" * 64
        self._save_rec()
        rc, out = self._run_write()
        self.assertEqual(rc, 1)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertIn(f"RECONCILIATION_NEW_SHA_MISMATCH {self.rel}", out)

    def test_write_updates_only_after_reconciliation(self) -> None:
        self.manifest.write_text(f"{self.old_sha}  {self.rel}\n", encoding="utf-8")
        rc, out = self._run_write()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.manifest.read_text(encoding="utf-8"), f"{self.new_sha}  {self.rel}\n")
        self.assertIn("reconciliation checked", out)
        self.assertEqual(self._check(), [])


class MatrixNegativeTest(unittest.TestCase):
    """真实矩阵检查函数的结构/元数据负向回归（临时小型仓库，不碰真实证据）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        (self.repo / "docs" / "ai-runs").mkdir(parents=True)
        checksums: dict[str, str] = {}
        vendors = []
        for vendor, model in (("VendorA", "model-a"), ("VendorB", "model-b")):
            runs = []
            for i, fx in enumerate(("fx1", "fx2")):
                rel = f"docs/ai-runs/{model}-{fx}.json"
                messages = [{"role": "user", "content": f"prompt-{fx}"}]
                data = {
                    "model": model,
                    "requested_at": f"2026-12-16T12:0{i}:00+00:00",
                    "request_id": f"req-{model}-{fx}",
                    "request_body": {"messages": messages},
                    "summary": {"error": 0},
                }
                raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
                p = self.repo / rel
                p.write_bytes(raw)
                checksums[rel] = _sha(raw)
                prompt_sha12 = _sha(json.dumps(messages, ensure_ascii=False, sort_keys=True).encode("utf-8"))[:12]
                runs.append({
                    "file": rel, "fixture": fx, "model": model,
                    "requested_at": data["requested_at"], "prompt_sha12": prompt_sha12,
                    "request_id": data["request_id"], "static_exit": 0,
                    "fact_check": "OK", "archive_sha256": checksums[rel],
                })
            vendors.append({"name": vendor, "channel": "x", "models": [model], "runs": runs})
        self.checksums = checksums
        self.m = {
            "schema_version": 1,
            "vendors": vendors,
            "fixtures": ["fx1", "fx2"],
            "totals": {"vendors": 2, "models": 2, "common_benchmark_runs": 4, "extra_model_runs": 0, "total_runs": 4},
        }
        self.manifest = self.repo / "docs" / "compat-manifest.json"
        self.ai_runs = self.repo / "docs" / "ai-runs"
        self._save()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _save(self) -> None:
        self.manifest.write_text(json.dumps(self.m, ensure_ascii=False, indent=2), encoding="utf-8")

    def _bad(self) -> list[str]:
        bad: list[str] = []
        ve.check_matrix(self.checksums, bad, repo=self.repo, compat_manifest=self.manifest, ai_runs=self.ai_runs)
        return bad

    def test_valid_matrix_passes(self) -> None:
        self.assertEqual(self._bad(), [])

    def test_phantom_registered_run(self) -> None:
        rel = self.m["vendors"][0]["runs"][0]["file"]
        (self.repo / rel).unlink()
        bad = self._bad()
        self.assertIn(f"MATRIX PHANTOM_RUN {rel}", bad)
        self.assertIn("MATRIX RUN_COUNT 4 != archive 3", bad)

    def test_unregistered_archive(self) -> None:
        extra = self.ai_runs / "extra.json"
        extra.write_text("{}", encoding="utf-8")
        bad = self._bad()
        self.assertIn("MATRIX UNREGISTERED_RUN docs/ai-runs/extra.json", bad)

    def test_grid_gap(self) -> None:
        first = self.m["vendors"][0]
        dropped = first["runs"].pop()
        self._save()
        bad = self._bad()
        self.assertIn(f"MATRIX GRID_GAP vendor=VendorA missing=['{dropped['fixture']}']", bad)

    def test_duplicate_run_registration(self) -> None:
        first = self.m["vendors"][0]
        rel = first["runs"][0]["file"]
        first["runs"].append(copy.deepcopy(first["runs"][0]))
        self._save()
        bad = self._bad()
        self.assertIn(f"MATRIX DUPLICATE_RUN {rel}", bad)

    def test_duplicate_cell(self) -> None:
        first = self.m["vendors"][0]
        extra = copy.deepcopy(first["runs"][0])
        rel = "docs/ai-runs/duplicate-cell.json"
        src = self.repo / first["runs"][0]["file"]
        (self.repo / rel).write_bytes(src.read_bytes())
        self.checksums[rel] = _sha((self.repo / rel).read_bytes())
        extra["file"] = rel
        extra["archive_sha256"] = self.checksums[rel]
        first["runs"].append(extra)
        self._save()
        bad = self._bad()
        self.assertIn("MATRIX DUPLICATE_CELL vendor=VendorA model=model-a fixture=fx1", bad)

    def test_unknown_fixture(self) -> None:
        run = self.m["vendors"][0]["runs"][0]
        run["fixture"] = "ghost-fixture"
        self._save()
        bad = self._bad()
        self.assertIn(f"MATRIX UNKNOWN_FIXTURE {run['file']} fixture='ghost-fixture'", bad)

    def test_stale_row_metadata_is_detected(self) -> None:
        run = self.m["vendors"][0]["runs"][0]
        run["request_id"] = "old-rc2-request-id"
        run["requested_at"] = "2026-01-01T00:00:00+00:00"
        self._save()
        bad = self._bad()
        self.assertIn(f"MATRIX ROW_MISMATCH {run['file']} field=request_id", bad)
        self.assertIn(f"MATRIX ROW_MISMATCH {run['file']} field=requested_at", bad)

    def test_stale_archive_hash_and_checksum_are_detected(self) -> None:
        run = self.m["vendors"][0]["runs"][0]
        self.checksums[run["file"]] = "0" * 64
        run["archive_sha256"] = "0" * 64
        self._save()
        bad = self._bad()
        self.assertIn(f"MATRIX MISMATCH {run['file']}", bad)
        self.assertIn(f"MATRIX ARCHIVE_HASH_MISMATCH {run['file']}", bad)

    def test_totals_must_recompute_from_rows(self) -> None:
        self.m["totals"]["common_benchmark_runs"] = 1
        self.m["totals"]["total_runs"] = 99
        self.m["totals"]["vendors"] = 9
        self._save()
        bad = self._bad()
        self.assertTrue(any(x.startswith("MATRIX COMMON_COUNT 1 != 4") for x in bad), bad)
        self.assertTrue(any(x.startswith("MATRIX TOTAL_COUNT 99 != 4") for x in bad), bad)
        self.assertTrue(any(x.startswith("MATRIX VENDOR_COUNT 9 != 2") for x in bad), bad)

    def test_duplicate_fixture_and_vendor(self) -> None:
        self.m["fixtures"].append("fx1")
        self.m["vendors"].append(copy.deepcopy(self.m["vendors"][0]))
        self._save()
        bad = self._bad()
        self.assertIn("MATRIX DUPLICATE_FIXTURE fx1", bad)
        self.assertIn("MATRIX DUPLICATE_VENDOR VendorA", bad)


if __name__ == "__main__":
    unittest.main()
