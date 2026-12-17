"""v0.2.1 已发布文档口径、许可披露与证据归档隐私回归。

锁定实际发布事实：v0.2.1 已作为 unsigned prerelease 发布；tag 源本地全量绿、
首次托管 CI 的测试可移植性问题与随后 a4dee41 tests-only 维护的全绿如实区分；
v0.2.0/CC1 仅为历史；旧 easyeda 派生许可残余未清偿；历史敏感 raw 不再随当前树提供。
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
RAW_REL = "evidence/archive/pre-publication/docs/ai-runs/google-adapter-identity.txt"
CURRENT_REL = "docs/ai-runs/google-adapter-identity.txt"
OLD_RAW_SHA = "f9b6327ce484da9c41835cf5643c0fcccae004da2196d78483653b32e661f379"
CURRENT_SHA = "3e5d8c5dec1e61d5fd15764041dd6a1243aa142afcaa7eb84801d3c25ba771c3"
COMMIT = "36d5e0d5917a20dbd5409f51c18d130006722a7e"
TAG_OBJECT = "1b4d4466b84b86e3429f8a019403856fb42d9b46"
RELEASE_URL = "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1"
V021_ASSETS = {
    "wheel": "f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5",
    "windows": "815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f",
    "extension": "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38",
    "source": "717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c",
    "sums": "31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b",
}


def read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class V021ReleaseIdentityTests(unittest.TestCase):
    def test_published_unsigned_prerelease_identity(self) -> None:
        status = read("docs/RELEASE_STATUS.md")
        notes = read("docs/RELEASE_NOTES.md")
        acc = read("ACCEPTANCE.md")
        readme = read("README.md")
        self.assertIn("v0.2.1 已发布回填", status.splitlines()[0])
        self.assertIn("v0.2.1 修复候选已作为 unsigned prerelease（未签名 GitHub Pre-release）公开发行", status)
        for text in (status, acc, notes, readme):
            for phrase in ("v0.2.1", "unsigned prerelease", COMMIT, TAG_OBJECT,
                           "486652121", RELEASE_URL, "prerelease=true", "draft=false",
                           "NotSigned", "a4dee41", "50098405085"):
                self.assertIn(phrase, text)
            for digest in V021_ASSETS.values():
                self.assertIn(digest, text)
            for stale in ("v0.2.1 开发候选", "v0.2.1 候选草案", "v0.2.1 尚未发布",
                          "无 `v0.2.1` tag", "无 v0.2.1 tag", "尚未创建 `v0.2.1` tag",
                          "<PUBLISH_COMMIT>", "<WHEEL_SHA256>"):
                self.assertNotIn(stale, text)
        self.assertEqual(notes.splitlines()[0],
                         "# EPRJ3 Doctor Studio v0.2.1 公开发行说明（unsigned prerelease）")
        for stale in ("草案", "尚未发布", "不是已发生的发行记录", "不声称 v0.2.1 已通过全量测试"):
            self.assertNotIn(stale, notes)
        self.assertIn("不宣称全部验收或独立最终验收完成", acc)
        self.assertIn("discovered **1001**", status)
        self.assertIn("passed **999**", status)
        self.assertIn("skipped **2**", status)
        self.assertIn("12 个 fixtures 全 PASS", status)
        self.assertIn("清单 **244 项**", status)

    def test_package_metadata_and_candidate_use_published_wording(self) -> None:
        self.assertRegex(read("pyproject.toml"), r'(?m)^version = "0\.2\.1"$')
        self.assertRegex(read("src/eprj3_doctor/__init__.py"), r'(?m)^__version__ = "0\.2\.1"$')
        candidate = read("packaging/windows/docs/CANDIDATE.txt")
        for phrase in ("EPRJ3 Doctor Studio 0.2.1", "unsigned prerelease", "FileVersion 0.2.1.0",
                       "ProductVersion 0.2.1", "release-0.2.1", "未代码签名", "NotSigned"):
            self.assertIn(phrase, candidate)
        for stale in ("0.2.0 — 修复发行候选", "尚未公开发布", "尚未发布", "0.2.0 修复发行候选"):
            self.assertNotIn(stale, candidate)
        status = read("docs/RELEASE_STATUS.md")
        for phrase in ("包内元数据/CANDIDATE 实测", "wheel 隔离安装后", "31 个产品文件",
                       "METADATA/CLI", "两 EXE 仍为 `NotSigned`", "1230 文件哈希/manifest 通过",
                       "8/8 声明视图"):
            self.assertIn(phrase, status)
        build = read("docs/final/windows/BUILD.md")
        for phrase in ("v0.2.1 已发布 unsigned prerelease", "CANDIDATE", "release-0.2.1",
                       "20,326,801 B", V021_ASSETS["windows"], "NotSigned", "1230", "8/8"):
            self.assertIn(phrase, build)

    def test_post_release_maintenance_and_hosted_ci_facts(self) -> None:
        for rel in ("README.md", "ACCEPTANCE.md", "docs/RELEASE_STATUS.md",
                    "docs/RELEASE_NOTES.md", "docs/final/product/VERSION_RELATIONS.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                self.assertIn("无运行时变化", text)
                self.assertRegex(text, r"CI[、/，, ]+测试[、/，, ]+打包")
                self.assertIn("a4dee41", text)
                self.assertIn("50098405085", text)
                self.assertIn("REF_DANGLING", text)
                self.assertNotIn("发布后 main 仅做文档回填", text)
                self.assertNotIn("本次只做 docs-only 回填", text)
        status = read("docs/RELEASE_STATUS.md")
        for phrase in ("tag/发布源 `36d5e0d…` 的首次 GitHub Actions 失败",
                       "仅因两个测试的跨平台假设", "tests/test_parser.py",
                       "tests/test_v021_payload_schema.py", "不触产品运行时/已发布附件",
                       "`completed/success`", "全部 **6 个 jobs** 成功",
                       "ubuntu-latest", "windows-latest", "extension-verification",
                       "upstream-compatibility", "不把后续 tests-only 的托管绿灯伪称为 tag 源首跑成功"):
            self.assertIn(phrase, status)
        self.assertIn("`36d5e0d…` 干净树本地实际 exit 0", status)
        self.assertNotIn("tag 源首次托管 CI 已成功", status)
        # a4dee41 仅被记为发布后 tests-only 可移植性维护，不被伪称 tag 本身。
        self.assertNotIn("`a4dee41` 是 tag 源", status)

    def test_historical_v020_release_facts_are_preserved_but_not_current(self) -> None:
        hist = read("docs/release/V0.2.0_RELEASE_NOTES.md")
        for phrase in ("v0.2.0 历史公开发行说明（unsigned prerelease）", "486568183",
                       "caa6932ca177d81c5841bf4b7c7a1f3716039ee8",
                       "ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419",
                       "d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6",
                       "c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6",
                       "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38",
                       "不是 v0.2.1 的验证/构建/发布结果"):
            self.assertIn(phrase, hist)
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("历史已发布 v0.2.0", status)
        self.assertIn("## 4. 历史已发布 v0.2.0（unsigned prerelease，历史基线）", status)
        current = status.split("## 4.", 1)[0]
        self.assertIn("v0.2.1 修复候选已作为 unsigned prerelease", current)
        self.assertNotIn("v0.2.0 修复候选已作为未签名 GitHub Pre-release 公开发行", current)


class V021BoundariesAndLicensingTests(unittest.TestCase):
    def test_model_real_and_signature_boundaries_are_retained(self) -> None:
        status = read("docs/RELEASE_STATUS.md")
        notes = read("docs/RELEASE_NOTES.md")
        readme = read("README.md")
        acc = read("ACCEPTANCE.md")
        for text in (status, notes):
            self.assertIn("未重测模型兼容性", text)
            self.assertIn("不等同任何厂商官方认证", text)
            self.assertIn("内部研究", text)
            self.assertIn("不可全量复现", text)
            self.assertIn("正式最终 JSON 待产出", text)
            self.assertIn("签名不列为 v0.2.1 目标", text)
            self.assertIn("NotSigned", text)
        for text in (readme, acc):
            self.assertIn("未重测模型", text)
            self.assertIn("Project REAL", text)
            self.assertIn("正式最终 JSON", text)
            self.assertIn("待产出", text)
            self.assertIn("NotSigned", text)
        self.assertIn("v0.2.0 发布前/后及 v0.2.1 开发/发布均未重测模型兼容性", status)
        self.assertIn("0.2.0 与已发布的 v0.2.1 均未重测模型", readme)
        self.assertIn("**v0.2.1 未重测模型兼容性**", notes)
        self.assertIn("v0.2.1 未重测模型兼容性", acc)
        self.assertIn("T03 第 47 行", status)
        self.assertIn("T06 较完整披露", status)

    def test_old_license_risk_is_disclosed_as_unresolved(self) -> None:
        status = read("docs/RELEASE_STATUS.md")
        notices = read("THIRD_PARTY_NOTICES.md")
        readme = read("README.md")
        acc = read("ACCEPTANCE.md")
        notes = read("docs/RELEASE_NOTES.md")
        for name, text in (("status", status), ("notices", notices), ("readme", readme),
                           ("acceptance", acc), ("notes", notes)):
            with self.subTest(doc=name):
                self.assertIn("mit-example", text)
                self.assertIn("11 个", text)
                self.assertIn("265 个", text)
                self.assertIn("未清偿", text)
                self.assertNotIn("许可风险已清零", text)
                self.assertNotIn("全部风险已清零", text)
        for phrase in ("当前仅 `typec-breath-led` 与 `mit-example` 来源已确认",
                       "待权利方确认/重派生", "v0.2.1 发布后仍未清偿的许可风险"):
            self.assertIn(phrase, status)
        for rel in ("docs/legal/THIRD_PARTY_PROVENANCE.md", "docs/legal/THIRD_PARTY_LICENSES.md"):
            text = read(rel)
            with self.subTest(doc=rel):
                self.assertIn("265", text)
                self.assertIn("未清偿", text)
                self.assertIn("mit-example", text)
        self.assertIn("第三方许可与残余风险", acc)
        self.assertIn("发布后仍未清偿", acc)
        self.assertIn("不得称全部替换/许可风险清零/已清偿", notes)

    def test_new_mit_fixture_is_real_and_old_direct_example_is_removed(self) -> None:
        self.assertFalse((REPO / "tests/fixtures/eprj3-example").exists())
        fixture = REPO / "tests/fixtures/mit-example"
        notice = (fixture / "NOTICE.md").read_text(encoding="utf-8")
        for phrase in ("agent-eda-flow", "fb441236815e7c0d1c26ed79307064250c25a8cc",
                       "Copyright (c) 2026 Jeason Liu (linxi27667)", "MIT License",
                       "Permission is hereby granted, free of charge", "派生修改声明",
                       "100 mil", "不是上游原样副本"):
            self.assertIn(phrase, notice)
        table = dict(re.findall(r"\|\s*`([^`]+)`[^|]*\|\s*`([0-9a-f]{64})`\s*\|", notice))
        actual = {p.relative_to(fixture).as_posix(): sha256(p)
                  for p in fixture.rglob("*") if p.is_file() and p.name != "NOTICE.md"}
        self.assertEqual(len(table), 5)
        self.assertEqual(table, actual)
        # 旧同源派生残留仍存在且没有许可文件；文档只披露不宣称已清。
        self.assertTrue((REPO / "tests/fixtures/good-board/project").is_dir())
        self.assertIn("good-board", read("THIRD_PARTY_NOTICES.md"))


class V021EvidencePrivacyTests(unittest.TestCase):
    def test_unredeemed_raw_is_gone_from_tree_and_current_manifest(self) -> None:
        raw = REPO / RAW_REL
        self.assertFalse(raw.exists())
        self.assertFalse(raw.is_symlink())
        manifest = read("evidence/checksums.sha256").splitlines()
        self.assertEqual(len(manifest), 244)
        self.assertEqual(len(set(manifest)), 244)
        self.assertFalse(any(line.endswith("  " + RAW_REL) for line in manifest))
        expected = f"{CURRENT_SHA}  {CURRENT_REL}"
        self.assertIn(expected, manifest)
        self.assertEqual(sha256(REPO / CURRENT_REL), CURRENT_SHA)
        self.assertNotIn(OLD_RAW_SHA, "\n".join(manifest))

    def test_reconciliation_keeps_old_hash_anchor_and_explicit_privacy_flags(self) -> None:
        rec = json.loads(read("evidence/reconciliation.json"))
        entries = rec["entries"]
        self.assertEqual(len(entries), 31)
        e = next(x for x in entries if x["path"] == CURRENT_REL)
        self.assertEqual(e["category"], "redaction_home_path")
        self.assertEqual(e["old_sha256"], OLD_RAW_SHA)
        self.assertEqual(e["new_sha256"], CURRENT_SHA)
        self.assertEqual(e["archived_original"], RAW_REL)
        self.assertIs(e["privacy_withheld"], True)
        self.assertIs(e["original_bytes_available"], False)
        self.assertIsInstance(e["privacy_reason"], str)
        self.assertTrue(e["privacy_reason"].strip())
        self.assertEqual(len([x for x in entries if x.get("privacy_withheld") is True]), 1)
        present = [x for x in entries if x is not e]
        self.assertEqual(len(present), 30)
        for x in present:
            self.assertTrue((REPO / x["archived_original"]).is_file(), x["archived_original"])
            self.assertEqual(sha256(REPO / x["archived_original"]), x["old_sha256"])
        redaction_raws = [x for x in present if x["category"].startswith("redaction_")]
        self.assertEqual(len(redaction_raws), 6)
        rec_doc = read("evidence/RECONCILIATION.md")
        readme = read("evidence/README.md")
        for text in (rec_doc, readme):
            self.assertIn("244", text)
            self.assertIn("privacy_withheld", text)
            self.assertIn("original_bytes_available", text)
            self.assertIn("6 个", text)
            self.assertIn("google-adapter-identity.txt", text)

    def test_current_evidence_does_not_retain_unredacted_user_directory_literal(self) -> None:
        # 不在这里复述实际用户名；只检查当前证据树没有 Windows 用户目录绝对路径原文。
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

    def test_verify_evidence_cli_still_passes_on_current_tree(self) -> None:
        proc = subprocess.run([sys.executable, "scripts/verify_evidence.py"], cwd=REPO,
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
                              timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("evidence integrity OK (244 files", proc.stdout)
        self.assertIn("reconciliation OK", proc.stdout)


class V021DocumentationLinkTests(unittest.TestCase):
    def test_current_status_and_privacy_docs_have_no_broken_relative_links(self) -> None:
        docs = [
            "README.md", "ACCEPTANCE.md", "THIRD_PARTY_NOTICES.md",
            "docs/RELEASE_STATUS.md", "docs/RELEASE_NOTES.md",
            "docs/release/V0.2.0_RELEASE_NOTES.md", "docs/release/REPAIR_RELEASE_DRAFT.md",
            "docs/final/product/VERSION_RELATIONS.md", "docs/final/product/FAQ.md",
            "docs/final/windows/BUILD.md", "docs/legal/THIRD_PARTY_PROVENANCE.md",
            "docs/legal/THIRD_PARTY_LICENSES.md", "docs/legal/EXTENSION_LICENSE_TRANSFER.md",
            "docs/legal/PRIVACY_AND_PROVENANCE.md", "evidence/README.md", "evidence/RECONCILIATION.md",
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
