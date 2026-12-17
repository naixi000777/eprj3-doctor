"""v0.2.2 整改候选文档真值、许可/隐私门禁与历史 v0.2.1 边界回归。

第一阶段：v0.2.2 仅为整改候选，不预称 tag/Release/最终资产/最终全量或托管 CI；
v0.2.1 已发布资产/验证与遗留风险作为冻结历史保留；当前树许可台账与 7/7 隐私撤回
按真实 evidence 数据核对，不放宽或删除旧隐私/历史边界断言。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
V021_ASSETS = {
    "wheel": "f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5",
    "windows": "815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f",
    "extension": "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38",
    "source": "717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c",
    "sums": "31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b",
}
V021_COMMIT = "36d5e0d5917a20dbd5409f51c18d130006722a7e"
V021_TAG_OBJECT = "1b4d4466b84b86e3429f8a019403856fb42d9b46"
V021_URL = "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1"
REDACTION_PATHS = (
    "docs/ai-runs/google-adapter-identity.txt",
    "docs/closed-loop/after-project.apply-manifest.json",
    "docs/closed-loop/run-log.json",
    "docs/eda-evidence/detect.txt",
    "docs/eda-evidence/open.txt",
    "docs/verify-evidence/inspector-check-bad.json",
    "docs/verify-evidence/inspector-check-good.json",
)


def read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class V022CurrentCandidateDocsTests(unittest.TestCase):
    def test_candidate_is_in_progress_and_unreleased(self) -> None:
        status = read("docs/RELEASE_STATUS.md")
        notes = read("docs/RELEASE_NOTES.md")
        acc = read("ACCEPTANCE.md")
        readme = read("README.md")
        self.assertEqual(status.splitlines()[0], "# 当前发布与证据状态（v0.2.2 整改候选，尚未发布）")
        self.assertIn("v0.2.2 整改与候选发行说明（unsigned prerelease 草案，尚未发布）", notes.splitlines()[0])
        self.assertIn("v0.2.2 整改候选验收台账（unsigned prerelease 草案，尚未发布）", acc.splitlines()[0])
        for text in (status, notes, acc, readme):
            self.assertIn("v0.2.2", text)
            self.assertIn("尚未发布", text)
            for stale in ("v0.2.2 已作为 unsigned prerelease 发布", "v0.2.2 公开发行",
                          "v0.2.2 公开发行说明（unsigned prerelease）", "<PUBLISH_COMMIT>",
                          "v0.2.2 已通过最终全量", "<WHEEL_SHA256>"):
                self.assertNotIn(stale, text)
        self.assertIn("**尚无** `v0.2.2` tag", notes)
        self.assertIn("尚未打 `v0.2.2` tag", status)
        self.assertIn("尚无 `v0.2.2` tag", acc)
        self.assertIn("尚无 `v0.2.2` tag", readme)
        self.assertIn("待 lead", status)
        self.assertIn("待 lead 冻结/发布后回填", acc)
        self.assertIn("不预称", readme + status + acc + notes)

    def test_static_version_and_stable_wheel_readme(self) -> None:
        pyproject = read("pyproject.toml")
        self.assertRegex(pyproject, r'(?m)^version = "0\.2\.2"$')
        self.assertRegex(pyproject, r'(?m)^readme = "packaging/PYPI_README\.md"$')
        self.assertRegex(read("src/eprj3_doctor/__init__.py"), r'(?m)^__version__ = "0\.2\.2"$')
        stable = read("packaging/PYPI_README.md")
        self.assertTrue(stable.startswith("# EPRJ3 Doctor\n"))
        for heading in ("## 主要能力", "## 安装", "## 基本用法", "## 兼容性",
                        "## 安全边界与已知限制", "## 项目链接", "## 许可证"):
            self.assertIn(heading, stable)
        for temporal in ("尚未发布", "尚未", "当前阶段", "发布状态", "待发布", "草案", "v0.2.1"):
            self.assertNotIn(temporal, stable)
        status = read("docs/RELEASE_STATUS.md")
        notes = read("docs/RELEASE_NOTES.md")
        readme = read("README.md")
        acc = read("ACCEPTANCE.md")
        for text in (status, notes, readme, acc):
            self.assertIn("packaging/PYPI_README.md", text)
            self.assertIn("v0.2.1", text)
            self.assertIn("不改", text)
        self.assertIn("旧 v0.2.1 wheel 不改", status)
        self.assertIn("构建时冻结的预发布草案", status)
        self.assertIn("旧 v0.2.1 wheel 不改", notes)
        self.assertIn("v0.2.2 实际 wheel/METADATA/CLI", status)
        # CANDIDATE 由打包代理维护，只核对当前文档如实引用其发布口径、不声称已构建。
        candidate = read("packaging/windows/docs/CANDIDATE.txt")
        self.assertIn("EPRJ3 Doctor Studio 0.2.2", candidate)
        self.assertNotIn("0.2.1", candidate)
        self.assertIn("尚无 v0.2.2 构建资产或最终 SHA256/CI 结果", status)

    def test_n01_c09_p2_scope_is_documented_without_final_pass_claims(self) -> None:
        for rel in ("docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md", "ACCEPTANCE.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("N-01", "baseline", "外部锚", "runtime", "14 项",
                               "baseline_full_anchor_required", "config_changed"):
                    self.assertIn(phrase, text)
                for phrase in ("C-R09", "multiset mismatch", "9 项", "INCONCLUSIVE"):
                    self.assertIn(phrase, text)
                for phrase in ("v4", "raw_board_uuid", "非有限", "snapshot_semantic_inconsistency"):
                    self.assertIn(phrase, text)
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("`baseline[\"snapshot\"]`", status)
        self.assertIn("运行时 `before_ir` 仅诊断", status)
        self.assertIn("tests/test_v022_baseline_trust.py", status)
        self.assertIn("tests/test_v022_pin_classification.py", status)
        self.assertIn("最终结果以冻结复跑为准", status)
        self.assertNotIn("v0.2.2 全量 PASS", status)

    def test_model_real_signature_and_external_boundaries_retained(self) -> None:
        for rel in ("README.md", "ACCEPTANCE.md", "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("未重测模型", "不等同任何厂商官方认证", "Project REAL",
                               "不可全量复现", "正式最终 JSON", "待产出"):
                    self.assertIn(phrase, text)
                self.assertIn("unsigned prerelease", text)
                self.assertRegex(text, r"签名不(作为|在|列为|列在)")
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("v0.2.2 均未重测模型", status)
        self.assertIn("T03/T06", status)
        self.assertIn("真实 EDA 客户端 v0.3.2 复验未执行", read("docs/RELEASE_NOTES.md"))
        self.assertIn("独立干净 Windows 10/11 VM", status)
        self.assertIn("FIX40 视频简介未改", status)


class V022LicensingAndProvenanceDocsTests(unittest.TestCase):
    def test_machine_ledger_and_current_tree_scan_are_real(self) -> None:
        ledger = json.loads(read("evidence/license_fixture_audit.json"))
        summary = ledger["scan_summary"]
        self.assertEqual(summary["files_scanned"], 1116)
        self.assertEqual(summary["unresolved_total"], 0)
        self.assertEqual(summary["unresolved_identical"], 0)
        self.assertEqual(summary["unresolved_modified_same_origin"], 0)
        self.assertEqual(summary["approved_root_count"], 12)
        self.assertEqual(summary["first_party_root_count"], 5)
        self.assertEqual(len(ledger["approved_roots"]), 12)
        self.assertEqual(len(ledger["first_party_roots"]), 5)
        roots = set(ledger["approved_roots"])
        expected_approved = {
            "tests/fixtures/typec-breath-led", "tests/fixtures/mit-example",
            "tests/fixtures/good-board", "tests/fixtures/dfm-annular",
            "tests/fixtures/dfm-clearance", "tests/fixtures/dfm-testpoint",
            "tests/fixtures/sch-pcb-mismatch", "tests/fixtures/silk-over-pad",
            "tests/fixtures/no-outline", "tests/fixtures/dup-refdes",
            "tests/fixtures/floating-net", "tests/fixtures/multiboard-scope",
        }
        self.assertEqual(roots, expected_approved)
        first_party = {x["root"] for x in ledger["first_party_roots"]}
        self.assertEqual(first_party, {
            "tests/fixtures/drc-cases", "tests/fixtures/client-native-minimal",
            "tests/fixtures/nc-minimal", "tests/fixtures/real-boundary-fragmented-outline",
            "tests/fixtures/real-boundary-malformed-fields",
        })
        self.assertTrue((REPO / "evidence/license_legacy_blocklist.json").is_file())
        for rel in sorted(roots):
            self.assertTrue((REPO / rel / "NOTICE.md").is_file(), rel)
            notice = read(rel + "/NOTICE.md")
            self.assertIn("MIT", notice)
            if rel not in ("tests/fixtures/typec-breath-led", "tests/fixtures/mit-example"):
                self.assertIn("SPDX-License-Identifier", notice)
        self.assertFalse((REPO / "tests/fixtures/eprj3-example").exists())
        self.assertTrue((REPO / "scripts/build_synthetic_fixtures.py").is_file())
        self.assertTrue((REPO / "scripts/verify_provenance.py").is_file())

    def test_docs_describe_current_tree_migration_and_history_boundaries(self) -> None:
        rels = ("README.md", "ACCEPTANCE.md", "THIRD_PARTY_NOTICES.md", "docs/RELEASE_STATUS.md",
                "docs/RELEASE_NOTES.md", "docs/legal/THIRD_PARTY_PROVENANCE.md",
                "docs/legal/THIRD_PARTY_LICENSES.md", "docs/legal/PRIVACY_AND_PROVENANCE.md")
        for rel in rels:
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("1116", "unresolved=0", "12", "5", "292", "52", "verify_provenance.py",
                               "--all-tree", "--release-zips", "旧", "未撤回"):
                    self.assertIn(phrase, text)
                self.assertNotIn("当前树仍有 11 个旧 easyeda 派生", text)
                self.assertNotIn("许可风险已清零", text)
        notices = read("THIRD_PARTY_NOTICES.md")
        for phrase in ("scripts/build_synthetic_fixtures.py", "不是旧 easyeda 数据改名",
                       "approved_roots=12", "first_party_roots=5", "drc-cases",
                       "docs/ai-runs-frozen-report-facts.json", "scripts/validate_ai_runs.py",
                       "旧 v0.2.0/v0.2.1", "未撤回", "法律意见"):
            self.assertIn(phrase, notices)
        provenance = read("docs/legal/THIRD_PARTY_PROVENANCE.md")
        for phrase in ("evidence/license_fixture_audit.json", "evidence/license_legacy_blocklist.json",
                       "scripts/build_synthetic_fixtures.py", "292", "52",
                       "docs/ai-runs-frozen-report-facts.json", "scripts/validate_ai_runs.py",
                       "不是旧 easyeda 数据改名", "未改旧 tag", "不是法律意见"):
            self.assertIn(phrase, provenance)
        licenses = read("docs/legal/THIRD_PARTY_LICENSES.md")
        for phrase in ("1116", "unresolved=0", "approved_roots=12", "first_party_roots=5",
                       "292", "52", "新字节/新 ID", "未撤回", "不是法律意见"):
            self.assertIn(phrase, licenses)
        status = read("docs/RELEASE_STATUS.md")
        for phrase in ("evidence/license_fixture_audit.json", "evidence/license_legacy_blocklist.json",
                       "1116", "unresolved=0", "approved_roots=12", "first_party_roots=5",
                       "292", "52", "docs/ai-runs-frozen-report-facts.json", "v0.2.0/v0.2.1",
                       "未撤回", "不称“旧历史已清偿/已从所有归档清除”"):
            self.assertIn(phrase, status)

    def test_historical_v021_facts_and_legacy_risks_are_preserved(self) -> None:
        hist = read("docs/release/V0.2.1_RELEASE_NOTES.md")
        self.assertIn("v0.2.1 历史公开发行说明（unsigned prerelease）", hist.splitlines()[0])
        for phrase in (V021_COMMIT, V021_TAG_OBJECT, "486652121", V021_URL, "prerelease=true",
                       "draft=false", "discovered **1001**", "passed **999**", "skipped **2**",
                       "12 个 fixtures", "8/8", "NotSigned", "a4dee41", "50098405085",
                       "REF_DANGLING", "11 个旧 easyeda 派生", "265 个文件", "244 项",
                       "旧 v0.2.1 wheel 不改", "预发布草案", "packaging/PYPI_README.md",
                       "不是 v0.2.2"):
            self.assertIn(phrase, hist)
        for digest in V021_ASSETS.values():
            self.assertIn(digest, hist)
            self.assertIn(digest, read("docs/RELEASE_STATUS.md"))
            self.assertIn(digest, read("README.md"))
            self.assertIn(digest, read("ACCEPTANCE.md"))
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("## 4. 历史已发布 v0.2.1", status)
        self.assertIn("仅历史；不用于 v0.2.2", status)
        self.assertIn("旧 v0.2.1 wheel 不改", status)
        self.assertIn("11 个旧 easyeda 派生目录、265 个文件", status)
        current_notes = read("docs/RELEASE_NOTES.md")
        self.assertIn("v0.2.1 历史公开发行说明", current_notes)
        self.assertIn("11 个旧 easyeda 派生目录、265 个文件", current_notes)
        self.assertIn("244 项", current_notes)
        # v0.2.2 当前文档不能把旧 v0.2.1 的数字/资产当作自己的最终结果。
        self.assertIn("不把 v0.2.1 的 1001/999/2、244 项、旧资产哈希套给 v0.2.2", status)
        self.assertIn("不沿用 v0.2.1 的 1001/999/2、244 项或旧资产哈希", read("docs/RELEASE_NOTES.md"))


class V022EvidencePrivacyDocsTests(unittest.TestCase):
    def test_current_privacy_withdrawal_is_7_of_7_and_238_files(self) -> None:
        manifest = read("evidence/checksums.sha256").splitlines()
        self.assertEqual(len(manifest), 238)
        self.assertEqual(len(set(manifest)), 238)
        rec = json.loads(read("evidence/reconciliation.json"))
        entries = rec["entries"]
        self.assertEqual(len(entries), 31)
        redacted = [e for e in entries if e["category"].startswith("redaction_")]
        self.assertEqual(len(redacted), 7)
        self.assertEqual({e["path"] for e in redacted}, set(REDACTION_PATHS))
        self.assertEqual(rec["summary"]["publication_redaction"], 7)
        self.assertEqual(rec["summary"]["publication_redaction_raw_present"], 0)
        self.assertEqual(rec["summary"]["privacy_withheld_originals"], 7)
        withheld_old = set()
        for e in redacted:
            with self.subTest(path=e["path"]):
                self.assertIs(e.get("privacy_withheld"), True)
                self.assertIs(e.get("original_bytes_available"), False)
                self.assertIsInstance(e.get("privacy_reason"), str)
                self.assertTrue(e["privacy_reason"].strip())
                self.assertRegex(e["old_sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(e["new_sha256"], r"^[0-9a-f]{64}$")
                self.assertNotEqual(e["old_sha256"], e["new_sha256"])
                raw = REPO / e["archived_original"]
                self.assertEqual(e["archived_original"], "evidence/archive/pre-publication/" + e["path"])
                self.assertFalse(raw.exists(), e["archived_original"])
                self.assertFalse(raw.is_symlink())
                self.assertFalse(any(line.endswith("  " + e["archived_original"]) for line in manifest))
                current = REPO / e["path"]
                self.assertTrue(current.is_file())
                self.assertEqual(sha256(current), e["new_sha256"])
                self.assertIn(f"{e['new_sha256']}  {e['path']}", manifest)
                withheld_old.add(e["old_sha256"])
        rest = [e for e in entries if e["path"] not in REDACTION_PATHS]
        self.assertEqual(len(rest), 24)
        self.assertTrue(all(e["category"] == "rc3_rerun_overwrite" for e in rest))
        self.assertFalse(any(e.get("privacy_withheld") is True for e in rest))
        for e in rest:
            self.assertTrue((REPO / e["archived_original"]).is_file(), e["archived_original"])
            self.assertEqual(sha256(REPO / e["archived_original"]), e["old_sha256"])
        archive_files = [p for p in (REPO / "evidence/archive").rglob("*") if p.is_file()]
        self.assertEqual(len(archive_files), 27)
        pre_publication = REPO / "evidence/archive/pre-publication"
        if pre_publication.exists():
            self.assertEqual([p for p in pre_publication.rglob("*") if p.is_file() or p.is_symlink()], [])
        self.assertNotIn("evidence/archive/pre-publication/", "\n".join(manifest))
        self.assertFalse(any(old in "\n".join(manifest) for old in withheld_old))

    def test_docs_describe_7_withdrawal_and_history_not_erased(self) -> None:
        for rel in ("README.md", "ACCEPTANCE.md", "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md",
                    "docs/legal/PRIVACY_AND_PROVENANCE.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("7/7", "238", "27", "privacy_withheld", "original_bytes_available"):
                    self.assertIn(phrase, text)
                for phrase in ("旧 Git 历史", "未重写历史", "不称"):
                    self.assertIn(phrase, text)
        evidence_readme = read("evidence/README.md")
        rec_doc = read("evidence/RECONCILIATION.md")
        for text in (evidence_readme, rec_doc):
            self.assertIn("238", text)
            self.assertIn("7/7", text)
            self.assertIn("privacy_withheld", text)
            self.assertIn("original_bytes_available", text)
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("v0.2.1 已撤回 google raw（当时 244 项）后，v0.2.2 再撤回另 6 份", status)
        self.assertIn("旧 Git 历史/旧 tags/旧发布附件中的 raw 不能撤回", status)

    def test_current_evidence_tree_has_no_unredacted_user_directory_literal(self) -> None:
        # 只检查当前证据树没有 Windows 用户目录绝对路径原文，不复述敏感值。
        pattern = re.compile(r"[A-Za-z]:\\+Users\\+(?!<)[^\\\s\"']+")
        for path in (REPO / "evidence").rglob("*"):
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            with self.subTest(path=path.relative_to(REPO).as_posix()):
                self.assertIsNone(pattern.search(text))

    def test_verify_evidence_cli_passes_238(self) -> None:
        proc = subprocess.run([sys.executable, "scripts/verify_evidence.py"], cwd=REPO,
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
                              timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("evidence integrity OK (238 files", proc.stdout)
        self.assertIn("reconciliation OK", proc.stdout)


class V022DocumentationLinkTests(unittest.TestCase):
    def test_changed_docs_have_no_broken_relative_links(self) -> None:
        docs = [
            "README.md", "ACCEPTANCE.md", "THIRD_PARTY_NOTICES.md",
            "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md",
            "docs/release/V0.2.1_RELEASE_NOTES.md", "docs/release/V0.2.0_RELEASE_NOTES.md",
            "docs/release/REPAIR_RELEASE_DRAFT.md", "docs/final/product/VERSION_RELATIONS.md",
            "docs/final/product/FAQ.md", "docs/final/product/TOOL_SELECTION.md",
            "docs/final/product/ACCEPTANCE_TABLE.md", "docs/final/windows/BUILD.md",
            "docs/final/windows/RELIABILITY_COMPAT.md", "docs/final/release/RELEASE_CANDIDATE.md",
            "docs/final/judges/JUDGES_3MIN.md", "docs/final/quickstart/QUICKSTART.md",
            "docs/final/extension/KNOWN_LIMITATIONS.md", "docs/JUDGES_GUIDE.md", "docs/VERIFICATION.md",
            "docs/legal/THIRD_PARTY_PROVENANCE.md", "docs/legal/THIRD_PARTY_LICENSES.md",
            "docs/legal/EXTENSION_LICENSE_TRANSFER.md", "docs/legal/PRIVACY_AND_PROVENANCE.md",
            "evidence/README.md", "evidence/RECONCILIATION.md",
        ]
        link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
        for rel in docs:
            text = read(rel)
            for raw_target in link_re.findall(text):
                target = raw_target.strip().strip("<>")
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target = target.split("#", 1)[0]
                if not target:
                    continue
                resolved = (REPO / rel).parent.joinpath(target).resolve()
                with self.subTest(doc=rel, target=raw_target):
                    self.assertTrue(resolved.exists(), f"{rel} -> {raw_target} ({resolved})")


if __name__ == "__main__":
    unittest.main()
