"""verify.py 统计语义回归（评审 P0.2）。

构造含 pass/fail/error/skip 的 suite，调用 verify.run_suite 断言五桶计数；
skip reason 含 REQUEST_TIMEOUT/冷启动 → INCONCLUSIVE；symlink 权限/无客户端 → SKIP（环境缺失）；
仅含 skip 的 suite 其 failed/errors 必为 0（退出码不受 SKIP/INCONCLUSIVE 影响）；
ARCHIVED 真实模型行从 compat-manifest 生成。

注意：合成用例的 TestCase 子类一律在函数内局部定义，避免被 unittest discover 当作真实用例收集。
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load_verify():
    spec = importlib.util.spec_from_file_location("verify_mod", REPO / "scripts" / "verify.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


verify = _load_verify()


def _mixed_suite() -> unittest.TestSuite:
    class Pass(unittest.TestCase):
        def test_ok(self) -> None:
            self.assertTrue(True)

    class Fail(unittest.TestCase):
        def test_fail(self) -> None:
            self.assertEqual(1, 2, "deliberate failure")

    class Error(unittest.TestCase):
        def test_error(self) -> None:
            raise RuntimeError("deliberate error")

    class SkipTimeout(unittest.TestCase):
        def test_timeout(self) -> None:
            self.skipTest("REQUEST_TIMEOUT after 240s")

    class SkipCold(unittest.TestCase):
        def test_cold(self) -> None:
            self.skipTest("headless render 冷启动 invoke 超时（环境性 flaky）")

    class SkipSymlink(unittest.TestCase):
        def test_symlink(self) -> None:
            self.skipTest("当前环境不支持创建符号链接")

    class SkipClient(unittest.TestCase):
        def test_client(self) -> None:
            self.skipTest("本机无嘉立创EDA客户端（CI 跳过）")

    return unittest.TestSuite([
        Pass("test_ok"),
        Fail("test_fail"),
        Error("test_error"),
        SkipTimeout("test_timeout"),
        SkipCold("test_cold"),
        SkipSymlink("test_symlink"),
        SkipClient("test_client"),
    ])


def _only_skips_suite() -> unittest.TestSuite:
    class SkipTimeout(unittest.TestCase):
        def test_timeout(self) -> None:
            self.skipTest("REQUEST_TIMEOUT after 240s")

    class SkipSymlink(unittest.TestCase):
        def test_symlink(self) -> None:
            self.skipTest("当前环境不支持创建符号链接")

    class SkipClient(unittest.TestCase):
        def test_client(self) -> None:
            self.skipTest("本机无嘉立创EDA客户端（CI 跳过）")

    return unittest.TestSuite([
        SkipTimeout("test_timeout"),
        SkipSymlink("test_symlink"),
        SkipClient("test_client"),
    ])


def _all_pass_suite() -> unittest.TestSuite:
    class Pass(unittest.TestCase):
        def test_ok(self) -> None:
            self.assertTrue(True)

    return unittest.TestSuite([Pass("test_ok")])


def _run_quiet(suite: unittest.TestSuite) -> dict:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return verify.run_suite(suite, "synthetic")


class ClassifySkipTest(unittest.TestCase):
    def test_timeout_and_cold_are_inconclusive(self) -> None:
        self.assertEqual(verify.classify_skip("REQUEST_TIMEOUT after 240s"), "INCONCLUSIVE")
        self.assertEqual(verify.classify_skip("headless render 冷启动 invoke 超时"), "INCONCLUSIVE")

    def test_environment_skips_are_skip(self) -> None:
        self.assertEqual(verify.classify_skip("当前环境不支持创建符号链接"), "SKIP")
        self.assertEqual(verify.classify_skip("本机无嘉立创EDA客户端（CI 跳过）"), "SKIP")
        self.assertEqual(verify.classify_skip(""), "SKIP")


class FiveBucketTest(unittest.TestCase):
    def test_mixed_suite_five_buckets(self) -> None:
        stats = _run_quiet(_mixed_suite())
        self.assertEqual(stats["discovered"], 7)
        self.assertEqual(stats["passed"], 1)
        self.assertEqual(stats["failed"], 1)
        self.assertEqual(stats["errors"], 1)
        self.assertEqual(stats["inconclusive"], 2)
        self.assertEqual(stats["skipped"], 2)
        # 五桶之和 == discovered（无遗漏、无重复计数）。
        self.assertEqual(sum(stats[k] for k in verify.BUCKETS), stats["discovered"])

    def test_only_skips_do_not_fail(self) -> None:
        stats = _run_quiet(_only_skips_suite())
        self.assertEqual(stats["discovered"], 3)
        self.assertEqual(stats["failed"], 0)
        self.assertEqual(stats["errors"], 0)
        self.assertEqual(stats["inconclusive"], 1)
        self.assertEqual(stats["skipped"], 2)
        self.assertEqual(stats["passed"], 0)

    def test_all_pass_suite(self) -> None:
        stats = _run_quiet(_all_pass_suite())
        self.assertEqual(stats["passed"], 1)
        self.assertEqual(stats["failed"], 0)
        self.assertEqual(stats["errors"], 0)
        self.assertEqual(stats["inconclusive"], 0)
        self.assertEqual(stats["skipped"], 0)


class ArchivedFromManifestTest(unittest.TestCase):
    def test_archived_line_generated_from_manifest(self) -> None:
        m = verify.load_compat_manifest()
        self.assertIsNotNone(m, "compat-manifest.json 缺失或不可读")
        t = m["totals"]
        name = verify.archived_ai_name(m)
        self.assertIn(f"{t['vendors']} vendors", name)
        self.assertIn(f"{t['models']} models", name)
        self.assertIn(
            f"{t['common_benchmark_runs']}+{t['extra_model_runs']}={t['total_runs']} runs", name
        )
        detail = verify.archived_ai_detail(m)
        self.assertIn("official_direct=0", detail)
        self.assertIn("docs/compat-manifest.json", detail)


if __name__ == "__main__":
    unittest.main()
