"""v0.2.2 已发布事实、许可/隐私门禁与历史 v0.2.1 边界回归。

第二阶段：v0.2.2 已作为 unsigned prerelease 实际发布，锁定真实 commit/tag/Release/5 资产、
实际全量/克隆/构建/专门回归/托管 CI 结果；保留旧 v0.2.1/v0.2.0 已发布事实与未撤回风险。
只读 evidence 台账/档案，不改数据；证据隐私继续按真实 7/7、238、27 校验。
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
V022_COMMIT = "c27e1f0cbb15877b12d82a85b1dda69f6331e876"
V022_TAG_OBJECT = "ed3dfad021dda8a7a6e8f45088023c6ac42dde28"
V022_RELEASE_ID = "486751144"
V022_URL = "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2"
V022_TITLE = "EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)"
V022_ASSETS = {
    "eprj3_doctor-0.2.2-py3-none-any.whl": (293145, "00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916"),
    "EPRJ3-Doctor-Studio-Windows-x64.zip": (20293044, "435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f"),
    "eprj3-doctor_v0.3.2.eext": (69382, "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38"),
    "eprj3-doctor-0.2.2-source.zip": (16746939, "9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54"),
    "SHA256SUMS.txt": (391, "ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f"),
}
V022_FINGERPRINT = "da631a6a65d89fc380dcad7966659d186a5505f023ad3defd315a47ba0925d79"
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


class V022PublishedReleaseDocsTests(unittest.TestCase):
    def test_real_release_identity_and_assets_are_locked(self) -> None:
        status = read("docs/RELEASE_STATUS.md")
        notes = read("docs/RELEASE_NOTES.md")
        acc = read("docs/history/ACCEPTANCE_v0.2.2.md")
        readme = read("docs/history/README_v0.3.0.md")
        self.assertEqual(status.splitlines()[0], "# 当前发布与证据状态（v1.1.0 已发布回填）")
        self.assertIn("以下正文为原「v0.2.2 已发布回填」的历史冻结快照", status)
        self.assertIn("v0.2.2 公开发行说明（unsigned prerelease）", notes.splitlines()[0])
        self.assertIn("v0.2.2 已发布验收台账（unsigned prerelease）", acc)
        for rel, text in (("docs/history/README_v0.3.0.md", readme), ("docs/history/ACCEPTANCE_v0.2.2.md", acc),
                          ("docs/RELEASE_STATUS.md", status), ("docs/RELEASE_NOTES.md", notes)):
            with self.subTest(doc=rel):
                for phrase in ("v0.2.2", "已发布", "unsigned prerelease", V022_COMMIT, V022_TAG_OBJECT,
                               V022_RELEASE_ID, V022_URL, V022_TITLE, "prerelease=true", "draft=false",
                               "NotSigned", "timestamped=false", "ed3dfad"):
                    self.assertIn(phrase, text)
                for stale in ("v0.2.2 代码/合规整改候选，尚未发布", "v0.2.2 整改候选",
                              "整改候选验收台账", "尚无 `v0.2.2` tag", "尚未打 `v0.2.2` tag",
                              "v0.2.2 尚未发布", "无 v0.2.2 构建资产", "尚未创建 v0.2.2",
                              "待回填字段", "v0.2.2 发布待回填", "<PUBLISH_", "<WHEEL_SHA256>"):
                    self.assertNotIn(stale, text)
                for name, (size, digest) in V022_ASSETS.items():
                    self.assertIn(name, text)
                    self.assertIn(digest, text)
                for size_text in ("293,145", "20,293,044", "69,382", "16,746,939", "391"):
                    self.assertIn(size_text, text)
        # 扩展为复用同一资产，不是新构建字节；源码 ZIP 来自最终 tag。
        for text in (status, notes, acc, readme):
            self.assertIn("不是新构建字节", text)
            self.assertIn("git archive", text)
        self.assertIn("EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)", status)

    def test_actual_verification_clone_wheel_windows_provenance_and_ci(self) -> None:
        rels = ("docs/history/README_v0.3.0.md", "docs/history/ACCEPTANCE_v0.2.2.md",
                "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md")
        for rel in rels:
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("1093", "1088", "1096", "1091", "official-validator", "3/3",
                               "12 fixtures" if "12 fixtures" in text else "12 个 fixtures",
                               "238", "1116", "1086", "skipped 7" if "skipped 7" in text else "skip7",
                               "92", "50111087730", "completed/success", "8 个 jobs" if "8 个 jobs" in text else "8/8"):
                    self.assertIn(phrase, text)
                self.assertRegex(text, r"不预称|不在文档预称")
                self.assertIn("回填", text)
                self.assertIn("115", text)
                self.assertIn("1223", text)
                self.assertRegex(text, r"violations\s*=?\s*0")
                for phrase in (V022_FINGERPRINT, "0.2.2.0", "NotSigned", "timestamped=false",
                               "1222", "8/8", "4768"):
                    self.assertIn(phrase, text)
        status = read("docs/RELEASE_STATUS.md")
        for phrase in ("skipped **5**", "12 个 fixtures 全 PASS", "证据段", "238 项",
                       "official-validator **3/3 passed**", "python -X utf8 scripts/verify.py --all",
                       "material fixed", "material compare", "connector before", "ruleoff",
                       "T002 INCONCLUSIVE `config_changed`", "moved", "material error",
                       "extension-verification", "provenance-release-verification",
                       "pypi-metadata-verification", "release-verification", "upstream-compatibility",
                       "sdist **115**", "wheel **37**",
                       "Win ZIP **1223**", "解包目录 **1223**"):
            self.assertIn(phrase, status)
        notes = read("docs/RELEASE_NOTES.md")
        for phrase in ("293,145", "20,293,044", "16,746,939", "391",
                       "N-01 `test_v022_baseline_trust` 14", "C-R09 `test_v022_pin_classification` 9",
                       "`test_v022_lowrisk` 14", "`test_v022_privacy` 17",
                       "`test_v022_provenance` 27", "`test_v022_packaging_metadata` 11",
                       "legacy 22/22", "menu 26/26", "Chrome 18/18", "mutation 4/4",
                       "connector compare", "fakefix deleted",
                       "material fixed", "material compare", "BOM 归一未实施", "保守拆行"):
            self.assertIn(phrase, notes)
        self.assertIn("尚未发布/待验证/当前阶段", notes)
        self.assertIn("不是 v0.2.2 的验证/构建/发布结果", read("docs/release/V0.2.1_RELEASE_NOTES.md"))

    def test_static_version_stable_wheel_readme_and_old_wheel_history(self) -> None:
        pyproject = read("pyproject.toml")
        self.assertRegex(pyproject, r'(?m)^version = "1\.1\.0"$')
        self.assertRegex(pyproject, r'(?m)^readme = "packaging/PYPI_README\.md"$')
        self.assertRegex(read("src/eprj3_doctor/__init__.py"), r'(?m)^__version__ = "1\.1\.0"$')
        stable = read("packaging/PYPI_README.md")
        self.assertTrue(stable.startswith("# EPRJ3 Doctor · 改版验收与基线回归\n"))
        for heading in ("## 主要能力", "## 安装", "## 基本用法", "## 兼容性",
                        "## 安全边界与已知限制", "## 项目链接", "## 许可证"):
            self.assertIn(heading, stable)
        for temporal in ("尚未发布", "当前阶段", "发布状态", "待发布", "草案", "v0.2.1"):
            self.assertNotIn(temporal, stable)
        for rel in ("docs/history/README_v0.3.0.md", "docs/history/ACCEPTANCE_v0.2.2.md",
                    "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                self.assertIn("packaging/PYPI_README.md", text)
                self.assertIn("旧 v0.2.1 wheel 不改", text)
                self.assertIn("预发布草案", text)
                self.assertIn("4768", text)
                self.assertIn("verify_pypi_metadata.py", text)
                self.assertIn("0.2.2", text)
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("Description 为稳定 **4768 chars**", status.replace("METADATA Description 为稳定", "Description 为稳定"))
        self.assertIn("内部 sdist 未发布", status)
        self.assertIn("provenance 扫 115 文件 PASS", status)
        candidate = read("packaging/windows/docs/CANDIDATE.txt")
        self.assertIn("EPRJ3 Doctor Studio 1.1.0", candidate)
        self.assertNotIn("0.2.1", candidate)

    def test_v022_fixes_bom_boundary_and_model_real_limits_retained(self) -> None:
        for rel in ("docs/history/README_v0.3.0.md", "docs/history/ACCEPTANCE_v0.2.2.md",
                    "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("N-01", "C-R09", "v4", "raw_board_uuid", "snapshot_semantic_inconsistency",
                               "INCONCLUSIVE", "baseline_full_anchor_required", "config_changed",
                               "92", "lowrisk", "BOM", "保守拆行", "未实施",
                               "未重测", "不等同任何厂商官方认证", "Project REAL",
                               "不可全量复现", "正式最终 JSON", "待产出", "unsigned prerelease",
                               "真实", "FIX40"):
                    self.assertIn(phrase, text)
                self.assertRegex(text, r"签名不(作为|在|列为|列在)")
                self.assertNotIn("v0.2.2 已签名", text)
                self.assertNotIn("v0.2.2 正式稳定版", text)
        status = read("docs/RELEASE_STATUS.md")
        for phrase in ("14", "9", "17", "27", "11", "可选 BOM 归一未实施", "真实嘉立创 EDA 客户端 v0.3.2 复验未执行",
                       "独立干净 Windows 10/11 VM 最终端到端验收未做", "FIX40 视频简介未改",
                       "T03/T06", "不等同任何厂商官方认证"):
            self.assertIn(phrase, status)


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

    def test_docs_describe_current_migration_final_scan_and_history_boundaries(self) -> None:
        # v0.2.2 时点的 README / ACCEPTANCE 原文迁入 docs/history；当前主 README/验收表
        # 不再重复旧 provenance/隐私长文，只保留摘要与入口（另有 v0.3.1 当前口径测试）。
        rels = ("docs/history/README_v0.3.0.md", "docs/history/ACCEPTANCE_v0.2.2.md",
                "THIRD_PARTY_NOTICES.md", "docs/RELEASE_STATUS.md",
                "docs/RELEASE_NOTES.md", "docs/legal/THIRD_PARTY_PROVENANCE.md",
                "docs/legal/THIRD_PARTY_LICENSES.md", "docs/legal/PRIVACY_AND_PROVENANCE.md")
        for rel in rels:
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("1116", "unresolved=0", "12", "5", "292", "52", "verify_provenance.py",
                               "--all-tree", "--release-zips", "旧", "未撤回"):
                    self.assertIn(phrase, text)
                for count in ("37", "115", "1116", "16", "1223"):
                    self.assertIn(count, text)
                self.assertIn("violations", text)
                self.assertNotIn("当前树仍有 11 个旧 easyeda 派生", text)
                self.assertNotIn("许可风险已清零", text)
                self.assertNotIn("待构建后复扫", text)
                self.assertNotIn("v0.2.2 尚未发布", text)
        notices = read("THIRD_PARTY_NOTICES.md")
        for phrase in ("scripts/build_synthetic_fixtures.py", "不是旧 easyeda 数据改名",
                       "approved_roots=12", "first_party_roots=5", "drc-cases",
                       "docs/ai-runs-frozen-report-facts.json", "scripts/validate_ai_runs.py",
                       "旧 v0.2.0/v0.2.1", "未撤回", "法律意见", "violations0"):
            self.assertIn(phrase, notices)
        provenance = read("docs/legal/THIRD_PARTY_PROVENANCE.md")
        for phrase in ("evidence/license_fixture_audit.json", "evidence/license_legacy_blocklist.json",
                       "scripts/build_synthetic_fixtures.py", "292", "52",
                       "docs/ai-runs-frozen-report-facts.json", "scripts/validate_ai_runs.py",
                       "不是旧 easyeda 数据改名", "未改旧 tag", "不是法律意见",
                       "wheel37", "sdist115", "Win ZIP1223", "violations0"):
            self.assertIn(phrase, provenance)
        licenses = read("docs/legal/THIRD_PARTY_LICENSES.md")
        for phrase in ("1116", "unresolved=0", "approved_roots=12", "first_party_roots=5",
                       "292", "52", "新字节/新 ID", "未撤回", "不是法律意见",
                       "wheel **37**", "source ZIP **1116**", "Win ZIP **1223**", "violations0"):
            self.assertIn(phrase, licenses)
        status = read("docs/RELEASE_STATUS.md")
        for phrase in ("evidence/license_fixture_audit.json", "evidence/license_legacy_blocklist.json",
                       "1116", "unresolved=0", "approved_roots=12", "first_party_roots=5",
                       "292", "52", "docs/ai-runs-frozen-report-facts.json", "v0.2.0/v0.2.1",
                       "未撤回", "不称“旧历史已清偿/已从所有归档清除”",
                       "wheel **37**", "sdist **115**", "source ZIP **1116**", "Win ZIP **1223**"):
            self.assertIn(phrase, status)

    def test_historical_v021_v020_facts_and_legacy_risks_are_preserved(self) -> None:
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
            self.assertIn(digest, read("docs/history/ACCEPTANCE_v0.2.2.md"))
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("## 5. 历史已发布 v0.2.1", status)
        self.assertIn("仅历史；不用于 v0.2.2", status)
        self.assertIn("旧 v0.2.1 wheel 不改", status)
        self.assertIn("旧派生 11 目录/265 文件", status)
        self.assertIn("265", status)
        self.assertIn("1001", status)
        self.assertIn("999", status)
        acc = read("docs/history/ACCEPTANCE_v0.2.2.md")
        self.assertIn("## C. 历史已发布 v0.2.1", acc)
        self.assertIn("旧 v0.2.1 wheel 内嵌预发布草案长描述不改", acc)
        hist0 = read("docs/release/V0.2.0_RELEASE_NOTES.md")
        self.assertIn("v0.2.0 历史公开发行说明（unsigned prerelease）", hist0.splitlines()[0])
        self.assertIn("不代表 v0.2.1 或后续 v0.2.2 的状态", hist0)
        self.assertIn("当前 v0.2.2 已作为 unsigned prerelease 发布", hist0)
        self.assertIn("486751144", hist0)
        self.assertIn("旧 CC1 历史材料", hist0)
        # v0.2.2 当前核心文档不得仍把整改候选/待回填当现状。
        for rel in ("README.md", "ACCEPTANCE.md", "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md"):
            self.assertNotIn("整改候选", read(rel))
            self.assertNotIn("待回填", read(rel))


class V022EvidencePrivacyDocsTests(unittest.TestCase):
    def test_current_privacy_withdrawal_is_7_of_7_and_239_files(self) -> None:
        manifest = read("evidence/checksums.sha256").splitlines()
        self.assertEqual(len(manifest), 239)
        self.assertEqual(len(set(manifest)), 239)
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
        self.assertEqual(len(archive_files), 28)
        pre_publication = REPO / "evidence/archive/pre-publication"
        if pre_publication.exists():
            self.assertEqual([p for p in pre_publication.rglob("*") if p.is_file() or p.is_symlink()], [])
        self.assertNotIn("evidence/archive/pre-publication/", "\n".join(manifest))
        self.assertFalse(any(old in "\n".join(manifest) for old in withheld_old))

    def test_docs_describe_7_withdrawal_and_history_not_erased(self) -> None:
        for rel in ("docs/history/README_v0.3.0.md", "docs/history/ACCEPTANCE_v0.2.2.md",
                    "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md",
                    "docs/legal/PRIVACY_AND_PROVENANCE.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                for phrase in ("7/7", "238", "27", "privacy_withheld", "original_bytes_available",
                               "Git 历史", "不称"):
                    self.assertIn(phrase, text)
                self.assertNotIn("v0.2.2 尚未发布", text)
                self.assertNotIn("待构建后复扫", text)
        evidence_readme = read("evidence/README.md")
        rec_doc = read("evidence/RECONCILIATION.md")
        for text in (evidence_readme, rec_doc):
            self.assertIn("238", text)
            self.assertIn("7/7", text)
            self.assertIn("privacy_withheld", text)
            self.assertIn("original_bytes_available", text)
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("v0.2.1 已撤回 google raw（当时 244 项）后，v0.2.2 再撤回另 6 份", status)
        self.assertIn("Git 历史", status)
        self.assertIn("不能撤回", status)
        self.assertIn("不清除", status)

    def test_current_evidence_tree_has_no_unredacted_user_directory_literal(self) -> None:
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
        self.assertIn("evidence integrity OK (239 files", proc.stdout)
        self.assertIn("reconciliation OK", proc.stdout)


class V022DocumentationLinkTests(unittest.TestCase):
    def test_changed_docs_have_no_broken_relative_links(self) -> None:
        docs = [
            "README.md", "ACCEPTANCE.md", "THIRD_PARTY_NOTICES.md",
            "docs/history/README.md", "docs/history/README_v0.3.0.md", "docs/history/ACCEPTANCE_v0.2.2.md",
            "docs/release/V0.3.1_RELEASE_NOTES.md",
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
