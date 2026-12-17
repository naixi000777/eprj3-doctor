# -*- coding: utf-8 -*-
"""质量门工具函数单元测试：指纹排除 / 哈希树 / Markdown 链接 / 模式扫描 / import 分类。"""
from __future__ import annotations

import importlib
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parents[2] / "scripts" / "competition"
_PKG_NAME = "competition_qa_gate"
if _PKG_NAME not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        _PKG_NAME, _PKG_DIR / "__init__.py", submodule_search_locations=[str(_PKG_DIR)])
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[_PKG_NAME] = _mod
    _spec.loader.exec_module(_mod)
qa_common = importlib.import_module(f"{_PKG_NAME}.qa_common")

DEVPATH_PATTERNS = qa_common.DEVPATH_PATTERNS
SECRET_PATTERNS = qa_common.SECRET_PATTERNS
classify_third_party = qa_common.classify_third_party
fingerprint_aggregate = qa_common.fingerprint_aggregate
fingerprint_walk = qa_common.fingerprint_walk
hash_tree = qa_common.hash_tree
import_roots = qa_common.import_roots
is_known_followup = qa_common.is_known_followup
md_links = qa_common.md_links
read_json = qa_common.read_json
recompute_assertion_counts = qa_common.recompute_assertion_counts
scan_patterns = qa_common.scan_patterns


class TestFingerprint(unittest.TestCase):
    def test_excludes_generated_and_self_referential(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "src").mkdir()
            (repo / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "src" / "__pycache__").mkdir()
            (repo / "src" / "__pycache__" / "a.pyc").write_bytes(b"\x00")
            (repo / "src" / "build").mkdir()
            (repo / "src" / "build" / "junk.py").write_text("junk", encoding="utf-8")
            (repo / "src" / "_build_info.json").write_text("{}", encoding="utf-8")
            (repo / "src" / "SHA256SUMS.txt").write_text("self", encoding="utf-8")
            (repo / "src" / "run.log").write_text("log", encoding="utf-8")
            (repo / "pyproject.toml").write_text("[project]\nversion='0.1.0'\n", encoding="utf-8")
            files = fingerprint_walk(repo, ["src"], ["pyproject.toml"])
            self.assertEqual(set(files), {"src/a.py", "pyproject.toml"})

    def test_aggregate_order_independent(self):
        a = {"x.py": {"sha256": "aa"}, "y.py": {"sha256": "bb"}}
        b = {"y.py": {"sha256": "bb"}, "x.py": {"sha256": "aa"}}
        self.assertEqual(fingerprint_aggregate(a), fingerprint_aggregate(b))
        c = {"x.py": {"sha256": "aa"}, "y.py": {"sha256": "cc"}}
        self.assertNotEqual(fingerprint_aggregate(a), fingerprint_aggregate(c))

    def test_hash_tree_excludes_caches(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "f.txt").write_text("hello", encoding="utf-8")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "f.pyc").write_bytes(b"\x00")
            tree = hash_tree(root)
            self.assertEqual(set(tree), {"f.txt"})


class TestMarkdownLinks(unittest.TestCase):
    def test_links_and_images(self):
        text = "# t\n[doc](docs/a.md) ![img](assets/x.png)\n<img src=\"assets/y.svg\">\n[ext](https://e.com)\n"
        links = md_links(text)
        kinds = {(k, t) for k, t, _ in links}
        self.assertIn(("link", "docs/a.md"), kinds)
        self.assertIn(("image", "assets/x.png"), kinds)
        self.assertIn(("image", "assets/y.svg"), kinds)
        self.assertIn(("link", "https://e.com"), kinds)

    def test_anchor_and_title(self):
        links = md_links('[a](b.md#sec "title")')
        self.assertEqual(links[0][1], "b.md#sec")


class TestPatternScan(unittest.TestCase):
    def test_devpaths(self):
        # synthetic fixture for dev-path-scanner self-test, not a real machine path
        text = "path D:\\dshwork\\x and C:/Users/me/y\nclean line\n"
        findings = scan_patterns(text, DEVPATH_PATTERNS)
        self.assertEqual(len(findings), 2)
        self.assertEqual(findings[0]["line"], 1)

    def test_secrets(self):
        # synthetic fixture for secret-scanner self-test, not a real credential
        text = "key sk-abcdefghijklmnopqrstuvwx\nAKIA1234567890ABCDEF\n-----BEGIN RSA PRIVATE KEY-----\nnothing here\n"
        findings = scan_patterns(text, SECRET_PATTERNS)
        names = {f["pattern"] for f in findings}
        self.assertIn("openai-style-key", names)
        self.assertIn("aws-access-key", names)
        self.assertIn("private-key-block", names)

    def test_no_false_positive_on_plain_text(self):
        self.assertEqual(scan_patterns("普通中文文档，没有密钥。", SECRET_PATTERNS), [])


class TestImportScan(unittest.TestCase):
    def test_stdlib_and_relative_allowed(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "m.py"
            p.write_text("import os, json\nfrom . import x\nfrom eprj3_doctor import y\n", encoding="utf-8")
            roots = import_roots(p)
            self.assertEqual(classify_third_party(roots), set())

    def test_third_party_detected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "m.py"
            p.write_text("import requests\nfrom numpy import array\n", encoding="utf-8")
            self.assertEqual(classify_third_party(import_roots(p)), {"requests", "numpy"})


class TestReadJsonBom(unittest.TestCase):
    def test_utf8_bom_tolerated(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bom.json"
            p.write_bytes(b"\xef\xbb\xbf" + '{"a": 1}'.encode("utf-8"))
            self.assertEqual(read_json(p), {"a": 1})

    def test_plain_utf8(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "plain.json"
            p.write_text('{"b": "中文"}', encoding="utf-8")
            self.assertEqual(read_json(p), {"b": "中文"})


class TestRecomputeAssertions(unittest.TestCase):
    def test_group_filter_and_counts(self):
        runs = [
            {"group": "first-round", "assertions": [{"status": "PASS"}, {"status": "FAIL"}, {"status": "INCONCLUSIVE"}]},
            {"group": "A_self_review", "assertions": [{"status": "PASS"}, {"status": "PASS"}]},
        ]
        self.assertEqual(recompute_assertion_counts(runs, "first-round"),
                         {"total": 3, "pass": 1, "fail": 1, "inconclusive": 1, "error": 0, "skip": 0})
        self.assertEqual(recompute_assertion_counts(runs)["total"], 5)

    def test_empty(self):
        self.assertEqual(recompute_assertion_counts([])["total"], 0)


class TestKnownFollowup(unittest.TestCase):
    def test_extension_scope(self):
        self.assertTrue(is_known_followup("docs/final/extension/research/INDEX.md"))
        self.assertFalse(is_known_followup("docs/final/product/FAQ.md"))
        self.assertFalse(is_known_followup("docs/final/qa/QUALITY_GATE.md"))


class TestRolePatterns(unittest.TestCase):
    def test_detects_internal_references(self):
        from competition_qa_gate.qa_common import ROLE_PATTERNS
        text = "由 Lead 决定 D25，YG 转交 GPT 结论，win-integration 执行\n"
        names = {f["pattern"] for f in scan_patterns(text, ROLE_PATTERNS)}
        self.assertIn("internal-role-lead", names)
        self.assertIn("internal-decision-number", names)
        self.assertIn("internal-principal", names)
        self.assertIn("internal-role-swarm", names)

    def test_clean_text(self):
        from competition_qa_gate.qa_common import ROLE_PATTERNS
        self.assertEqual(scan_patterns("项目负责人协调，独立技术复验通过。", ROLE_PATTERNS), [])


class TestRegisteredCandidate(unittest.TestCase):
    def test_reads_registration(self):
        from competition_qa_gate.qa_artifacts import _registered_candidate
        from competition_qa_gate.qa_common import QaContext
        with tempfile.TemporaryDirectory() as td:
            lab = Path(td)
            d = lab / "release" / "pre-integration"
            d.mkdir(parents=True)
            (d / "SHA256SUMS-pre-integration.txt").write_text(
                "ABCDEF0123456789  EPRJ3-Doctor-Studio-Windows-x64.zip\n", encoding="utf-8")
            ctx = QaContext(repo=lab, lab=lab, phase="final-candidate", run_id="t",
                            evidence_dir=lab / "ev", work_dir=lab / "wk", core_gate={})
            h, name, source = _registered_candidate(ctx)
            self.assertEqual(h, "abcdef0123456789")
            self.assertEqual(name, "EPRJ3-Doctor-Studio-Windows-x64.zip")

    def test_fallback_constant(self):
        from competition_qa_gate.qa_artifacts import _registered_candidate, PRE_INTEGRATION_ZIP_SHA256
        from competition_qa_gate.qa_common import QaContext
        with tempfile.TemporaryDirectory() as td:
            lab = Path(td)
            ctx = QaContext(repo=lab, lab=lab, phase="pre-integration", run_id="t",
                            evidence_dir=lab / "ev", work_dir=lab / "wk", core_gate={})
            h, name, _ = _registered_candidate(ctx)
            self.assertEqual(h, PRE_INTEGRATION_ZIP_SHA256)


if __name__ == "__main__":
    unittest.main()