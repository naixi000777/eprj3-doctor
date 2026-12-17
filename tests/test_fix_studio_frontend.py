"""FIX-08/36/37/39 Studio 与 Windows 首页静态边界回归（标准库 + 可选真实 Chrome/CDP）。

分层：
- 标准库 HTTP 测试：CSP 响应头、同前缀兄弟目录穿越（Studio 与 launcher）、launcher 无工程 409。
- tests/studio_frontend_chromium.mjs：真实 Chrome/CDP 验证动态 XSS、错误路径、键盘/弹窗/对比度/无障碍名称。
"""
from __future__ import annotations

import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from eprj3_doctor import studio as studio_mod  # noqa: E402
from eprj3_doctor.studio import STUDIO_CSP, StudioState, _make_handler, _resolve_static_file  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "good-board" / "project"


def _directives(csp: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for part in csp.split(";"):
        bits = part.strip().split()
        if bits:
            out[bits[0]] = bits[1:]
    return out


def _request(port: int, path: str, method: str = "GET", body: str | None = None,
             headers: dict[str, str] | None = None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        data = resp.read()
        return resp.status, {k.lower(): v for k, v in resp.getheaders()}, data
    finally:
        conn.close()


def _serve(handler):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port, thread


def _stop(httpd, thread):
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=10)


class StudioStaticBoundaryTests(unittest.TestCase):
    def test_index_has_strict_csp_and_no_inline_script(self):
        state = StudioState(FIXTURE)
        httpd, port, thread = _serve(_make_handler(state))
        try:
            status, headers, raw = _request(port, "/")
            self.assertEqual(status, 200)
            self.assertEqual(headers.get("content-security-policy"), STUDIO_CSP)
            self.assertEqual(headers.get("x-content-type-options"), "nosniff")
            self.assertEqual(headers.get("referrer-policy"), "no-referrer")
            d = _directives(STUDIO_CSP)
            self.assertEqual(d["default-src"], ["'none'"])
            self.assertEqual(d["script-src"], ["'self'"])
            self.assertNotIn("'unsafe-inline'", d["script-src"])
            self.assertNotIn("'unsafe-eval'", d["script-src"])
            self.assertEqual(d["object-src"], ["'none'"])
            self.assertEqual(d["base-uri"], ["'none'"])
            self.assertEqual(d["frame-ancestors"], ["'none'"])
            self.assertEqual(d["form-action"], ["'none'"])
            self.assertEqual(d["connect-src"], ["'self'"])
            # 说明兼容取舍：动态样式属性仍允许内联；脚本与对象来源保持严格。
            self.assertIn("'unsafe-inline'", d["style-src"])
            html = raw.decode("utf-8")
            scripts = re.findall(r"<script\b[^>]*>", html, flags=re.I)
            self.assertTrue(scripts)
            for tag in scripts:
                self.assertIn("src=", tag.lower(), f"发现内联脚本: {tag}")
            self.assertNotRegex(html, r"(?i)\s+on[a-z]+\s*=")
            self.assertIn('role="dialog"', html)
            self.assertIn('aria-modal="true"', html)
            self.assertIn('role="img"', html)

            status, headers, raw = _request(port, "/static/app.js")
            self.assertEqual(status, 200)
            self.assertIn("javascript", headers.get("content-type", ""))
            self.assertEqual(headers.get("x-content-type-options"), "nosniff")
            self.assertTrue(raw.startswith(b"/*"))
        finally:
            _stop(httpd, thread)

    def test_studio_same_prefix_sibling_directory_is_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base = root / "studio_static"
            evil = root / "studio_static_evil"
            base.mkdir()
            evil.mkdir()
            (base / "ok.txt").write_text("public-ok", encoding="utf-8")
            (evil / "secret.txt").write_text("TOP-SECRET-SIBLING", encoding="utf-8")

            # 直接验证 helper：同前缀不是子目录
            self.assertIsNone(_resolve_static_file(base, "../studio_static_evil/secret.txt"))
            self.assertIsNone(_resolve_static_file(base, r"..\studio_static_evil\secret.txt"))
            self.assertEqual(_resolve_static_file(base, "ok.txt"), (base / "ok.txt").resolve())

            with mock.patch.object(studio_mod, "_STATIC_DIR", base):
                httpd, port, thread = _serve(_make_handler(StudioState(FIXTURE)))
                try:
                    status, _, data = _request(port, "/static/ok.txt")
                    self.assertEqual(status, 200)
                    self.assertEqual(data, b"public-ok")
                    # 旧实现 str(target).startswith(str(base)) 会误放行这两个同前缀兄弟路径。
                    for path in ("/static/../studio_static_evil/secret.txt",
                                 "/static/..%5cstudio_static_evil%5csecret.txt"):
                        status, _, data = _request(port, path)
                        self.assertEqual(status, 404, path)
                        self.assertNotIn(b"TOP-SECRET-SIBLING", data)
                    status, _, data = _request(port, r"/static/..\studio_static_evil\secret.txt")
                    self.assertEqual(status, 404)
                    self.assertNotIn(b"TOP-SECRET-SIBLING", data)
                finally:
                    _stop(httpd, thread)


class LauncherBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        windows_dir = ROOT / "packaging" / "windows"
        if str(windows_dir) not in sys.path:
            sys.path.insert(0, str(windows_dir))
        from launcher import server as launcher_server
        from launcher.state import StateHolder
        cls.launcher_server = launcher_server
        cls.StateHolder = StateHolder

    def _start(self):
        holder = self.StateHolder()
        ctx = self.launcher_server.AppContext(holder)
        httpd, port = self.launcher_server.make_server(holder, ctx, 0)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        return httpd, port, thread

    def test_launcher_studio_csp_home_csp_and_no_project_409(self):
        httpd, port, thread = self._start()
        try:
            status, headers, raw = _request(port, "/studio")
            self.assertEqual(status, 200)
            self.assertEqual(headers.get("content-security-policy"), STUDIO_CSP)
            self.assertEqual(headers.get("x-content-type-options"), "nosniff")
            html = raw.decode("utf-8")
            self.assertIn('<script src="/home/static/studio-bridge.js"></script>', html)
            self.assertIn('role="dialog"', html)
            self.assertIn('id="btn-home"', html)
            self.assertIn('id="btn-retry"', html)

            status, headers, raw = _request(port, "/api/state")
            self.assertEqual(status, 409)
            body = json.loads(raw.decode("utf-8"))
            self.assertEqual(body.get("error"), "no_project")

            status, _, raw = _request(port, "/api/run", method="POST", body="{}",
                                      headers={"Content-Type": "application/json"})
            self.assertEqual(status, 409)
            self.assertEqual(json.loads(raw.decode("utf-8")).get("error"), "no_project")

            status, headers, raw = _request(port, "/")
            self.assertEqual(status, 200)
            self.assertEqual(headers.get("content-security-policy"), STUDIO_CSP)
            home = raw.decode("utf-8")
            self.assertIn('id="dropzone" role="button"', home)
            self.assertIn('id="btn-retry-refresh"', home)
            self.assertIn('aria-modal="true"', home)

            status, headers, raw = _request(port, "/home/static/home.js")
            self.assertEqual(status, 200)
            self.assertIn("javascript", headers.get("content-type", ""))
            js = raw.decode("utf-8")
            self.assertIn("function apiError", js)
            self.assertIn("err.name = 'ApiError'", js)
            self.assertIn("if (!r.ok)", js)
            self.assertIn("请确认应用仍在运行", js)
        finally:
            _stop(httpd, thread)

    def test_launcher_static_same_prefix_sibling_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base = root / "launcher_static"
            evil = root / "launcher_static_evil"
            base.mkdir()
            evil.mkdir()
            (base / "ok.txt").write_text("launcher-public", encoding="utf-8")
            (evil / "secret.txt").write_text("TOP-SECRET-LAUNCHER", encoding="utf-8")
            holder = self.StateHolder()
            ctx = self.launcher_server.AppContext(holder)
            with mock.patch.object(self.launcher_server.appinfo, "launcher_static_dir", return_value=base):
                httpd, port = self.launcher_server.make_server(holder, ctx, 0)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                status, _, data = _request(port, "/home/static/ok.txt")
                self.assertEqual(status, 200)
                self.assertEqual(data, b"launcher-public")
                for path in ("/home/static/../launcher_static_evil/secret.txt",
                             "/home/static/..%5clauncher_static_evil%5csecret.txt"):
                    status, _, data = _request(port, path)
                    self.assertEqual(status, 404, path)
                    self.assertNotIn(b"TOP-SECRET-LAUNCHER", data)
                status, _, data = _request(port, r"/home/static/..\launcher_static_evil\secret.txt")
                self.assertEqual(status, 404)
                self.assertNotIn(b"TOP-SECRET-LAUNCHER", data)
            finally:
                _stop(httpd, thread)


class ChromiumFrontendTests(unittest.TestCase):
    def _run_chrome_script(self, script_name: str, summary_pattern: str):
        if os.environ.get("EPRJ3_SKIP_BROWSER") == "1":
            self.skipTest("EPRJ3_SKIP_BROWSER=1")
        node = shutil.which("node")
        browsers = [
            os.environ.get("EPRJ3_CHROME", ""),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
        if not node or not any(p and Path(p).is_file() for p in browsers):
            self.skipTest("未找到 Node 或 Chrome/Edge，真实浏览器层未执行")
        script = ROOT / "tests" / script_name
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        proc = subprocess.run([node, str(script)], cwd=ROOT, env=env, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=180)
        details = f"exit={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        self.assertEqual(proc.returncode, 0, details)
        self.assertRegex(proc.stdout, summary_pattern, details)

    def test_real_chrome_cdp_frontend_regressions(self):
        self._run_chrome_script("studio_frontend_chromium.mjs", r"Chromium CDP: \d+ passed, 0 failed")

    def test_real_chrome_polygon_and_standalone_regression(self):
        """v0.3.1:合成双板 fixture 真实 Chrome 验证原生 POLYGON 与 standalone 渲染/命中。"""
        self._run_chrome_script("studio_geometry_chromium.mjs", r"Studio geometry CDP: \d+ passed, 0 failed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
