"""v0.2.2 隐私残余：7/7 脱敏前 raw 撤回、脱敏副本独立哈希与 --write 负向回归。

真实仓库测试只核对受管账本、清单、文件存在性与 SHA-256，不读取、打印或恢复已撤回的
原始内容。合成仓库只用自造的私有路径哨兵和脱敏占位符字节，避免测试本身夹带任何旧 raw；
所有路径均使用 pathlib/UTF-8，可在 Windows 与 Linux 上运行。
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
_spec = importlib.util.spec_from_file_location("verify_evidence_v022_privacy", REPO_ROOT / "scripts" / "verify_evidence.py")
ve = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ve)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# 路径与 legacy 旧原件摘要必须保持为脱敏前真实记录的锚，不能被新哈希替换或伪造。
EXPECTED_REDACTIONS = {
    "docs/ai-runs/google-adapter-identity.txt":
        "f9b6327ce484da9c41835cf5643c0fcccae004da2196d78483653b32e661f379",
    "docs/closed-loop/after-project.apply-manifest.json":
        "66f550d6b9ece68ae5d8853fcd1845124fe1a2bc67ac22f836b8db147438bf21",
    "docs/closed-loop/run-log.json":
        "50e5128468595c1f1935de2878fe2ad0e3d47aff5724fce731cb51eac038d0a6",
    "docs/eda-evidence/detect.txt":
        "8d7f059a6882f3f0f7fe15839ced01ad9e8389b0d80fb5f88b229493b2423953",
    "docs/eda-evidence/open.txt":
        "63b40c968128d66adbe5481a31ceb3968b552b2479476b3a6a8abde629876bfd",
    "docs/verify-evidence/inspector-check-bad.json":
        "498e18042e70d785ce9eae39c536242fe978f0729169fcaee44867c605a6e40e",
    "docs/verify-evidence/inspector-check-good.json":
        "f8ce811bace7a7728b5df0c27c4d1c18ed2a5c0cbd64258da2c7fac8b7a6cdfc",
}
REDACTION_PATHS = list(EXPECTED_REDACTIONS)


class RealRepositoryV022PrivacyTest(unittest.TestCase):
    """直接检查真实仓库的 7/7 撤回、原路径缺失、旧摘要锚与当前副本独立哈希。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.rec = json.loads((REPO_ROOT / "evidence" / "reconciliation.json").read_text(encoding="utf-8"))
        cls.entries = cls.rec["entries"]
        cls.by_path = {e["path"]: e for e in cls.entries}
        cls.checksums, cls.rels, cls.manifest_issues = ve.parse_manifest(REPO_ROOT / "evidence" / "checksums.sha256")
        cls.redacted = [e for e in cls.entries if e["category"].startswith("redaction_")]

    def test_exactly_seven_real_redactions_are_all_withheld_with_reason(self) -> None:
        self.assertEqual(len(self.entries), 31)
        self.assertEqual(len(self.redacted), 7)
        self.assertEqual({e["path"] for e in self.redacted}, set(EXPECTED_REDACTIONS))
        self.assertEqual(self.rec["summary"]["publication_redaction"], 7)
        self.assertEqual(self.rec["summary"]["publication_redaction_raw_present"], 0)
        self.assertEqual(self.rec["summary"]["privacy_withheld_originals"], 7)
        for path in REDACTION_PATHS:
            with self.subTest(path=path):
                e = self.by_path[path]
                self.assertIs(e.get("privacy_withheld"), True)
                self.assertIs(e.get("original_bytes_available"), False)
                self.assertIsInstance(e.get("privacy_reason"), str)
                self.assertTrue(e["privacy_reason"].strip())
                self.assertEqual(e["old_sha256"], EXPECTED_REDACTIONS[path])
                self.assertNotEqual(e["old_sha256"], e["new_sha256"])
                self.assertEqual(e["archived_original"], "evidence/archive/pre-publication/" + path)
                self.assertTrue(e.get("path_only_verified") is True)
                self.assertTrue(e.get("explanation", "").strip())
                self.assertEqual(len(e["anchor_commit"]), 40)
        withheld = [e for e in self.entries if e.get("privacy_withheld") is True]
        self.assertEqual(len(withheld), 7)
        self.assertEqual({e["path"] for e in withheld}, set(REDACTION_PATHS))
        # 其余 24 条是 RC3 重跑原件，不允许混入隐私豁免。
        rest = [e for e in self.entries if e["path"] not in EXPECTED_REDACTIONS]
        self.assertEqual(len(rest), 24)
        self.assertTrue(all(e["category"] == "rc3_rerun_overwrite" for e in rest))
        self.assertTrue(all("privacy_withheld" not in e for e in rest))

    def test_withheld_raws_absent_from_tree_manifest_and_managed_digests(self) -> None:
        self.assertEqual(self.manifest_issues, [])
        self.assertEqual(len(self.rels), 239)
        self.assertEqual(len(set(self.rels)), 239)
        self.assertEqual(len(self.checksums), 239)
        self.assertEqual(len(self.rec["entries"]), 31)
        withheld_old_digests = {e["old_sha256"]: e for e in self.redacted}
        managed_digests = {
            ve.sha256(p): p.relative_to(REPO_ROOT).as_posix()
            for p in ve.iter_files(REPO_ROOT, ve.TARGETS)
        }
        for path in REDACTION_PATHS:
            with self.subTest(path=path):
                e = self.by_path[path]
                raw_rel = e["archived_original"]
                raw = REPO_ROOT / raw_rel
                self.assertFalse(raw.exists(), "withheld 原路径不得存在于当前树")
                self.assertFalse(raw.is_symlink(), "withheld 原路径不得以 symlink 残留")
                self.assertNotIn(raw_rel, self.checksums, "withheld raw 不得登记在当前清单")
                self.assertNotIn(e["old_sha256"], managed_digests, "旧原件摘要不得匹配任何受管当前文件")
                current = REPO_ROOT / path
                self.assertTrue(current.is_file())
                self.assertEqual(ve.sha256(current), e["new_sha256"])
                self.assertEqual(self.checksums[path], e["new_sha256"], "脱敏副本须单独绑定 new_sha256")
                self.assertNotEqual(self.checksums[path], e["old_sha256"])
                self.assertNotEqual(ve.sha256(current), e["old_sha256"])
        self.assertEqual(set(withheld_old_digests), {e["old_sha256"] for e in self.redacted})
        archive_files = [p for p in (REPO_ROOT / "evidence" / "archive").rglob("*") if p.is_file()]
        self.assertEqual(len(archive_files), 28)  # 24 个 RC3 前原件 + 2 个 legacy 文件 + .gitattributes + 1 个已修复回执的旧坏字节

    def test_real_repository_passes_file_gate_and_reconciliation(self) -> None:
        self.assertEqual(ve.evaluate(REPO_ROOT, REPO_ROOT / "evidence" / "checksums.sha256", ve.TARGETS), [])
        self.assertEqual(ve.check_reconciliation(REPO_ROOT, REPO_ROOT / "evidence" / "reconciliation.json"), [])


class _PrivacyFixture:
    """在临时目录中搭建与真实撤回同形的七项合成证据；旧字节完全自造。"""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.reconciliation = root / "evidence" / "reconciliation.json"
        self.manifest = root / "evidence" / "checksums.sha256"
        legacy_rel = "evidence/archive/legacy/checksums.synthetic.sha256"
        legacy_file = root / legacy_rel
        legacy_file.parent.mkdir(parents=True)
        self.old_bytes: dict[str, bytes] = {}
        self.new_bytes: dict[str, bytes] = {}
        self.raw_rel: dict[str, str] = {}
        entries = []
        legacy_lines = []
        for i, current_rel in enumerate(REDACTION_PATHS):
            old = (
                f"SYNTHETIC-WITHHELD-RAW-{i}\n"
                f"private machine path sentinel <UNREDACTED-HOME-{i}>\\private-workspace\\{i}\n"
            ).encode("utf-8")
            new = f"SYNTHETIC-REDACTED-CURRENT-{i}\nprivate machine path sentinel <workspace>/safe/{i}\n".encode("utf-8")
            current = root / current_rel
            current.parent.mkdir(parents=True, exist_ok=True)
            current.write_bytes(new)
            raw_rel = "evidence/archive/pre-publication/" + current_rel
            self.old_bytes[current_rel] = old
            self.new_bytes[current_rel] = new
            self.raw_rel[current_rel] = raw_rel
            legacy_lines.append(f"{_sha(old)}  {current_rel}")
            entries.append({
                "path": current_rel,
                "category": "redaction_synthetic_path",
                "old_sha256": _sha(old),
                "new_sha256": _sha(new),
                "archived_original": raw_rel,
                "anchor_commit": "a" * 40,
                "explanation": "synthetic fixture: only a machine path was replaced",
                "path_only_verified": True,
                "privacy_withheld": True,
                "original_bytes_available": False,
                "privacy_reason": f"synthetic fixture {i}: raw contains a private machine path",
            })
        self.legacy_rel = legacy_rel
        legacy_bytes = ("\n".join(legacy_lines) + "\n").encode("utf-8")
        legacy_file.write_bytes(legacy_bytes)
        self.rec = {
            "schema_version": 1,
            "legacy_manifest": {
                "path": legacy_rel,
                "sha256": _sha(legacy_bytes),
                "source_commit": "b" * 40,
            },
            "entries": entries,
        }
        self.save_rec()
        # 模拟 v0.2.1 末态：当前清单仍登记 7 行 withheld raw，但磁盘上即将撤回的原路径不存在。
        stale = []
        for current_rel in REDACTION_PATHS:
            stale.append(f"{_sha(self.new_bytes[current_rel])}  {current_rel}")
        for current_rel in REDACTION_PATHS:
            stale.append(f"{_sha(self.old_bytes[current_rel])}  {self.raw_rel[current_rel]}")
        stale.append(f"{_sha(legacy_bytes)}  {legacy_rel}")
        self.stale_manifest = ("\n".join(stale) + "\n").encode("utf-8")
        self.manifest.write_bytes(self.stale_manifest)

    def save_rec(self) -> None:
        self.reconciliation.parent.mkdir(parents=True, exist_ok=True)
        self.reconciliation.write_text(json.dumps(self.rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    def entry(self, current_rel: str) -> dict:
        return next(e for e in self.rec["entries"] if e["path"] == current_rel)

    def check(self) -> list[str]:
        return ve.check_reconciliation(self.root, self.reconciliation)

    def raw(self, current_rel: str) -> Path:
        return self.root / self.raw_rel[current_rel]

    def run_write(self) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = ve.write_manifest(self.root, self.manifest, None, self.reconciliation)
        return rc, out.getvalue()


class V022PrivacyNegativeTest(unittest.TestCase):
    """七条路径逐项负向：任何原路径重现、原件可用、缺 reason 都失败；--write 不绕过。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.fx = _PrivacyFixture(self.root)
        self.addCleanup(self._tmp.cleanup)

    def _assert_clean(self) -> None:
        self.assertEqual(self.fx.check(), [])

    def test_synthetic_clean_withdrawal_and_separately_registered_redacted_copies_pass(self) -> None:
        self._assert_clean()
        for current_rel in REDACTION_PATHS:
            with self.subTest(path=current_rel):
                current = self.root / current_rel
                self.assertEqual(current.read_bytes(), self.fx.new_bytes[current_rel])
                self.assertEqual(ve.sha256(current), self.fx.entry(current_rel)["new_sha256"])
                self.assertNotEqual(ve.sha256(current), self.fx.entry(current_rel)["old_sha256"])
                self.assertFalse(self.fx.raw(current_rel).exists())

    def test_every_withheld_raw_path_reappearing_fails_even_with_identical_or_other_bytes(self) -> None:
        for current_rel in REDACTION_PATHS:
            raw_rel = self.fx.raw_rel[current_rel]
            raw = self.fx.raw(current_rel)
            raw.parent.mkdir(parents=True, exist_ok=True)
            for label, payload in (("identical", self.fx.old_bytes[current_rel]), ("different", b"replacement bytes\n")):
                with self.subTest(path=current_rel, mode=label):
                    raw.write_bytes(payload)
                    try:
                        bad = self.fx.check()
                        self.assertIn(f"RECONCILIATION PRIVACY_WITHHELD_BUT_PRESENT {current_rel} -> {raw_rel}", bad)
                        if label == "identical":
                            # 即使路径/字节就是旧原件，也额外由摘要扫描命中，绝不放行。
                            self.assertIn(
                                f"RECONCILIATION PRIVACY_ORIGINAL_BYTES_PRESENT {current_rel} -> {raw_rel}", bad
                            )
                        else:
                            self.assertIn(f"RECONCILIATION ORIGINAL_SHA_MISMATCH {current_rel}", bad)
                    finally:
                        raw.unlink()
            # 连目录（不需要任何真实 raw 字节）占据原路径也必须失败。
            raw.mkdir(parents=True, exist_ok=True)
            try:
                bad = self.fx.check()
                self.assertIn(f"RECONCILIATION PRIVACY_WITHHELD_BUT_PRESENT {current_rel} -> {raw_rel}", bad)
            finally:
                raw.rmdir()

    def test_withheld_flags_cannot_be_stripped_to_reintroduce_raw_as_normal_archive(self) -> None:
        """仅删隐私元数据、保留 hash 正确的 raw，不能把 redaction_* 洗成普通历史原件。"""
        for current_rel in REDACTION_PATHS:
            with self.subTest(path=current_rel):
                original_entry = copy.deepcopy(self.fx.entry(current_rel))
                entry = copy.deepcopy(original_entry)
                raw = self.fx.raw(current_rel)
                raw.parent.mkdir(parents=True, exist_ok=True)
                raw.write_bytes(self.fx.old_bytes[current_rel])
                for key in ("privacy_withheld", "original_bytes_available", "privacy_reason"):
                    entry.pop(key, None)
                idx = next(i for i, e in enumerate(self.fx.rec["entries"]) if e["path"] == current_rel)
                self.fx.rec["entries"][idx] = entry
                self.fx.save_rec()
                try:
                    bad = self.fx.check()
                    self.assertIn(f"RECONCILIATION PRIVACY_WITHHELD_REQUIRED {current_rel}", bad)
                    self.assertNotIn(f"RECONCILIATION ORIGINAL_SHA_MISMATCH {current_rel}", bad)
                    self.fx.manifest.write_bytes(self.fx.stale_manifest)
                    rc, out = self.fx.run_write()
                    self.assertEqual(rc, 1, out)
                    self.assertIn(f"RECONCILIATION PRIVACY_WITHHELD_REQUIRED {current_rel}", out)
                    self.assertEqual(self.fx.manifest.read_bytes(), self.fx.stale_manifest)
                finally:
                    self.fx.rec["entries"][idx] = original_entry
                    self.fx.save_rec()
                    raw.unlink()

    def test_every_withheld_original_digest_copied_to_another_managed_path_fails(self) -> None:
        decoys = []
        for i, current_rel in enumerate(REDACTION_PATHS):
            decoy = self.root / "docs" / "eda-evidence" / f"renamed-withheld-{i}.bin"
            decoy.parent.mkdir(parents=True, exist_ok=True)
            decoy.write_bytes(self.fx.old_bytes[current_rel])
            decoys.append((decoy, current_rel))
        bad = self.fx.check()
        for decoy, current_rel in decoys:
            with self.subTest(path=current_rel):
                decoy_rel = decoy.relative_to(self.root).as_posix()
                self.assertIn(
                    f"RECONCILIATION PRIVACY_ORIGINAL_BYTES_PRESENT {current_rel} -> {decoy_rel}", bad
                )
        for decoy, _ in decoys:
            decoy.unlink()

    def test_every_withheld_entry_requires_original_bytes_available_false(self) -> None:
        for current_rel in REDACTION_PATHS:
            original = copy.deepcopy(self.fx.entry(current_rel))
            for label, bad_value in (("true", True), ("missing", None), ("string", "false"), ("zero", 0)):
                with self.subTest(path=current_rel, value=label):
                    entry = copy.deepcopy(original)
                    if bad_value is None:
                        entry.pop("original_bytes_available", None)
                    else:
                        entry["original_bytes_available"] = bad_value
                    self.fx.rec["entries"][self.fx.rec["entries"].index(self.fx.entry(current_rel))] = entry
                    self.fx.save_rec()
                    bad = self.fx.check()
                    self.assertIn(
                        f"RECONCILIATION PRIVACY_FLAG_INVALID {current_rel} original_bytes_available", bad
                    )
            self.fx.rec["entries"][self.fx.rec["entries"].index(self.fx.entry(current_rel))] = original
            self.fx.save_rec()

    def test_every_withheld_entry_requires_nonempty_privacy_reason(self) -> None:
        for current_rel in REDACTION_PATHS:
            original = copy.deepcopy(self.fx.entry(current_rel))
            for label, bad_value in (("empty", ""), ("spaces", "   "), ("missing", None), ("nonstring", 123)):
                with self.subTest(path=current_rel, value=label):
                    entry = copy.deepcopy(original)
                    if bad_value is None:
                        entry.pop("privacy_reason", None)
                    else:
                        entry["privacy_reason"] = bad_value
                    self.fx.rec["entries"][self.fx.rec["entries"].index(self.fx.entry(current_rel))] = entry
                    self.fx.save_rec()
                    bad = self.fx.check()
                    self.assertIn(f"RECONCILIATION PRIVACY_REASON_MISSING {current_rel}", bad)
            self.fx.rec["entries"][self.fx.rec["entries"].index(self.fx.entry(current_rel))] = original
            self.fx.save_rec()

    def test_every_withheld_entry_requires_boolean_true_privacy_flag(self) -> None:
        for current_rel in REDACTION_PATHS:
            original = copy.deepcopy(self.fx.entry(current_rel))
            for label, bad_value in (("false", False), ("missing", None), ("string", "true"), ("integer", 1)):
                with self.subTest(path=current_rel, value=label):
                    entry = copy.deepcopy(original)
                    if bad_value is None:
                        entry.pop("privacy_withheld", None)
                    else:
                        entry["privacy_withheld"] = bad_value
                    idx = next(i for i, e in enumerate(self.fx.rec["entries"]) if e["path"] == current_rel)
                    self.fx.rec["entries"][idx] = entry
                    self.fx.save_rec()
                    bad = self.fx.check()
                    raw_rel = self.fx.raw_rel[current_rel]
                    if bad_value in (False, None):
                        self.assertIn(f"RECONCILIATION PRIVACY_FLAG_INVALID {current_rel} original_bytes_available", bad)
                    else:
                        self.assertIn(f"RECONCILIATION PRIVACY_FLAG_INVALID {current_rel} privacy_withheld", bad)
                    self.assertIn(f"RECONCILIATION MISSING_ORIGINAL {current_rel} -> {raw_rel}", bad)
            self.fx.rec["entries"][self.fx.rec["entries"].index(self.fx.entry(current_rel))] = original
            self.fx.save_rec()

    def test_every_redacted_current_copy_is_hash_bound_separately_from_old_anchor(self) -> None:
        for current_rel in REDACTION_PATHS:
            current = self.root / current_rel
            original = current.read_bytes()
            try:
                with self.subTest(path=current_rel):
                    current.write_bytes(original + b"tampered")
                    bad = self.fx.check()
                    self.assertIn(f"RECONCILIATION NEW_SHA_MISMATCH {current_rel}", bad)
                    # 原始摘要锚不随脱敏副本变化，旧哈希不能冒充当前哈希。
                    self.assertEqual(self.fx.entry(current_rel)["old_sha256"], _sha(self.fx.old_bytes[current_rel]))
            finally:
                current.write_bytes(original)

    def test_write_refuses_tampered_redacted_copy_and_keeps_manifest_and_ledger_anchor(self) -> None:
        for current_rel in REDACTION_PATHS:
            with self.subTest(path=current_rel):
                current = self.root / current_rel
                original = current.read_bytes()
                self.fx.manifest.write_bytes(self.fx.stale_manifest)
                try:
                    current.write_bytes(original + b"tampered")
                    rc, out = self.fx.run_write()
                    self.assertEqual(rc, 1, out)
                    self.assertIn(f"RECONCILIATION NEW_SHA_MISMATCH {current_rel}", out)
                    self.assertEqual(self.fx.manifest.read_bytes(), self.fx.stale_manifest)
                    self.assertEqual(self.fx.entry(current_rel)["old_sha256"], _sha(self.fx.old_bytes[current_rel]))
                finally:
                    current.write_bytes(original)

    def test_write_removes_only_the_seven_withheld_raw_lines_and_keeps_redacted_bindings(self) -> None:
        rc, out = self.fx.run_write()
        self.assertEqual(rc, 0, out)
        self.assertIn("reconciliation checked", out)
        checksums, rels, issues = ve.parse_manifest(self.fx.manifest)
        self.assertEqual(issues, [])
        self.assertEqual(len(rels), len(set(rels)))
        for current_rel in REDACTION_PATHS:
            with self.subTest(path=current_rel):
                self.assertEqual(checksums[current_rel], _sha(self.fx.new_bytes[current_rel]))
                self.assertNotIn(self.fx.raw_rel[current_rel], checksums)
                self.assertFalse(self.fx.raw(current_rel).exists())
        self.assertEqual(checksums[self.fx.legacy_rel], _sha((self.root / self.fx.legacy_rel).read_bytes()))
        self.assertEqual(ve.evaluate(self.root, self.fx.manifest, ve.TARGETS), [])
        self.assertEqual(self.fx.check(), [])
        # 已对账后再跑 --write 幂等，不引入 raw，也不改脱敏副本。
        before = self.fx.manifest.read_bytes()
        rc, out = self.fx.run_write()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.fx.manifest.read_bytes(), before)

    def test_write_refuses_when_any_withheld_path_reappears_and_leaves_manifest_unchanged(self) -> None:
        for current_rel in REDACTION_PATHS:
            with self.subTest(path=current_rel):
                self.fx.manifest.write_bytes(self.fx.stale_manifest)
                raw = self.fx.raw(current_rel)
                raw.parent.mkdir(parents=True, exist_ok=True)
                raw.write_bytes(self.fx.old_bytes[current_rel])
                try:
                    rc, out = self.fx.run_write()
                    self.assertEqual(rc, 1, out)
                    self.assertIn(
                        f"RECONCILIATION PRIVACY_WITHHELD_BUT_PRESENT {current_rel} -> {self.fx.raw_rel[current_rel]}", out
                    )
                    self.assertEqual(self.fx.manifest.read_bytes(), self.fx.stale_manifest)
                finally:
                    raw.unlink()

    def test_write_refuses_when_withheld_original_bytes_moved_into_managed_tree(self) -> None:
        decoy = self.root / "docs" / "eda-evidence" / "renamed-withheld.bin"
        decoy.parent.mkdir(parents=True, exist_ok=True)
        current_rel = REDACTION_PATHS[0]
        decoy.write_bytes(self.fx.old_bytes[current_rel])
        try:
            rc, out = self.fx.run_write()
            self.assertEqual(rc, 1, out)
            self.assertIn(
                f"RECONCILIATION PRIVACY_ORIGINAL_BYTES_PRESENT {current_rel} -> {decoy.relative_to(self.root).as_posix()}",
                out,
            )
            self.assertEqual(self.fx.manifest.read_bytes(), self.fx.stale_manifest)
        finally:
            decoy.unlink()

    def test_write_refuses_available_true_or_missing_reason_without_touching_manifest(self) -> None:
        for current_rel in REDACTION_PATHS:
            original = copy.deepcopy(self.fx.entry(current_rel))
            changes = (
                ("available_true", "original_bytes_available", True,
                 f"RECONCILIATION PRIVACY_FLAG_INVALID {current_rel} original_bytes_available"),
                ("available_missing", "original_bytes_available", None,
                 f"RECONCILIATION PRIVACY_FLAG_INVALID {current_rel} original_bytes_available"),
                ("reason_removed", "privacy_reason", None,
                 f"RECONCILIATION PRIVACY_REASON_MISSING {current_rel}"),
                ("reason_blank", "privacy_reason", "   ",
                 f"RECONCILIATION PRIVACY_REASON_MISSING {current_rel}"),
            )
            for label, key, value, expected in changes:
                with self.subTest(path=current_rel, mode=label):
                    self.fx.manifest.write_bytes(self.fx.stale_manifest)
                    entry = copy.deepcopy(original)
                    if value is None:
                        entry.pop(key, None)
                    else:
                        entry[key] = value
                    idx = next(i for i, e in enumerate(self.fx.rec["entries"]) if e["path"] == current_rel)
                    self.fx.rec["entries"][idx] = entry
                    self.fx.save_rec()
                    rc, out = self.fx.run_write()
                    self.assertEqual(rc, 1, out)
                    self.assertIn(expected, out)
                    self.assertEqual(self.fx.manifest.read_bytes(), self.fx.stale_manifest)
            idx = next(i for i, e in enumerate(self.fx.rec["entries"]) if e["path"] == current_rel)
            self.fx.rec["entries"][idx] = original
            self.fx.save_rec()

    def test_pending_removal_helper_itself_requires_nonempty_reason(self) -> None:
        current_rel = REDACTION_PATHS[0]
        raw_rel = self.fx.raw_rel[current_rel]
        old = self.fx.entry(current_rel)["old_sha256"]
        for reason in (None, "", "   ", 123):
            with self.subTest(reason=reason):
                entry = copy.deepcopy(self.fx.entry(current_rel))
                if reason is None:
                    entry.pop("privacy_reason", None)
                else:
                    entry["privacy_reason"] = reason
                issues = ve._pending_manifest_changes({raw_rel: old}, {}, [entry])
                self.assertTrue(any(x.startswith(f"DELETION_NOT_SUPPORTED {raw_rel}") for x in issues), issues)
        valid = copy.deepcopy(self.fx.entry(current_rel))
        self.assertEqual(ve._pending_manifest_changes({raw_rel: old}, {}, [valid]), [])


if __name__ == "__main__":
    unittest.main()
