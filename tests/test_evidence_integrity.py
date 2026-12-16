"""RC2 P0-2：证据完整性负向测试（缺失/篡改/未登记/重复路径/分类）。

用临时目录构造受管证据与清单，验证 verify_evidence.evaluate 的负向检出能力，
不触碰仓库真实证据。
"""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("verify_evidence", REPO_ROOT / "scripts" / "verify_evidence.py")
ve = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ve)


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


if __name__ == "__main__":
    unittest.main()