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
        t = read("docs/README_DETAILS.md")
        landing = read("README.md")
        self.assertIn("# EPRJ3 Doctor · 改版验收与基线回归", landing)
        self.assertIn("区别于通用规则打分的体检类工具", landing)
        self.assertIn("[十家模型核心断言/回归兼容性报告](MODEL_CORE_COMPATIBILITY.md)", read("docs/README_DETAILS.md"))
        # 当前入口只讲本轮 v0.3.1 的证据与边界；旧 RC2/CC1 诊断仍留历史，不在 README 充数。
        self.assertIn("docs/MODEL_COMPATIBILITY.md", t)
        self.assertIn("模型质量备注须一并阅读", t)
        self.assertIn("docs/INTEGRATION_EASYEDA_CLI.md", t)
        self.assertIn("docs/KNOWN_LIMITATIONS.md", t)
        self.assertIn("docs/history/README.md", t)
        self.assertIn("docs/release/V0.3.1_RELEASE_NOTES.md", t)
        self.assertIn("v0.3.1", t)
        self.assertNotIn("加工后的历史诊断案例", t)
        self.assertNotIn("6 家厂商", t)
        self.assertNotIn("v0.2.2 均未重测模型", t)
        self.assertNotIn("当前 7 家已完成", t)
        self.assertNotIn("6 家四任务全部通过", t)
        hist = read("docs/history/README_v0.3.0.md")
        for phrase in ("v0.2.2 均未重测模型", "不等同任何厂商官方认证"):
            self.assertIn(phrase, hist)
        rel = read("docs/RELEASE_STATUS.md")
        self.assertIn("v0.2.0/v0.2.1 及 v0.2.2 均未重测模型", rel)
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
        for rel in ("ACCEPTANCE.md", "docs/KNOWN_LIMITATIONS.md", "docs/project-real/README.md", "docs/final/product/ACCEPTANCE_TABLE.md"):
            with self.subTest(doc=rel):
                t = read("docs/history/ACCEPTANCE_v0.4.1_release_ledger.md" if rel == "ACCEPTANCE.md" else rel)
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
        # 细节随旧 README 迁入历史归档；主 README 只保留边界摘要与入口。
        root = read("docs/history/README_v0.3.0.md")
        self.assertNotIn("T03 和 T06 的修改 AI 均已", root)
        self.assertIn("T03 第 47 行只较弱披露旧 `DeviceName` 链接残留", root)
        self.assertIn("未显式点名 Protel2 PARTTYPE 后果", root)
        self.assertIn("T06 较完整披露", root)
        # Raw reports/workspaces are not shipped; only processed audit text is public.
        self.assertIn("原始完成报告/workspaces 未公开", root)

    def test_historical_cc1_numbers_live_in_explicit_history_sections(self) -> None:
        root = read("docs/history/README_v0.3.0.md")
        self.assertIn("### CC1 历史记录（不是当前验收）", root)
        history = root.split("### CC1 历史记录（不是当前验收）", 1)[1].split("## 模型兼容性", 1)[0]
        self.assertIn("686", history)
        acc = read("docs/history/ACCEPTANCE_v0.2.2.md")
        self.assertIn("v0.2.2 已发布验收台账（unsigned prerelease）", acc)
        self.assertIn("不宣称全部验收或独立最终验收完成", acc)
        hist = acc.split("## D. 历史 CC1 记录", 1)[1]
        self.assertIn("686", hist)
        # Current release + historical v0.2.0 records their actual totals, separate from CC1's 685/686.
        current = acc.split("## D. 历史 CC1 记录", 1)[0]
        self.assertNotIn("685 通过", current)
        self.assertIn("867", current)
        self.assertIn("865", current)
        self.assertNotIn("863 通过", current)
        self.assertIn("1001", current)
        self.assertIn("999", current)
        self.assertIn("NotSigned", current)


class VersionTruthTests(unittest.TestCase):
    def test_current_status_distinguishes_published_v031_v022_history(self) -> None:
        t = read("docs/RELEASE_STATUS.md")
        self.assertEqual(t.splitlines()[0], "# 当前发布与证据状态（v0.4.2 已发布回填）")
        for phrase in ("v0.3.1 已作为 GitHub unsigned prerelease 发布",
                       "054d81464463d61e34c6f6137f83ca15762787b5",
                       "c923aeae54c7f46369a682ec7fe10880239c2079", "486897742",
                       "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1",
                       "prerelease=true", "draft=false", "50134801752", "completed/success",
                       "v0.2.2 已发布回填", "以下正文为原「v0.2.2 已发布回填」的历史冻结快照"):
            self.assertIn(phrase, t)
        for phrase in ("v0.2.2", "已发布", "unsigned prerelease", "c27e1f0cbb15877b12d82a85b1dda69f6331e876",
                       "ed3dfad021dda8a7a6e8f45088023c6ac42dde28", "486751144",
                       "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2",
                       "EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)",
                       "prerelease=true", "draft=false", "NotSigned", "timestamped=false",
                       "packaging/PYPI_README.md", "1116", "unresolved=0", "approved_roots=12", "first_party_roots=5",
                       "292", "52", "238", "27", "7/7", "privacy_withheld", "1093", "1088", "1096", "1091",
                       "official-validator", "3/3", "50111087730", "completed/success", "extension-verification",
                       "provenance-release-verification", "pypi-metadata-verification", "release-verification", "upstream-compatibility",
                       "历史已发布 v0.2.1", "36d5e0d5917a20dbd5409f51c18d130006722a7e",
                       "1b4d4466b84b86e3429f8a019403856fb42d9b46", "486652121",
                       "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1",
                       "caa6932ca177d81c5841bf4b7c7a1f3716039ee8", "ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419",
                       "486568183", "competition-rc1", "485689953", "FIX40 视频简介未改",
                       "可选 BOM 归一未实施", "evidence/README.md"):
            self.assertIn(phrase, t)
        for name, (size, digest) in {
            "eprj3_doctor-0.2.2-py3-none-any.whl": (293145, "00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916"),
            "EPRJ3-Doctor-Studio-Windows-x64.zip": (20293044, "435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f"),
            "eprj3-doctor-0.2.2-source.zip": (16746939, "9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54"),
            "SHA256SUMS.txt": (391, "ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f"),
        }.items():
            self.assertIn(name, t); self.assertIn(digest, t)
        for stale in ("v0.2.2 整改候选", "v0.2.2 尚未发布", "尚无 `v0.2.2` tag", "待回填字段",
                      "v0.2.2 发布待回填", "尚未打 `v0.2.2` tag", "v0.2.2 整改候选，尚未发布",
                      "<PUBLISH_COMMIT>", "<RELEASE_URL>", "<WHEEL_SHA256>"):
            self.assertNotIn(stale, t)
        self.assertIn("6e9be39155794273e3c28d58944543b904e54903", t)
        self.assertIn("真实嘉立创 EDA 客户端 v0.3.2 复验未执行", t)
        self.assertIn("正式最终 JSON", t)
        self.assertIn("均未重测模型", t)
        self.assertIn("11 目录/265", t)

    def test_source_metadata_v031_published_and_history_are_synchronized(self) -> None:
        self.assertRegex(read("pyproject.toml"), r'(?m)^version = "0\.4\.2"$')
        self.assertRegex(read("pyproject.toml"), r'(?m)^readme = "packaging/PYPI_README\.md"$')
        self.assertRegex(read("src/eprj3_doctor/__init__.py"), r'(?m)^__version__ = "0\.4\.2"$')
        root = read("README.md"); details = read("docs/README_DETAILS.md"); acc = read("docs/history/ACCEPTANCE_v0.4.1_release_ledger.md")
        old_root = read("docs/history/README_v0.3.0.md")
        old_acc = read("docs/history/ACCEPTANCE_v0.2.2.md")
        status = read("docs/RELEASE_STATUS.md"); notes = read("docs/RELEASE_NOTES.md")
        ver = read("docs/final/product/VERSION_RELATIONS.md")
        candidate = read("packaging/windows/docs/CANDIDATE.txt")
        self.assertIn("EPRJ3 Doctor Studio 0.4.2", candidate); self.assertIn("unsigned prerelease", candidate)
        self.assertNotIn("0.2.1", candidate)
        for text in (root, details, acc, old_root, old_acc, status, notes, ver):
            self.assertNotIn("<PUBLISH_", text); self.assertNotIn("<WHEEL_SHA256>", text)
        for stale in ("未签名预发行候选", "本地预发行候选", "本地 unsigned prerelease 候选",
                      "待确认发布", "上传后以下地址生效", "本地阶段不预填", "尚未推送、创建 tag/Release",
                      "未构建最终发布资产", "尚未 commit/push", "未创建 `v0.3.1` tag"):
            for label, text in (("README", root), ("README details", details), ("ACCEPTANCE", acc), ("V0.3.1 notes", read("docs/release/V0.3.1_RELEASE_NOTES.md"))):
                with self.subTest(doc=label, stale=stale):
                    self.assertNotIn(stale, text)
        # README 是精简产品页：主打声明式验收、基线回归与真实证据，
        # 不再把“体检/规则数量”当主卖点；精确哈希、CI run 与对账台账留在验收页。
        for phrase in ("把“不能改坏什么”写成可执行测试", "## 从“体检”到“声明式验收 + 基线回归”",
                       "## 60 秒跑通声明式样例", "python scripts/demo_declarative.py",
                       "examples/declarative-acceptance", "不是 AI 生成",
                       "good-board", "dup-refdes", "typec-breath-led",
                       "docs/assets/studio-v031-realpass.png", "219",
                       "## 演示视频", "docs/media/EPRJ3-Doctor-Usage-Guide.mp4",
                       "docs/media/EPRJ3-Doctor-Usage-Guide.srt", "docs/media/EPRJ3-Doctor-Usage-Guide-cover.png",
                       "Fish Audio", "无背景音乐", "#嘉立创EDA AI生态热身赛",
                       "## 与官方 DRC 的公开工程对照", "docs/OFFICIAL_CLI_LOOP.md",
                       "66.7%", "0/0，分母为零，不可估计", "0.0005 mm", "0.002 mm", "eprj3-doctor demo",
                       "docs/OFFICIAL_DRC_BENCHMARK.md", "benchmarks/official-drc-vs-doctor/summary.json",
                       "docs/INTEGRATION_EASYEDA_CLI.md", "docs/MODEL_COMPATIBILITY.md",
                       "## 诚实边界与版本关系", "docs/KNOWN_LIMITATIONS.md", "docs/history/README.md",
                       "## 真实试用与反馈", "acceptance_feedback.yml", "rule_feedback.yml", "compat_test.yml",
                       "ACCEPTANCE.md", "docs/release/V0.3.1_RELEASE_NOTES.md",
                       "7 家厂商、7 个模型、28 次真实调用核心通过", "规则执行是底层手段"):
            self.assertIn(phrase, details)
        for heavy in ("2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047",
                      "7b7150bc71a03ef7f16eb05b75328ca7609ce0caa48e0786159d419e8c6ef49a",
                      "50134801752", "50152996486", "Release 数字 ID"):
            self.assertNotIn(heavy, root)
        # 当前主推成片是仓内 Fish 纯人声的完整项目使用指南；成片说明已随详细内容迁入 docs。
        self.assertIn("EPRJ3 Doctor｜把设计意图写成可执行测试：完整项目使用指南", details)
        self.assertIn("4 分 31.73 秒", details)
        self.assertIn("Fish Audio 普通话纯人声，无背景音乐", details)
        self.assertIn("无底框与胶囊", details)
        self.assertIn("INCONCLUSIVE", details)
        self.assertNotIn("EPRJ3-Doctor-Supplement", details)
        self.assertNotIn("4 分 37.57 秒", details)
        self.assertNotIn("未纳入本片录制范围", details)
        self.assertNotIn("DRC_BENCHMARK_PLACEHOLDER", details)
        self.assertNotIn("VIDEO_SUPPLEMENT_PLACEHOLDER", details)
        positions = [details.index(h) for h in ("把“不能改坏什么”写成可执行测试", "## 从“体检”到“声明式验收 + 基线回归”",
                                               "## 60 秒跑通声明式样例", "## 官方 CLI 真实闭环",
                                               "## 与官方 DRC 的公开工程对照", "## 基础规则检查仍然可用",
                                               "## Studio 与可选 AI 解读", "## 演示视频", "## 诚实边界与版本关系")]
        self.assertEqual(positions, sorted(positions))
        for phrase in ("v0.3.1 验收台账", "unsigned prerelease 已发布", "486897742",
                       "054d81464463d61e34c6f6137f83ca15762787b5",
                       "c923aeae54c7f46369a682ec7fe10880239c2079",
                       "205", "219", "14", "7/7", "13/13", "8/8", "1121", "1115", "discovered",
                       "docs/history/ACCEPTANCE_v0.2.2.md", "wheel-real-gate.json",
                       "cli-gates-validation.json", "50134801752", "242 passed", "NotSigned", "演示视频"):
            self.assertIn(phrase, acc)
        rn31 = read("docs/release/V0.3.1_RELEASE_NOTES.md")
        self.assertEqual(rn31.splitlines()[0], "# EPRJ3 Doctor Studio 0.3.1 - Studio standalone pads and native POLYGON rendering (unsigned prerelease)")
        for phrase in ("486897742", "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1",
                       "054d81464463d61e34c6f6137f83ca15762787b5",
                       "c923aeae54c7f46369a682ec7fe10880239c2079", "prerelease=true", "draft=false",
                       "50133043564", "50134801752", "completed/success", "NotSigned", "timestamped=false",
                       "2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047",
                       "7b7150bc71a03ef7f16eb05b75328ca7609ce0caa48e0786159d419e8c6ef49a",
                       "a337d0547e2d6d53ea39e20af4fe857c009edf24d2be84623cb382bad025c1a4",
                       "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38",
                       "072d9c2e72280fd71c092c194d84660141997d424c4d3496843d773141f55f06",
                       "非本次重建", "非新客户端验证", "242 passed", "1121", "1115", "219", "14",
                       "RealPassKeyBand", "verify_build.py", "演示视频", "外部盲测", "未重测"):
            self.assertIn(phrase, rn31)
        # 旧 README / 旧验收原文迁入 docs/history 后保持可追溯，旧发布细节不删除。
        for phrase in ("v0.2.2 已作为 unsigned prerelease", "packaging/PYPI_README.md", "旧 v0.2.1 wheel 不改",
                       "1116", "unresolved=0", "approved_roots=12", "first_party_roots=5", "292", "52",
                       "238 项", "27 文件", "7/7", "50111087730", "c27e1f0cbb15877b12d82a85b1dda69f6331e876"):
            self.assertIn(phrase, old_root)
        for phrase in ("v0.2.2 已发布验收台账（unsigned prerelease）", "c27e1f0cbb15877b12d82a85b1dda69f6331e876",
                       "test_v022_baseline_trust", "test_v022_pin_classification", "raw_board_uuid",
                       "snapshot_semantic_inconsistency", "1096", "1091", "FileVersion `0.2.1.0`",
                       "50111087730", "NotSigned"):
            self.assertIn(phrase, old_acc)
        for phrase in ("v0.2.2 已发布回填", 'readme = "packaging/PYPI_README.md"', "旧 v0.2.1 wheel 不改",
                       "构建时冻结的预发布草案", "files_scanned=1116", "unresolved=0", "approved_roots=12",
                       "first_party_roots=5", "292", "52", "238", "7/7", "1093", "1088", "1096", "1091",
                       "50111087730", "completed/success", "8 个 jobs", "最终发布源码提交"):
            self.assertIn(phrase, status)
        for phrase in ("v0.2.2 公开发行说明（unsigned prerelease）", "c27e1f0cbb15877b12d82a85b1dda69f6331e876",
                       "ed3dfad021dda8a7a6e8f45088023c6ac42dde28", "486751144", "N-01", "14",
                       "C-R09", "9", "v4", "raw_board_uuid", "snapshot_semantic_inconsistency",
                       "packaging/PYPI_README.md", "旧 v0.2.1 wheel 不改", "1116", "unresolved=0",
                       "292", "52", "7/7", "238", "27", "50111087730", "可选 BOM 归一未实施"):
            self.assertIn(phrase, notes)
        for phrase in ("v0.2.2 已发布 unsigned prerelease", "packaging/PYPI_README.md", "旧 v0.2.1 wheel 不改",
                       "4768", "eprj3_doctor-0.2.2-py3-none-any.whl", "50111087730", "1116", "unresolved=0"):
            self.assertIn(phrase, ver)
        for text in (root, acc, old_root, old_acc, status, notes, ver):
            self.assertNotIn("v0.2.2 整改候选，尚未发布", text)
            self.assertNotIn("v0.2.2 代码/合规整改候选", text)
        hist = read("docs/release/V0.2.1_RELEASE_NOTES.md")
        self.assertIn("不是 v0.2.2", hist); self.assertIn("旧 v0.2.1 wheel 不改", hist)
        self.assertIn("486751144", hist)

    def test_release_notes_record_actual_v022_publication(self) -> None:
        rn = read("docs/RELEASE_NOTES.md")
        self.assertEqual(rn.splitlines()[0], "# EPRJ3 Doctor Studio v0.2.2 公开发行说明（unsigned prerelease）")
        for phrase in ("prerelease=true", "draft=false", "486751144",
                       "https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2",
                       "EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)",
                       "c27e1f0cbb15877b12d82a85b1dda69f6331e876", "ed3dfad021dda8a7a6e8f45088023c6ac42dde28",
                       "eprj3_doctor-0.2.2-py3-none-any.whl", "00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916",
                       "EPRJ3-Doctor-Studio-Windows-x64.zip", "435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f",
                       "eprj3-doctor_v0.3.2.eext", "f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38",
                       "eprj3-doctor-0.2.2-source.zip", "9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54",
                       "SHA256SUMS.txt", "ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f",
                       "1093", "1088", "1096", "1091", "official-validator", "3/3", "238", "1116", "50111087730",
                       "completed/success", "8 个 jobs", "NotSigned", "timestamped=false", "4768",
                       "旧 v0.2.1 wheel 不改", "不是新构建字节", "git archive", "可选 BOM 归一未实施",
                       "旧历史", "未撤回", "11 个旧派生目录/265"):
            self.assertIn(phrase, rn)
        for stale in ("草案状态", "整改与候选发行说明", "v0.2.2 尚未发布", "待回填", "<PUBLISH_", "<WHEEL_SHA256>"):
            self.assertNotIn(stale, rn)
        hist = read("docs/release/V0.2.1_RELEASE_NOTES.md")
        self.assertIn("v0.2.1 历史公开发行说明（unsigned prerelease）", hist.splitlines()[0])
        for phrase in ("486652121", "36d5e0d5917a20dbd5409f51c18d130006722a7e",
                       "f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5",
                       "815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f",
                       "discovered **1001**", "passed **999**", "a4dee41", "50098405085",
                       "11 个旧 easyeda 派生", "265 个文件", "244 项", "旧 v0.2.1 wheel 不改", "不是 v0.2.2"):
            self.assertIn(phrase, hist)
        hist0 = read("docs/release/V0.2.0_RELEASE_NOTES.md")
        self.assertIn("v0.2.0 历史公开发行说明（unsigned prerelease）", hist0.splitlines()[0])
        self.assertIn("不代表 v0.2.1 或后续 v0.2.2 的状态", hist0)
        self.assertIn("当前 v0.2.2 已作为 unsigned prerelease 发布", hist0)
        self.assertIn("旧 CC1 历史材料", hist0)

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
                       "caa6932ca177d81c5841bf4b7c7a1f3716039ee8", "unsigned prerelease",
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

    def test_mit_fixture_notice_has_verified_hashes_and_old_example_removed(self) -> None:
        self.assertFalse((REPO / "tests/fixtures/eprj3-example").exists(),
                         "旧 easyeda 直接样例目录应已从当前树删除")
        notice = read("tests/fixtures/mit-example/NOTICE.md")
        self.assertIn(self.TY_VENDOR, notice)
        self.assertIn(self.TY_REV, notice)
        self.assertIn("Permission is hereby granted, free of charge", notice)
        self.assertIn("Copyright (c) 2026 Jeason Liu (linxi27667)", notice)
        self.assertIn("派生修改声明", notice)
        self.assertIn("Designator", notice)
        self.assertIn("100 mil", notice)
        self.assertIn("不是上游原样副本", notice)
        self.assertNotIn("许可：MIT（easyeda-format-skill", notice)
        table = dict(re.findall(r"\|\s*`([^`]+)`[^|]*\|\s*`([0-9a-f]{64})`\s*\|", notice))
        fixture = REPO / "tests/fixtures/mit-example"
        actual = {p.relative_to(fixture).as_posix(): sha256(p) for p in fixture.rglob("*") if p.is_file() and p.name != "NOTICE.md"}
        self.assertEqual(len(table), 5)
        self.assertEqual(table, actual)
        self.assertIn("f79a2cf14f495b477ddd33e7205c0bb00fbc457a49e95e89bc102d43b3e2e405", notice)
        self.assertIn("a668643e08c6d991026fecf1694af8a3765411d681cabb1693e150ed1a358490", notice)
        # v0.2.2 当前树已按台账迁移；旧 v0.2.1 残余/旧历史风险仍须如实保留为历史，不称旧历史清零。
        self.assertIn("approved_roots=12", read("THIRD_PARTY_NOTICES.md"))
        self.assertIn("first_party_roots=5", read("THIRD_PARTY_NOTICES.md"))
        for rel in ("THIRD_PARTY_NOTICES.md", "README.md", "ACCEPTANCE.md",
                    "docs/RELEASE_STATUS.md", "docs/legal/THIRD_PARTY_PROVENANCE.md"):
            text = read({"README.md": "docs/README_DETAILS.md", "ACCEPTANCE.md": "docs/history/ACCEPTANCE_v0.4.1_release_ledger.md"}.get(rel, rel))
            with self.subTest(doc=rel):
                self.assertIn("265", text)
                self.assertIn("旧", text)
                self.assertIn("未撤回", text)
                self.assertNotIn("当前树仍有 11 个旧 easyeda 派生", text)
        self.assertNotIn("许可风险已清零", read("README.md") + read("THIRD_PARTY_NOTICES.md"))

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
        history_v021 = read("docs/release/V0.2.1_RELEASE_NOTES.md")
        self.assertIn("NotSigned", status)
        self.assertNotIn("未构建 wheel/EXE", status)
        self.assertIn(eext_published, status)
        for t in (history_v021,):
            self.assertIn("复用", t)
            self.assertIn(eext_published, t)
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
        notices = read("THIRD_PARTY_NOTICES.md")
        self.assertIn(eext_rebuilt, notices)
        if actual == eext_rebuilt:
            self.assertNotEqual(eext_published, eext_rebuilt)
            self.assertIn("JSZip", notices)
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
            self.assertEqual(json.loads(read("extensions/lceda/" + rel))["version"], "0.3.3")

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
