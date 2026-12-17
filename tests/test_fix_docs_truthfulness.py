"""FIX-22/23/25/26/27 facts-in-docs regressions.

These tests lock the wording/citation invariants established by docs-fixes.
They intentionally read the real docs/notices and hash actual fixtures; they do
not claim to independently certify models, Project REAL, or external releases.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CompatibilityClaimTests(unittest.TestCase):
    def test_cc1_archive_is_processed_case_study_not_certification(self) -> None:
        t = read("docs/cc1-matrix/README.md")
        for phrase in ("加工后的诊断案例", "不等同官方认证", "未重测", "没有原始 HTTP"):
            self.assertIn(phrase, t)
        self.assertNotIn("6 家通过全部任务", t)
        self.assertNotIn("6 家四任务全部通过", t)

    def test_root_readme_downgrades_and_keeps_history_separate(self) -> None:
        t = read("README.md")
        self.assertIn("加工后的诊断案例", t)
        self.assertIn("不等同任何厂商官方认证", t)
        self.assertIn("0.2.0 候选已兼容（0.2.0 未重测模型）", t)
        self.assertNotIn("当前 7 家已完成", t)
        self.assertNotIn("6 家四任务全部通过", t)
        rel = read("docs/RELEASE_STATUS.md")
        self.assertIn("0.2.0 发布前/后均未重测模型兼容性", rel)
        self.assertIn("c287c768936e2ba87a3ec150c8842e5104a4fb48", rel)

    def test_offline_verifier_exposes_self_report_and_mechanically_probes_id(self) -> None:
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, "docs/cc1-matrix/verify.py"], cwd=REPO,
                              env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout
        self.assertIn("SELF-REPORTED, NOT independently verified", out)
        self.assertIn("fresh static recomputation NOT RUN", out)  # truthful without --source
        self.assertIn("Mechanical identifier probe: minimax/M2", out)
        self.assertIn("878b7704aa00b06f", out)
        self.assertIn("NOT independently verified: raw HTTP receipts", out)

    def test_request_builder_is_local_payload_only(self) -> None:
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "request.json"
            proc = subprocess.run([sys.executable, "docs/cc1-matrix/verify.py", "--request", "deepseek", "M2", "--out", str(out)],
                                  cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["model"], "deepseek-v4.1-flash-1214")
            self.assertEqual(len(payload["messages"]), 2)

    def test_rc3_matrix_records_overwrite_and_links_reconciliation(self) -> None:
        t = read("docs/rc3/MODEL_MATRIX_RC3.md")
        self.assertIn("原位覆盖", t)
        self.assertIn("24 文件", t)
        self.assertIn("证据失配对账", t)
        self.assertTrue((REPO / "evidence/RECONCILIATION.md").is_file())
        self.assertIn("../evidence/RECONCILIATION.md", read("docs/AI_COMPAT_MATRIX.md"))


class ProjectRealTruthTests(unittest.TestCase):
    def test_key_entrances_unify_internal_research_and_pending_json(self) -> None:
        for rel in ("README.md", "ACCEPTANCE.md", "docs/project-real/README.md", "docs/final/product/ACCEPTANCE_TABLE.md"):
            with self.subTest(doc=rel):
                t = read(rel)
                self.assertRegex(t, r"内部研究")
                self.assertRegex(t, r"不(可|能)全量复现|不可全量复现|不可由第三方.*复现")
                self.assertIn("正式最终 JSON", t)
                self.assertRegex(t, r"待产出|尚未产出|待正式最终")
        c = read("docs/final/evidence/RELIABILITY_COMPARISON.md")
        self.assertIn("不是正式最终验收", c)
        self.assertIn("正式最终 JSON 尚未产出", c)
        self.assertIn("待正式最终 JSON", c)
        self.assertNotIn("本页为正式新旧对照", c)

    def test_t03_and_t06_are_not_equated(self) -> None:
        root = read("README.md")
        self.assertNotIn("T03 和 T06 的修改 AI 均已", root)
        self.assertIn("T03 第 47 行披露旧 `DeviceName` 链接残留", root)
        self.assertIn("未显式点名 Protel2 PARTTYPE 后果", root)
        self.assertIn("T06 完成报告", root)
        # Raw reports/workspaces are not shipped; only processed audit text is public.
        self.assertIn("没有原始完成报告/workspaces", root)

    def test_historical_cc1_numbers_live_in_explicit_history_sections(self) -> None:
        root = read("README.md")
        self.assertIn("### CC1 历史记录（不是当前验收）", root)
        history = root.split("### CC1 历史记录（不是当前验收）", 1)[1].split("## 模型兼容性", 1)[0]
        self.assertIn("686", history)
        acc = read("ACCEPTANCE.md")
        self.assertIn("unsigned prerelease", acc.splitlines()[0])
        self.assertIn("不宣称全部验收或独立最终验收完成", acc)
        hist = acc.split("## C. 历史 CC1 记录", 1)[1]
        self.assertIn("686", hist)
        # Current local candidate records its real offline totals, separate from CC1's 685/686.
        current = acc.split("## C. 历史 CC1 记录", 1)[0]
        self.assertNotIn("685 通过", current)
        self.assertIn("867", current)
        self.assertIn("865", current)
        self.assertNotIn("863", current)
        self.assertIn("NotSigned", current)


class VersionTruthTests(unittest.TestCase):
    def test_current_status_distinguishes_all_three_generations(self) -> None:
        t = read("docs/RELEASE_STATUS.md")
        for phrase in ("v0.2.0 修复候选已作为未签名 GitHub Pre-release 公开发行",
                       "caa6932ca177d81c5841bf4b7c7a1f3716039ee8",
                       "ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419", "486568183",
                       "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0",
                       "prerelease=true", "draft=false", "discovered **867** / passed **865**",
                       "skipped **2**", "Offline verification: PASS", "证据段 PASS", "NotSigned",
                       "未签名", "competition-rc1", "历史追溯", "485689953", "FIX40 视频简介未改"):
            self.assertIn(phrase, t)
        for stale in ("仍为 **0.1.0**", "尚未升版、未构建", "产品 0.2.0 wheel/Windows 未构建",
                      "<PUBLISH_COMMIT>", "<PUBLISH_TAG>", "<RELEASE_URL>", "<WHEEL_SHA256>",
                      "<WINDOWS_ZIP_SHA256>", "<EEXT_SHA256>", "尚未 commit/发布", "尚未上传 Release",
                      "尚未发布 0.2.0"):
            self.assertNotIn(stale, t)
        self.assertIn("6e9be39155794273e3c28d58944543b904e54903", t)
        self.assertIn("真实嘉立创 EDA 客户端对 v0.3.2 的新包复验尚未执行", t)
        self.assertIn("真实 EDA 客户端 v0.3.2", t)
        self.assertIn("正式最终 JSON", t)
        self.assertIn("未重测", t)

    def test_source_metadata_local_candidates_and_limitations_are_synchronized(self) -> None:
        self.assertRegex(read("pyproject.toml"), r'(?m)^version = "0\.2\.0"$')
        self.assertRegex(read("src/eprj3_doctor/__init__.py"), r'(?m)^__version__ = "0\.2\.0"$')
        root = read("README.md")
        status = read("docs/RELEASE_STATUS.md")
        product = "caa6932ca177d81c5841bf4b7c7a1f3716039ee8"
        tag_obj = "ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419"
        release_url = "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0"
        pub = {
            "wheel": "d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6",
            "win": "c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6",
            "ext_published": "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38",
            "source": "c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e",
            "sums": "841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d",
        }
        local_rebuild = "4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc"
        for name, t in (("README", root), ("ACCEPTANCE", read("ACCEPTANCE.md")),
                        ("RELEASE_STATUS", status), ("VERSION_RELATIONS", read("docs/final/product/VERSION_RELATIONS.md")),
                        ("RELEASE_NOTES", read("docs/RELEASE_NOTES.md"))):
            with self.subTest(doc=name):
                for phrase in (product, tag_obj, release_url, "unsigned prerelease", "NotSigned",
                               "867", "865", "FIX40", "真实", "Project REAL", "easyeda"):
                    self.assertIn(phrase, t)
                for v in pub.values():
                    self.assertIn(v, t)
                self.assertNotIn("<PUBLISH_", t)
                self.assertNotIn("<RELEASE_URL>", t)
                self.assertNotIn("<WHEEL_SHA256>", t)
                self.assertNotIn("尚未发布 0.2.0/0.3.2 新附件", t)
        self.assertIn("867 discovered / 865 passed", root)
        self.assertNotIn("863", root)
        self.assertNotIn("实际仍为 `0.1.0`", root)
        self.assertIn("discovered **867** / passed **865**", status)
        self.assertIn(local_rebuild, status)
        self.assertIn("不是已上传附件哈希", status)
        acc = read("ACCEPTANCE.md")
        self.assertIn("discovered **867** / passed **865**", acc)
        self.assertIn("FileVersion `0.2.0.0`、ProductVersion `0.2.0`", acc)
        self.assertIn("NotSigned", acc)
        self.assertIn("两 EXE NotSigned", acc)
        self.assertIn("FIX40 视频简介未改", acc)
        self.assertNotIn("产品 0.2.0 wheel/Windows 未构建", acc)
        self.assertNotIn("**未发布**", acc)
        ver = read("docs/final/product/VERSION_RELATIONS.md")
        self.assertIn("Python 包 | **0.2.0**", ver)
        self.assertIn("eprj3_doctor-0.2.0-py3-none-any.whl", ver)
        self.assertIn("FileVersion0.2.0.0、ProductVersion0.2.0", ver)
        self.assertIn("已发布", ver)
        self.assertIn(local_rebuild, ver)
        self.assertIn("非上传资产", ver)
        self.assertNotIn("未发布草案", ver)
        self.assertNotIn("尚未上传", ver)
        rn = read("docs/RELEASE_NOTES.md")
        self.assertEqual(rn.splitlines()[0], "# EPRJ3 Doctor Studio v0.2.0 修复候选公开发行说明（unsigned prerelease）")
        for phrase in ("unsigned prerelease", "NotSigned", "真实 EDA 客户端 v0.3.2 未复验",
                       "未做独立干净 Windows 虚拟机最终验收", "0.2.0 未重测模型兼容性",
                       "Project REAL 正式最终 JSON 待产出", "许可仍未全部闭合", "FIX40 视频简介未改",
                       local_rebuild, "GitHub API 实际发布附件", pub["ext_published"]):
            self.assertIn(phrase, rn)
        self.assertNotIn("下一版本建议 0.2.0 仍未构建/发布", rn)

    def test_release_notes_state_unsigned_prerelease_without_all_accepted_claim(self) -> None:
        rn = read("docs/RELEASE_NOTES.md")
        self.assertIn("v0.2.0 修复候选公开发行说明（unsigned prerelease）", rn.splitlines()[0])
        self.assertNotIn("当前状态：** `competition-candidate-1`（CC1）已通过", rn)
        self.assertIn("旧 CC1 历史材料", rn)

    def test_draft_is_historical_plan_with_actual_local_state_not_old_unbuilt_claims(self) -> None:
        t = read("docs/release/REPAIR_RELEASE_DRAFT.md")
        pub = {
            "wheel": "d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6",
            "win": "c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6",
            "ext_published": "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38",
            "source": "c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e",
            "sums": "841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d",
        }
        for phrase in ("发布后回填与历史占位对照", "旧计划已由实际发布取代", "Release id `486568183`",
                       "caa6932ca177d81c5841bf4b7c7a1f3716039ee8", "unsigned Pre-release",
                       "discovered 867 / passed 865", "证据段 PASS", "NotSigned", "真实 EDA 客户端 v0.3.2 未复验",
                       "FIX40 视频简介未改", "由 v0.2.0 替代声明"):
            self.assertIn(phrase, t)
        for stale in ("未升版 / 未构建 / 未验收 / 未发布", "产品 0.2.0 wheel/Windows 未构建",
                      "<PUBLISH_", "<FILL_AFTER_BUILD", "<RELEASE_URL>", "<WHEEL_SHA256>",
                      "<WINDOWS_ZIP_SHA256>", "<EEXT_SHA256>", "<VERSION>", "尚未 commit/push",
                      "尚未上传任何新附件"):
            self.assertNotIn(stale, t)
        for v in (pub["wheel"], pub["win"], pub["ext_published"], pub["source"], pub["sums"]):
            self.assertIn(v, t)
        self.assertIn("4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc", t)

    def test_tag_history_is_immutable_identity_used_by_git(self) -> None:
        def git(*args: str) -> str:
            return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                                  encoding="utf-8", check=True).stdout.strip()
        try:
            git("rev-parse", "--verify", "competition-rc1^{commit}")
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.skipTest("当前源码副本未包含历史 tag（浅克隆/导出归档）")
        self.assertEqual(git("rev-parse", "competition-rc1^{commit}"), "6e9be39155794273e3c28d58944543b904e54903")
        self.assertEqual(git("rev-parse", "rc3^{commit}"), "027030790f47238a6ea4ee0c93398bfb267fe8b6")
        self.assertEqual(git("cat-file", "-t", "v0.2.0"), "tag")
        self.assertEqual(git("rev-parse", "v0.2.0"), "ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419")
        self.assertEqual(git("rev-parse", "v0.2.0^{commit}"), "caa6932ca177d81c5841bf4b7c7a1f3716039ee8")


class LicenseAndSourceTruthTests(unittest.TestCase):
    TY_VENDOR = "https://github.com/linxi27667/agent-eda-flow"
    TY_REV = "fb441236815e7c0d1c26ed79307064250c25a8cc"

    def test_typec_notice_and_manifest_use_author_url_not_old_org(self) -> None:
        notice = read("tests/fixtures/typec-breath-led/NOTICE.md")
        self.assertIn(self.TY_VENDOR, notice)
        self.assertIn(self.TY_REV, notice)
        self.assertNotIn("https://github.com/easyeda/agent-eda-flow", notice)
        self.assertIn("Permission is hereby granted, free of charge", notice)
        self.assertIn("Copyright (c) 2026 Jeason Liu (linxi27667)", notice)
        manifest = read("docs/real-projects-manifest.json")
        self.assertIn(self.TY_VENDOR, manifest)
        self.assertIn(self.TY_REV, manifest)
        third = read("THIRD_PARTY_NOTICES.md")
        self.assertIn(self.TY_VENDOR, third)
        self.assertNotIn("来源：agent-eda-flow（easyeda", third)

    def test_easyeda_fixture_notice_has_verified_hashes_and_pending_license(self) -> None:
        notice = read("tests/fixtures/eprj3-example/NOTICE.md")
        self.assertIn("https://github.com/easyeda/easyeda-eprj3-format", notice)
        self.assertIn("211ebee8cb269a7c7b05950e4f9f1d443b293859", notice)
        self.assertIn("许可状态：待权利方确认", notice)
        self.assertIn("没有 LICENSE 或 NOTICE", notice)
        self.assertIn("不把本第三方示例声称为已核实 MIT", notice)
        self.assertNotIn("许可：MIT（easyeda-format-skill", notice)
        table = dict(re.findall(r"\|\s*`([^`]+)`[^|]*\|\s*`([0-9a-f]{64})`\s*\|", notice))
        fixture = REPO / "tests/fixtures/eprj3-example"
        actual = {p.relative_to(fixture).as_posix(): sha256(p) for p in fixture.rglob("*") if p.is_file() and p.name != "NOTICE.md"}
        self.assertEqual(len(table), 13)
        self.assertEqual(table, actual)
        self.assertIn("89c83587bb67761dd9a093f04f083d9a757e5b941dce5907411fd06df4441422", notice)
        cfg = fixture / "sch/Schematic1/schematic1.ecfg"
        self.assertEqual(sha256(cfg), table["sch/Schematic1/schematic1.ecfg"])
        self.assertEqual(cfg.stat().st_size, 767)
        self.assertIn(b'{"type":"DOCHEAD","ticket":2}', cfg.read_bytes().splitlines()[0])
        self.assertIn("12/13", notice)

    def test_apache_license_facts_match_real_stored_file(self) -> None:
        lic = REPO / "docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt"
        digest = sha256(lic)
        self.assertEqual(digest, "4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4")
        self.assertEqual(lic.stat().st_size, 10882)
        first = lic.read_text(encoding="utf-8").splitlines()[0].strip()
        self.assertEqual(first, "Apache License")
        prov = read("docs/legal/THIRD_PARTY_PROVENANCE.md")
        transfer = read("docs/legal/EXTENSION_LICENSE_TRANSFER.md")
        notices = read("THIRD_PARTY_NOTICES.md")
        audit = read("docs/legal/THIRD_PARTY_LICENSES.md")
        commit = "4a474e7299f604e636ec97c11627cd5b69bf64b3"
        for t in (prov, transfer, notices):
            self.assertIn(commit, t)
        for t in (prov, transfer):
            self.assertIn(digest, t)
        self.assertIn(digest, notices)
        self.assertIn("4822eb00…622e4", audit)
        self.assertNotIn("4fc23796769bab80a753ecdd30515e48dc576c3837847be46b912dff351af716", prov + transfer + audit + notices)
        manifest = json.loads(read("extensions/lceda/.sdk-manifest.json"))
        self.assertEqual(manifest["version"], "1.6.32")
        self.assertEqual(manifest["generatedAt"], "2026-12-08T09:32:53.466Z")
        self.assertEqual(len(manifest["frameworkFiles"]), 6)
        self.assertIn("build/utils.ts", manifest["frameworkFiles"])
        # The existing frozen extension is explicitly not claimed to embed the full text.
        self.assertIn("未内嵌", notices)
        self.assertIn("没有内嵌 Apache-2.0 全文", transfer)
        self.assertIn("LICENSES/Apache-2.0.txt", prov)
        # Final post-remediation template source and local candidate package facts.
        utils_final = "0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f"
        packaged_final = "23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec"
        eext_published = "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38"
        eext_rebuilt = "4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc"
        for t in (prov, transfer, notices):
            self.assertIn(utils_final, t)
            self.assertIn(packaged_final, t)
            self.assertIn(eext_published, t)
            self.assertIn(eext_rebuilt, t)
        self.assertIn("10 个与上游 `a74bb5…` 字节一致", prov)
        self.assertIn("`build/packaged.ts`", prov)
        self.assertIn("旧错误路径 `licenses/Apache-2.0-easyeda-api-sdk.txt` 不在包内", transfer)
        for t in (prov, transfer, audit, notices):
            self.assertIn("EDA 客户端", t)
            self.assertRegex(t, r"未复验|未执行|尚未执行")
        self.assertIn("16 个文件条目 + 6 个目录项", prov)
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn("NotSigned", status)
        self.assertNotIn("未构建 wheel/EXE", status)
        self.assertIn("v0.3.2 已随 v0.2.0 Release 发布", status)
        self.assertIn(eext_published, status)
        self.assertIn(eext_rebuilt, status)
        self.assertIn("不是已上传附件哈希", status)
        for t in (audit,):
            self.assertIn(eext_published, t)
            self.assertIn(eext_rebuilt, t)

    @unittest.skipUnless((REPO / "extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext").is_file(),
                         "local ignored extension candidate artifact is not present in this checkout")
    def test_local_v032_package_if_present_matches_published_or_clean_rebuild_identity(self) -> None:
        import zipfile
        ext = REPO / "extensions/lceda"
        utils_final = "0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f"
        packaged_final = "23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec"
        eext_published = "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38"
        eext_rebuilt = "4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc"
        artifact = ext / "build/dist/eprj3-doctor_v0.3.2.eext"
        self.assertEqual(artifact.stat().st_size, 69382)
        actual = sha256(artifact)
        # The uploaded asset digest is f0fa...; a clean-HEAD rebuild after the
        # release overwrites this ignored path with new ZIP timestamp bytes 4c6a...
        self.assertIn(actual, (eext_published, eext_rebuilt))
        status = read("docs/RELEASE_STATUS.md")
        self.assertIn(eext_published, status)
        self.assertIn(eext_rebuilt, status)
        if actual == eext_rebuilt:
            self.assertNotEqual(eext_published, eext_rebuilt)
            self.assertIn("JSZip 写入当前时间戳", status)
        canonical = (REPO / "docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt").read_bytes()
        with zipfile.ZipFile(artifact) as z:
            files = [i for i in z.infolist() if not i.is_dir()]
            self.assertEqual(len(files), 16)
            names = {i.filename for i in files}
            self.assertTrue({"LICENSE", "THIRD_PARTY_NOTICES.md", "LICENSES/Apache-2.0.txt"} <= names)
            self.assertNotIn("licenses/Apache-2.0-easyeda-api-sdk.txt", names)
            self.assertEqual(z.read("LICENSES/Apache-2.0.txt"), canonical)
            for rel in ("LICENSE", "THIRD_PARTY_NOTICES.md", "LICENSES/Apache-2.0.txt", "dist/index.js", "iframe/doctor.html"):
                self.assertEqual(z.read(rel), (ext / rel).read_bytes(), rel)
        self.assertEqual(sha256(ext / "build/utils.ts"), utils_final)
        self.assertEqual(sha256(ext / "build/packaged.ts"), packaged_final)
        for rel in ("build/utils.ts", "build/packaged.ts"):
            self.assertIn("Modified by EPRJ3 Doctor contributors", read("extensions/lceda/" + rel))
        for rel in ("package.json", "extension.json", "package-lock.json"):
            self.assertEqual(json.loads(read("extensions/lceda/" + rel))["version"], "0.3.2")

    def test_flagship_png_is_not_falsely_declared_cleared(self) -> None:
        for rel in ("docs/legal/THIRD_PARTY_LICENSES.md", "docs/legal/PRIVACY_AND_PROVENANCE.md", "docs/legal/THIRD_PARTY_PROVENANCE.md", "THIRD_PARTY_NOTICES.md"):
            with self.subTest(doc=rel):
                t = read(rel)
                self.assertIn("未清偿", t)
        self.assertNotIn("此事项在第二轮候选范围内已关闭", read("docs/legal/THIRD_PARTY_LICENSES.md"))
        prov = read("docs/legal/THIRD_PARTY_PROVENANCE.md")
        self.assertIn("rc3", prov)
        self.assertIn("14 张", prov)
        self.assertIn("未撤回", prov)
        self.assertIn("Git 历史", prov)

    def test_design_spec_pointer_is_explicit(self) -> None:
        old = read("docs/rc3/DESIGN_TEST_SPEC.md")
        self.assertIn("不是当前权威契约", old.splitlines()[0])
        self.assertIn("[docs/DESIGN_TEST_SPEC.md](../DESIGN_TEST_SPEC.md)", old)
        self.assertIn("relied_rule_disabled", old)
        self.assertIn("skip_reason", old)
        self.assertTrue((REPO / "docs/DESIGN_TEST_SPEC.md").is_file())


class DevelopmentProvenanceTruthTests(unittest.TestCase):
    def test_provenance_records_observed_facts_and_limits(self) -> None:
        t = read("docs/DEVELOPMENT_PROVENANCE.md")
        for phrase in ("65", "62", "18b290b545e086eefc79db4f631e62edc122520e", "42 分 04 秒", "N = 63，E = 2", "不重写", "不补造", "原始编辑器/Agent 会话", "不能仅凭 Git 判定"):
            self.assertIn(phrase, t)
        self.assertIn("3d07c35912c9f22813c010273578ddb5836651fc", t)
        self.assertIn("027030790f47238a6ea4ee0c93398bfb267fe8b6", t)
        self.assertNotIn("已独立认证", t.replace("「时间线已独立认证」", ""))


if __name__ == "__main__":
    unittest.main()
