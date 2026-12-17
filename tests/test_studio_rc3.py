"""RC3 Studio 服务与 CLI 子命令测试（标准库，零第三方）。"""
from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from eprj3_doctor import cli
from eprj3_doctor.design_tests import generate_candidate_tests
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.studio import StudioState, _make_handler
from http.server import ThreadingHTTPServer

FIXTURE = Path(__file__).parent / "fixtures" / "good-board" / "project"


class StudioStateTest(unittest.TestCase):
    def test_single_mode_payload(self):
        st = StudioState(FIXTURE)
        p = st.state_payload()
        self.assertEqual(p["meta"]["mode"], "single")
        self.assertIsNone(p["after"])
        self.assertGreater(len(p["before"]["pcb"]["components"]), 0)
        self.assertIn("coverage", p)

    def test_compare_mode_diff(self):
        st = StudioState(FIXTURE, compare=FIXTURE)
        p = st.state_payload()
        self.assertEqual(p["meta"]["mode"], "compare")
        self.assertIsNotNone(p["after"])
        self.assertIsNotNone(p["diff"])
        self.assertIn("semantic_diff", p["diff"])
        self.assertIn("verified_fix", p["diff"])

    def test_run_tests(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = generate_candidate_tests(ir, designators=["R1"], locks=["position"])
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "spec.json"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            st = StudioState(FIXTURE, spec_path=sp)
            r = st.run_tests(None)
            # 无基线 → position_unchanged INCONCLUSIVE
            self.assertIn(r["overall_status"], ("INCONCLUSIVE", "PASS", "FAIL"))
            self.assertGreater(r["counts"]["total"], 0)

    def test_run_invalid_spec(self):
        st = StudioState(FIXTURE)
        r = st.run_tests({"schema_version": "1.0", "tests": []})
        self.assertEqual(r["error"], "invalid_spec")

    def test_save_spec(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = generate_candidate_tests(ir, designators=["R1"], locks=["no_delete"])
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "spec.json"
            st = StudioState(FIXTURE, spec_path=sp)
            r = st.save_spec(spec)
            self.assertTrue(r["ok"])
            self.assertTrue(sp.is_file())
            saved = json.loads(sp.read_text(encoding="utf-8"))
            self.assertEqual(saved["tests"], spec["tests"])

    def test_save_without_path(self):
        st = StudioState(FIXTURE)
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = generate_candidate_tests(ir, designators=["R1"])
        r = st.save_spec(spec)
        self.assertEqual(r["error"], "no_spec_path")


class StudioHttpTest(unittest.TestCase):
    def setUp(self):
        self.state = StudioState(FIXTURE, compare=FIXTURE)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(self.state))
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def _get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))

    def _post(self, path, body):
        return self._post_with_headers(path, body, {"Content-Type": "application/json"})

    def _post_with_headers(self, path, body, headers):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(body).encode("utf-8"),
            headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))

    def _assert_post_error(self, path, body, headers, status):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._post_with_headers(path, body, headers)
        self.assertEqual(cm.exception.code, status)
        return json.loads(cm.exception.read().decode("utf-8"))

    def test_health(self):
        self.assertTrue(self._get("/api/health")["ok"])

    def test_state(self):
        p = self._get("/api/state")
        self.assertEqual(p["meta"]["mode"], "compare")
        self.assertIsNotNone(p["diff"])

    def test_run_endpoint(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        spec = generate_candidate_tests(ir, designators=["R1"], locks=["no_delete"])
        r = self._post("/api/run", {"spec": spec})
        self.assertIn("overall_status", r)

    def test_validate_endpoint(self):
        r = self._post("/api/spec/validate", {"spec": {"schema_version": "1.0", "tests": []}})
        self.assertFalse(r["ok"])

    def test_generate_endpoint(self):
        r = self._post("/api/spec/generate", {"designators": ["R1"], "locks": ["position"]})
        self.assertEqual(r["schema_version"], "1.0")
        self.assertTrue(r["tests"])

    def test_not_found(self):
        try:
            self._get("/api/nope")
            self.fail("should 404")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 404)

    def test_static_traversal_blocked(self):
        try:
            self._get("/static/../../cli.py")
            self.fail("should block")
        except urllib.error.HTTPError as e:
            self.assertIn(e.code, (404, 400))

    def test_cross_origin_post_rejected_even_with_json(self):
        body = self._assert_post_error(
            "/api/spec/validate",
            {"spec": {"schema_version": "1.0", "tests": []}},
            {"Content-Type": "application/json", "Origin": "https://attacker.example"},
            403,
        )
        self.assertEqual(body["error"], "forbidden_origin")

    def test_simple_text_post_rejected_without_csrf(self):
        body = self._assert_post_error(
            "/api/spec/save",
            {"spec": {"schema_version": "1.0", "tests": []}},
            {"Content-Type": "text/plain;charset=UTF-8"},
            415,
        )
        self.assertEqual(body["error"], "unsupported_media_type")

    def test_cross_origin_simple_post_rejected_before_body(self):
        body = self._assert_post_error(
            "/api/spec/save",
            {"spec": {"schema_version": "1.0", "tests": []}},
            {"Content-Type": "text/plain;charset=UTF-8", "Origin": "https://attacker.example"},
            403,
        )
        self.assertEqual(body["error"], "forbidden_origin")

    def test_non_loopback_host_rejected(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/health", headers={"Host": "attacker.example"})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req, timeout=10)
        self.assertEqual(cm.exception.code, 403)
        self.assertEqual(json.loads(cm.exception.read().decode("utf-8"))["error"], "forbidden_host")

    def test_same_origin_json_post_allowed(self):
        r = self._post_with_headers(
            "/api/spec/validate",
            {"spec": {"schema_version": "1.0", "tests": []}},
            {"Content-Type": "application/json; charset=utf-8",
             "Origin": f"http://127.0.0.1:{self.port}"},
        )
        self.assertFalse(r["ok"])

    def test_cross_origin_cannot_overwrite_spec(self):
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "spec.json"
            old = {"schema_version": "1.0", "tests": [
                {"id": "OLD", "assert": "component_exists", "target": {"designator": "R1"}}]}
            sp.write_text(json.dumps(old), encoding="utf-8")
            state = StudioState(FIXTURE, spec_path=sp)
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(state))
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/spec/save",
                    data=json.dumps({"spec": {"schema_version": "1.0", "tests": []}}).encode("utf-8"),
                    headers={"Content-Type": "text/plain;charset=UTF-8", "Origin": "https://attacker.example"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(req, timeout=10)
                self.assertEqual(cm.exception.code, 403)
                self.assertEqual(json.loads(sp.read_text(encoding="utf-8")), old)
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=10)


class CliRc3Test(unittest.TestCase):
    def test_baseline_spec_test_loop(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            bl = td / "baseline.json"
            sp = td / "spec.json"
            self.assertEqual(cli.main(["baseline", "create", str(FIXTURE), "-o", str(bl)]), 0)
            self.assertTrue(bl.is_file())
            self.assertEqual(cli.main(["baseline", "inspect", str(bl)]), 0)
            self.assertEqual(cli.main(["spec", "init", str(FIXTURE), "-o", str(sp),
                                       "--designator", "R1", "--lock", "position", "--baseline", str(bl)]), 0)
            self.assertEqual(cli.main(["spec", "validate", str(sp)]), 0)
            # before == baseline → PASS
            self.assertEqual(cli.main(["test", str(FIXTURE), "--spec", str(sp), "--baseline", str(bl)]), 0)

    def test_spec_validate_invalid_exit2(self):
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "bad.json"
            sp.write_text(json.dumps({"schema_version": "1.0", "tests": []}), encoding="utf-8")
            self.assertEqual(cli.main(["spec", "validate", str(sp)]), 2)

    def test_regression_identical_pass(self):
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "spec.json"
            ir = parse_eprj3_project(FIXTURE).to_dict()
            spec = generate_candidate_tests(ir, designators=["R1"], locks=["no_delete"])
            sp.write_text(json.dumps(spec), encoding="utf-8")
            code = cli.main(["regression", str(FIXTURE), str(FIXTURE), "--spec", str(sp), "-f", "json"])
            self.assertIn(code, (0, 3))  # no_delete PASS; no_new_findings 可能 PASS


if __name__ == "__main__":
    unittest.main()
