"""AI 层 provider 与温度固定能力测试（本地 mock，无外网）。"""

from __future__ import annotations

import os
import subprocess
import unittest
from unittest import mock

from eprj3_doctor import ai_report
from eprj3_doctor.ai_report import AiReportError, build_request_body, request_ai_analysis, resolve_ai_config

MINIMAL_REPORT = {
    "project": {"name": "t", "format": "folder", "files": {}},
    "summary": {"total_findings": 0, "error": 0, "warning": 0, "info": 0, "by_rule": {}, "passed": True},
    "findings": [],
    "bom": [],
}

_AI_ENV_KEYS = ("EPRJ3_AI_API_KEY", "EPRJ3_AI_MODEL", "EPRJ3_AI_API_BASE", "EPRJ3_AI_PROVIDER", "EPRJ3_AI_TEMPERATURE")


class AiProviderConfigTest(unittest.TestCase):
    def setUp(self) -> None:
        self._saved = {k: os.environ.get(k) for k in _AI_ENV_KEYS}
        for k in _AI_ENV_KEYS:
            os.environ.pop(k, None)

    def tearDown(self) -> None:
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_temperature_env_override(self) -> None:
        os.environ["EPRJ3_AI_TEMPERATURE"] = "0"
        body = build_request_body(MINIMAL_REPORT, model="m")
        self.assertEqual(body["temperature"], 0.0)
        os.environ["EPRJ3_AI_TEMPERATURE"] = "not-a-number"
        with self.assertRaises(AiReportError):
            build_request_body(MINIMAL_REPORT, model="m")

    def test_openai_provider_requires_key(self) -> None:
        os.environ["EPRJ3_AI_MODEL"] = "m"
        with self.assertRaises(AiReportError):
            resolve_ai_config()

    def test_agy_provider_skips_key(self) -> None:
        os.environ["EPRJ3_AI_PROVIDER"] = "agy"
        os.environ["EPRJ3_AI_MODEL"] = "gemini-4-hydrogen-high"
        cfg = resolve_ai_config()
        self.assertEqual(cfg["provider"], "agy")
        self.assertEqual(cfg["api_key"], "")

    def test_agy_missing_cli_degrades(self) -> None:
        os.environ["EPRJ3_AI_PROVIDER"] = "agy"
        with mock.patch.object(ai_report.shutil, "which", return_value=None):
            with self.assertRaises(AiReportError) as ctx:
                request_ai_analysis(MINIMAL_REPORT, model="gemini-4-hydrogen-high", api_base="", api_key="")
        self.assertIn("agy", str(ctx.exception))

    def test_agy_success_capture_and_provider(self) -> None:
        os.environ["EPRJ3_AI_PROVIDER"] = "agy"
        fake = subprocess.CompletedProcess(args=[], returncode=0, stdout="诊断内容", stderr="")
        capture: dict = {}
        with mock.patch.object(ai_report.shutil, "which", return_value="agy"), mock.patch.object(
            ai_report.subprocess, "run", return_value=fake
        ) as run_mock:
            result = request_ai_analysis(
                MINIMAL_REPORT, model="gemini-4-hydrogen-high", api_base="", api_key="", capture=capture
            )
        self.assertEqual(result["provider"], "agy-cli")
        self.assertEqual(result["content"], "诊断内容")
        self.assertEqual(capture["request_body"]["provider"], "agy-cli")
        self.assertEqual(capture["response_body"]["returncode"], 0)
        cmd = run_mock.call_args[0][0]
        self.assertIn("--model", cmd)
        self.assertIn("gemini-4-hydrogen-high", cmd)

    def test_agy_nonzero_exit_raises(self) -> None:
        os.environ["EPRJ3_AI_PROVIDER"] = "agy"
        fake = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="boom")
        with mock.patch.object(ai_report.shutil, "which", return_value="agy"), mock.patch.object(
            ai_report.subprocess, "run", return_value=fake
        ):
            with self.assertRaises(AiReportError):
                request_ai_analysis(MINIMAL_REPORT, model="m", api_base="", api_key="")


if __name__ == "__main__":
    unittest.main()
