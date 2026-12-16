"""可选 AI 诊断层测试：全部本地运行，无外网。

用 http.server.ThreadingHTTPServer 在 127.0.0.1:0 起一个模拟 OpenAI
/chat/completions 服务器，subprocess 跑真实 CLI 验证：成功路径、归档日志、
Markdown/终端渲染、配置缺失退出码 2、HTTP 500 降级、http 非 loopback 拒绝、
无 --ai-report 时报告与原来完全一致。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from eprj3_doctor.ai_report import build_request_body

REPO_ROOT = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO_ROOT / "tests" / "fixtures" / "good-board" / "project"
MISMATCH_BOARD = REPO_ROOT / "tests" / "fixtures" / "sch-pcb-mismatch" / "project"

MOCK_MODEL = "mock-dfm-1.0"
MOCK_API_KEY = "sk-mock-test-key"
CANNED_CONTENT = (
    "【根因分析】\n"
    "本次体检未发现 error / warning 级问题，8 项静态规则全部通过。\n"
    "【修复清单（按优先级排序）】\n"
    "1. 无需修复：以报告 summary 为准，当前工程体检通过。\n"
    "2. 可选优化：投板前按报告 BOM 汇总复核 LCSC C 号与位号数量一致性。"
)


def _canned_response(model: str) -> dict[str, Any]:
    return {
        "id": "chatcmpl-mock-0001",
        "object": "chat.completion",
        "created": 1760000000,
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": CANNED_CONTENT},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 120, "completion_tokens": 48, "total_tokens": 168},
    }


class _MockOpenAIHandler(BaseHTTPRequestHandler):
    """模拟 OpenAI 兼容 /v1/chat/completions；mode=http500 时返回 500。"""

    def do_POST(self) -> None:  # noqa: N802（http.server 约定命名）
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8"))
        except ValueError:
            body = None
        self.server.requests.append(  # type: ignore[attr-defined]
            {
                "path": self.path,
                "authorization": self.headers.get("Authorization"),
                "content_type": self.headers.get("Content-Type"),
                "body": body,
            }
        )
        if self.path != "/v1/chat/completions":
            self._respond(404, {"error": {"message": f"unknown path: {self.path}"}})
            return
        if self.server.mode == "http500":  # type: ignore[attr-defined]
            self._respond(500, {"error": {"message": "mock upstream exploded"}})
            return
        model = (body or {}).get("model") or MOCK_MODEL
        self._respond(200, _canned_response(model))

    def _respond(self, code: int, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: Any) -> None:  # 静默访问日志
        return


class _MockOpenAIServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self) -> None:
        self.mode = "ok"
        self.requests: list[dict[str, Any]] = []
        super().__init__(("127.0.0.1", 0), _MockOpenAIHandler)


class AiReportCliTest(unittest.TestCase):
    """--ai-report 端到端会话测试（subprocess + 本地 mock 服务器）。"""

    def setUp(self) -> None:
        self.server = _MockOpenAIServer()
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_address[1]}/v1"
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self._tmp.cleanup()

    def _run_check(
        self,
        extra_args: list[str],
        *,
        board: Path = GOOD_BOARD,
        mode: str = "ok",
        drop: tuple[str, ...] = (),
        env_overrides: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        self.server.mode = mode
        # 清掉宿主可能存在的 EPRJ3_AI_* 再按用例注入，保证可复现。
        env = {k: v for k, v in os.environ.items() if not k.startswith("EPRJ3_AI_")}
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        env["EPRJ3_AI_API_BASE"] = self.base_url
        env["EPRJ3_AI_API_KEY"] = MOCK_API_KEY
        env["EPRJ3_AI_MODEL"] = MOCK_MODEL
        # 确保 loopback 直连，不被宿主代理劫持。
        for key in ("NO_PROXY", "no_proxy"):
            env[key] = (env.get(key) or "") + ",127.0.0.1,localhost"
        for key in drop:
            env.pop(key, None)
        if env_overrides:
            env.update(env_overrides)
        return subprocess.run(
            [sys.executable, "-m", "eprj3_doctor.cli", "check", str(board), *extra_args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            cwd=REPO_ROOT,
            timeout=120,
            check=False,
        )

    def test_success_json_report_and_ai_log(self) -> None:
        """① 成功路径：退出码 0，JSON 含 ai_analysis，--ai-log 归档完整可复现。"""
        log_path = self.tmp_dir / "ai-run.json"
        proc = self._run_check(
            ["--format", "json", "--ai-report", "--ai-log", str(log_path)]
        )
        self.assertEqual(proc.returncode, 0, msg=f"STDERR:\n{proc.stderr}")
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["error"], 0)
        ai = report["ai_analysis"]
        self.assertEqual(ai["content"], CANNED_CONTENT)
        self.assertEqual(ai["model"], MOCK_MODEL)
        self.assertEqual(ai["api_base"], self.base_url)
        self.assertEqual(ai["usage"]["total_tokens"], 168)
        self.assertTrue(ai["requested_at"].endswith("+00:00"))

        log = json.loads(log_path.read_text(encoding="utf-8"))
        self.assertEqual(log["model"], MOCK_MODEL)
        self.assertEqual(log["api_base"], self.base_url)
        self.assertEqual(log["project_name"], report["project"]["name"])
        self.assertEqual(log["summary"], report["summary"])
        self.assertEqual(log["requested_at"], ai["requested_at"])
        rb = log["request_body"]
        self.assertEqual(rb["model"], MOCK_MODEL)
        self.assertEqual(rb["temperature"], 0.2)
        self.assertEqual(rb["messages"][0]["role"], "system")
        self.assertIn("严禁编造", rb["messages"][0]["content"])
        self.assertIn("【问题明细】", rb["messages"][1]["content"])
        self.assertIn("【规则目录简表】", rb["messages"][1]["content"])
        resp = log["response_body"]
        self.assertEqual(resp["choices"][0]["message"]["content"], CANNED_CONTENT)
        self.assertIn("usage", resp)

        # 服务端视角：恰好一次 POST，路径 / 鉴权 / 请求体与归档一致。
        self.assertEqual(len(self.server.requests), 1)
        req = self.server.requests[0]
        self.assertEqual(req["path"], "/v1/chat/completions")
        self.assertEqual(req["authorization"], f"Bearer {MOCK_API_KEY}")
        self.assertEqual(req["body"], rb)
        # API key 绝不落归档文件。
        self.assertNotIn(MOCK_API_KEY, log_path.read_text(encoding="utf-8"))

    def test_markdown_report_contains_ai_section(self) -> None:
        """② Markdown 追加「AI 诊断建议」节，且位于 BOM 汇总之后。"""
        proc = self._run_check(["--format", "markdown", "--ai-report"])
        self.assertEqual(proc.returncode, 0, msg=f"STDERR:\n{proc.stderr}")
        self.assertIn(f"## AI 诊断建议（模型：{MOCK_MODEL}）", proc.stdout)
        self.assertIn("【根因分析】", proc.stdout)
        self.assertLess(proc.stdout.index("## BOM 汇总"), proc.stdout.index("## AI 诊断建议"))

    def test_missing_api_key_exits_2_without_report(self) -> None:
        """③ 缺 EPRJ3_AI_API_KEY：退出码 2，stderr 清晰提示，不产出半成品。"""
        proc = self._run_check(
            ["--format", "json", "--ai-report"], drop=("EPRJ3_AI_API_KEY",)
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("EPRJ3_AI_API_KEY", proc.stderr)
        self.assertEqual(proc.stdout.strip(), "")
        self.assertEqual(self.server.requests, [])

    def test_server_500_degrades_to_static_report(self) -> None:
        """④ 服务端 500：好板退出码仍 0，ai_analysis.error 存在，stderr 警告。"""
        log_path = self.tmp_dir / "ai-error.json"
        proc = self._run_check(
            ["--format", "json", "--ai-report", "--ai-log", str(log_path)],
            mode="http500",
        )
        self.assertEqual(proc.returncode, 0, msg=f"STDERR:\n{proc.stderr}")
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["error"], 0)
        self.assertTrue(report["summary"]["passed"])
        self.assertIn("500", report["ai_analysis"]["error"])
        self.assertIn("警告", proc.stderr)
        self.assertIn("AI 诊断", proc.stderr)
        log = json.loads(log_path.read_text(encoding="utf-8"))
        self.assertIn("error", log)
        self.assertIn("request_body", log)
        self.assertIn("mock upstream exploded", str(log.get("response_body")))

    def test_non_localhost_http_base_rejected(self) -> None:
        """⑤ 非 localhost 的 http base 被拒绝（要求 https），不发请求、降级。"""
        proc = self._run_check(
            ["--format", "json", "--ai-report"],
            env_overrides={"EPRJ3_AI_API_BASE": "http://example.invalid/v1"},
        )
        self.assertEqual(proc.returncode, 0, msg=f"STDERR:\n{proc.stderr}")
        report = json.loads(proc.stdout)
        self.assertIn("https", report["ai_analysis"]["error"])
        self.assertIn("警告", proc.stderr)
        self.assertEqual(self.server.requests, [])

    def test_without_ai_flag_report_unchanged(self) -> None:
        """⑥ 无 --ai-report：即使 AI 环境变量齐全，报告也与原来完全一致。"""
        proc = self._run_check(["--format", "json"])
        self.assertEqual(proc.returncode, 0, msg=f"STDERR:\n{proc.stderr}")
        report = json.loads(proc.stdout)
        self.assertNotIn("ai_analysis", report)
        self.assertEqual(self.server.requests, [])
        # 与完全无 AI 环境变量的运行逐字节一致。
        baseline = self._run_check(
            ["--format", "json"],
            drop=("EPRJ3_AI_API_BASE", "EPRJ3_AI_API_KEY", "EPRJ3_AI_MODEL"),
        )
        self.assertEqual(proc.stdout, baseline.stdout)

    def test_missing_model_exits_2_and_cli_override_works(self) -> None:
        """缺 EPRJ3_AI_MODEL → 2；--ai-model 可覆盖并成功。"""
        proc = self._run_check(["--ai-report"], drop=("EPRJ3_AI_MODEL",))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("EPRJ3_AI_MODEL", proc.stderr)
        self.assertEqual(proc.stdout.strip(), "")

        proc2 = self._run_check(
            ["--format", "json", "--ai-report", "--ai-model", "cli-override-model"],
            drop=("EPRJ3_AI_MODEL",),
        )
        self.assertEqual(proc2.returncode, 0, msg=f"STDERR:\n{proc2.stderr}")
        report = json.loads(proc2.stdout)
        self.assertEqual(report["ai_analysis"]["model"], "cli-override-model")
        self.assertEqual(self.server.requests[-1]["body"]["model"], "cli-override-model")

    def test_ai_does_not_change_bad_board_exit_code(self) -> None:
        """坏板（2 条 E005 error）+ AI 成功：退出码仍 1，静态结论不变。"""
        proc = self._run_check(["--format", "json", "--ai-report"], board=MISMATCH_BOARD)
        self.assertEqual(proc.returncode, 1, msg=f"STDERR:\n{proc.stderr}")
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["error"], 2)
        self.assertFalse(report["summary"]["passed"])
        self.assertEqual(report["ai_analysis"]["content"], CANNED_CONTENT)

    def test_error_section_in_markdown_and_terminal(self) -> None:
        """失败时 Markdown / 终端均显示失败说明；--no-color 为纯文本。"""
        proc_md = self._run_check(["--format", "markdown", "--ai-report"], mode="http500")
        self.assertEqual(proc_md.returncode, 0, msg=f"STDERR:\n{proc_md.stderr}")
        self.assertIn("## AI 诊断建议", proc_md.stdout)
        self.assertIn("失败", proc_md.stdout)

        proc_txt = self._run_check(["--no-color", "--ai-report"], mode="http500")
        self.assertEqual(proc_txt.returncode, 0, msg=f"STDERR:\n{proc_txt.stderr}")
        self.assertIn("AI 诊断建议", proc_txt.stdout)
        self.assertIn("AI 诊断失败", proc_txt.stdout)
        self.assertNotIn("\033[", proc_txt.stdout)


class AiPromptBuildTest(unittest.TestCase):
    """请求体构造的纯本地单测：截断注明与反幻觉约束。"""

    def setUp(self) -> None:
        import os

        self._saved_temp = os.environ.pop("EPRJ3_AI_TEMPERATURE", None)

    def tearDown(self) -> None:
        import os

        if self._saved_temp is not None:
            os.environ["EPRJ3_AI_TEMPERATURE"] = self._saved_temp

    def test_prompt_truncation_and_grounding(self) -> None:
        findings = [
            {
                "rule_id": "E001",
                "rule_name": "未连接网络 / 悬空引脚",
                "severity": "error",
                "message": f"FINDING-{i:03d}",
                "location": {"designator": f"R{i}"},
                "extra": {},
            }
            for i in range(1, 61)
        ]
        report = {
            "project": {"name": "synthetic", "format": "folder", "files": {}},
            "summary": {"total_findings": 60, "error": 60, "warning": 0, "info": 0},
            "findings": findings,
            "bom": [],
        }
        body = build_request_body(report, model="m")
        self.assertEqual(body["temperature"], 0.2)
        self.assertIn("严禁编造", body["messages"][0]["content"])
        user = body["messages"][1]["content"]
        self.assertIn("共 60 条", user)
        self.assertIn("截断", user)
        self.assertIn("FINDING-050", user)
        self.assertNotIn("FINDING-051", user)
        self.assertIn("【规则目录简表】", user)
        self.assertIn("E005", user)


if __name__ == "__main__":
    unittest.main()
