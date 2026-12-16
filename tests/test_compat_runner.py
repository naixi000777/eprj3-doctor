"""RC2 最终评审整改 Item1：run_compat_matrix 结果语义 mock 测试（不付费、不调真实模型）。

覆盖：正常响应/认证失败/模型不存在/超时/降级/空响应/模型不匹配/agy 成败/非法归档/
旧日志残留隔离；并回归「静态退出码正确但 AI 失败不得标 PASS」的假 PASS 缺陷。
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("rcm", REPO_ROOT / "scripts" / "run_compat_matrix.py")
rcm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rcm)


def _openai_ok(model="glm-5.4", content="体检结论：通过。"):
    return {"model": model, "response_body": {"id": "req-1", "model": model,
            "choices": [{"message": {"content": content}}]}}


def _agy_ok():
    return {"provider": "agy-cli", "response_body": {"provider": "agy-cli", "returncode": 0,
            "raw": json.dumps({"conversation_id": "c1", "status": "SUCCESS", "response": "体检通过"})}}


class ClassifyAiCallTest(unittest.TestCase):
    def test_normal_openai(self):
        ok, reason = rcm.classify_ai_call(_openai_ok(), "glm-5.4")
        self.assertTrue(ok)
        self.assertEqual(reason, "ok_openai")

    def test_auth_failure(self):
        d = {"model": "glm-5.4", "error": "401 Unauthorized", "response_body": {"error": {"code": "401"}}}
        ok, reason = rcm.classify_ai_call(d, "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "ai_error_or_degraded")

    def test_model_not_found(self):
        d = {"model": "deepseek-v4.1-flash-1214",
             "response_body": json.dumps({"error": {"message": "模型不存在", "code": "model_not_found"}})}
        ok, reason = rcm.classify_ai_call(d, "deepseek-v4.1-flash-1214")
        self.assertFalse(ok)
        self.assertEqual(reason, "model_error")

    def test_timeout_degraded(self):
        d = {"model": "glm-5.4", "error": "AI 诊断失败，已降级：timeout"}
        ok, reason = rcm.classify_ai_call(d, "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "ai_error_or_degraded")

    def test_empty_response_none(self):
        ok, reason = rcm.classify_ai_call({"model": "glm-5.4", "response_body": None}, "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "empty_response")

    def test_empty_choices(self):
        d = {"model": "glm-5.4", "response_body": {"model": "glm-5.4", "choices": []}}
        ok, reason = rcm.classify_ai_call(d, "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "empty_response")

    def test_empty_content(self):
        d = {"model": "glm-5.4", "response_body": {"model": "glm-5.4", "choices": [{"message": {"content": "  "}}]}}
        ok, reason = rcm.classify_ai_call(d, "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "empty_content")

    def test_model_mismatch(self):
        ok, reason = rcm.classify_ai_call(_openai_ok(model="other-model"), "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "model_mismatch")

    def test_agy_success(self):
        ok, reason = rcm.classify_ai_call(_agy_ok(), "gemini-4-hydrogen-high")
        self.assertTrue(ok)
        self.assertEqual(reason, "ok_agy")

    def test_agy_nonzero(self):
        d = _agy_ok()
        d["response_body"]["returncode"] = 1
        ok, reason = rcm.classify_ai_call(d, "gemini-4-hydrogen-high")
        self.assertFalse(ok)
        self.assertEqual(reason, "agy_nonzero_exit")

    def test_agy_empty(self):
        d = _agy_ok()
        d["response_body"]["raw"] = json.dumps({"conversation_id": "c1", "response": ""})
        ok, reason = rcm.classify_ai_call(d, "gemini-4-hydrogen-high")
        self.assertFalse(ok)
        self.assertEqual(reason, "agy_empty_response")

    def test_invalid_archive(self):
        ok, reason = rcm.classify_ai_call("not a dict", "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "archive_invalid")

    def test_unparseable_response(self):
        ok, reason = rcm.classify_ai_call({"model": "glm-5.4", "response_body": "{bad json"}, "glm-5.4")
        self.assertFalse(ok)
        self.assertEqual(reason, "unparseable_response")


class RunOneSemanticsTest(unittest.TestCase):
    """mock subprocess（不调真实模型），验证 static/ai 分离与旧日志隔离。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self._tmp.name)
        self.v = {"model": "glm-5.4", "base": "https://uuapi.io/v1", "key_env": "EPRJ3_KEY_ZHIPU"}

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, archive, returncode):
        def fake_run(cmd, **kw):
            idx = cmd.index("--ai-log")
            Path(cmd[idx + 1]).write_text(json.dumps(archive), encoding="utf-8")
            return subprocess.CompletedProcess(cmd, returncode)
        with mock.patch.object(rcm.subprocess, "run", side_effect=fake_run):
            return rcm.run_one("zhipu", self.v, "good-board", {}, "sk-test", self.run_dir)

    def test_static_pass_ai_pass(self):
        rec = self._run(_openai_ok(), 0)
        self.assertEqual(rec["status"], "PASS")
        self.assertTrue(rec["static_check_pass"])
        self.assertTrue(rec["ai_call_pass"])

    def test_false_pass_regression_static_ok_ai_fail(self):
        # 核心回归：静态退出码正确(0)但 AI 模型不存在 → 必须 FAIL，不得假 PASS。
        rec = self._run({"model": "glm-5.4", "response_body": json.dumps({"error": {"code": "model_not_found"}})}, 0)
        self.assertEqual(rec["status"], "FAIL")
        self.assertTrue(rec["static_check_pass"])
        self.assertFalse(rec["ai_call_pass"])

    def test_static_fail_ai_pass(self):
        rec = self._run(_openai_ok(), 1)  # good-board 期望 0，实际 1 → 静态失败
        self.assertEqual(rec["status"], "FAIL")
        self.assertFalse(rec["static_check_pass"])

    def test_degraded_not_pass(self):
        rec = self._run({"model": "glm-5.4", "error": "降级"}, 0)
        self.assertEqual(rec["status"], "FAIL")

    def test_stale_log_isolation(self):
        # 正式目录预置历史成功文件，但本轮临时目录无归档 → no_archive FAIL（不沿用历史）。
        formal = REPO_ROOT / "docs" / "ai-runs" / "glm-5.4-good-board.json"
        self.assertTrue(formal.is_file())  # 历史正式归档存在
        def fake_run(cmd, **kw):
            # 不写本轮临时归档（模拟本轮调用未产出有效归档）
            return subprocess.CompletedProcess(cmd, 0)
        with mock.patch.object(rcm.subprocess, "run", side_effect=fake_run):
            rec = rcm.run_one("zhipu", self.v, "good-board", {}, "sk-test", self.run_dir)
        self.assertEqual(rec["status"], "FAIL")
        self.assertEqual(rec["reason"], "no_archive")
        self.assertFalse(rec["ai_call_pass"])


if __name__ == "__main__":
    unittest.main()