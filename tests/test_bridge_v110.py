"""扩展本地只读直连桥（eprj3-doctor bridge）单元测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from eprj3_doctor import cli
from eprj3_doctor.bridge import BRIDGE_SCHEMA, BridgeState, _make_bridge_handler

REPO = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).parent / "fixtures" / "good-board" / "project"


class BridgeStateTests(unittest.TestCase):
    def test_demo_bridge_produces_1_pass_4_fail_and_check_report(self) -> None:
        st = BridgeState(demo=True)
        try:
            health = st.health_payload()
            self.assertTrue(health["ok"])
            self.assertEqual(health["schema_version"], BRIDGE_SCHEMA)
            self.assertEqual(health["mode"], "demo")
            self.assertTrue(health["demo"])
            self.assertTrue(health["has_spec"])
            self.assertTrue(health["has_baseline"])
            self.assertEqual(health["rules_total"], 13)
            self.assertEqual(health["assertions_total"], 18)

            rep = st.report_payload()
            self.assertEqual(rep["schema_version"], BRIDGE_SCHEMA)
            self.assertEqual(rep["mode"], "demo")
            self.assertIsNotNone(rep["design_test_report"])
            self.assertEqual(rep["design_test_report"]["overall_status"], "FAIL")
            self.assertEqual(rep["design_test_report"]["counts"]["pass"], 1)
            self.assertEqual(rep["design_test_report"]["counts"]["fail"], 4)

            by_id = {r["id"]: r for r in rep["design_test_report"]["results"]}
            self.assertAlmostEqual(by_id["I01-J1-ANCHOR"]["actual"]["displacement_mm"], 1.27, places=6)

            check_findings = rep["check_report"]["findings"]
            e004 = [f for f in check_findings if f.get("rule_id") == "E004"]
            self.assertEqual(len(e004), 2)
            self.assertIsNotNone(rep["verified_fix"])
            self.assertIn("verdict", rep["verified_fix"])
        finally:
            st.close()

    def test_requires_project_without_demo(self) -> None:
        with self.assertRaises(ValueError):
            BridgeState(None, demo=False)


class BridgeHttpSecurityAndRefreshTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="eprj3-bridge-http-")
        self.proj = Path(self._tmp.name) / "project"
        shutil.copytree(FIXTURE, self.proj)
        self.token = "testtoken12345678"
        self.state = BridgeState(self.proj)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_bridge_handler(self.state, self.token))
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)
        self.state.close()
        self._tmp.cleanup()

    def _req(self, path: str, *, method: str = "GET", headers: dict[str, str] | None = None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            method=method,
            headers=headers or {},
        )
        return urllib.request.urlopen(req, timeout=10)

    def test_security_matrix_and_cors(self) -> None:
        # 无 token -> 401
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._req("/api/ext/health")
        self.assertEqual(cm.exception.code, 401)
        self.assertEqual(json.loads(cm.exception.read().decode("utf-8"))["error"], "unauthorized")

        # 错误 token -> 401
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._req("/api/ext/report", headers={"X-EPRJ3-Bridge-Token": "wrong-token"})
        self.assertEqual(cm.exception.code, 401)

        # 非回环 Host -> 403
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._req(
                "/api/ext/health",
                headers={"Host": "evil.example", "X-EPRJ3-Bridge-Token": self.token},
            )
        self.assertEqual(cm.exception.code, 403)
        self.assertEqual(json.loads(cm.exception.read().decode("utf-8"))["error"], "forbidden_host")

        # POST 只读拦截 -> 405
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._req("/api/ext/report", method="POST", headers={"X-EPRJ3-Bridge-Token": self.token})
        self.assertEqual(cm.exception.code, 405)

        # OPTIONS 预检 -> 204 含 CORS 与 Private Network Access 头
        with self._req(
            "/api/ext/report",
            method="OPTIONS",
            headers={"Origin": "https://pro.lceda.cn"},
        ) as resp:
            self.assertEqual(resp.status, 204)
            self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "https://pro.lceda.cn")
            self.assertEqual(resp.headers.get("Access-Control-Allow-Private-Network"), "true")

        # 外来 Origin + 正确 token GET -> 200 且回显 Origin
        with self._req(
            "/api/ext/health",
            headers={"Origin": "https://pro.lceda.cn", "X-EPRJ3-Bridge-Token": self.token},
        ) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "https://pro.lceda.cn")
            data = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(data["ok"])

        # Bearer 令牌同样受支持
        with self._req(
            "/api/ext/report",
            headers={"Authorization": f"Bearer {self.token}"},
        ) as resp:
            self.assertEqual(resp.status, 200)
            rep = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(rep["schema_version"], BRIDGE_SCHEMA)
            self.assertFalse(rep["refreshed"])

    def test_refresh_reloads_disk_changes(self) -> None:
        with self._req(
            "/api/ext/report",
            headers={"X-EPRJ3-Bridge-Token": self.token},
        ) as resp:
            before = json.loads(resp.read().decode("utf-8"))
        before_e004 = [f for f in before["check_report"]["findings"] if f.get("rule_id") == "E004"]
        self.assertEqual(len(before_e004), 0)

        # 在磁盘上把 GND 干线削细到 4 mil，触发 E004
        from eprj3_doctor.demo_declarative import _edit_pcb_record

        pcb_path = self.proj / "pcb" / "PCB1.epcb2"
        _edit_pcb_record(
            pcb_path,
            "LINE",
            "synth_track_gnd_a",
            "width",
            "10",
            "4",
            label="GND 干线 A",
            why="refresh test",
        )

        with self._req(
            "/api/ext/report?refresh=1",
            headers={"X-EPRJ3-Bridge-Token": self.token},
        ) as resp:
            after = json.loads(resp.read().decode("utf-8"))
        self.assertTrue(after["refreshed"])
        after_e004 = [f for f in after["check_report"]["findings"] if f.get("rule_id") == "E004"]
        self.assertGreaterEqual(len(after_e004), 1)


class BridgeCliTests(unittest.TestCase):
    def test_bridge_help_and_missing_target_exit_codes(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "eprj3_doctor.cli", "bridge", "--help"],
            cwd=str(REPO),
            env={**__import__("os").environ, "PYTHONPATH": str(REPO / "src")},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("--demo", proc.stdout)

        rc = cli.main(["bridge"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
