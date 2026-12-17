"""FIX-19 / FIX-16 接入回归：物料快照读取边界、MCP 资源根、Studio 受管配置与严格 JSON。"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from eprj3_doctor import cli
from eprj3_doctor.material_snapshot import load_snapshot
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.studio import StudioState, _make_handler

REPO = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO / "tests" / "fixtures" / "good-board" / "project"
SNAP = REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"

try:
    from tests.test_mcp import _by_id, _call, _initialize, _run_session
except ModuleNotFoundError:
    from test_mcp import _by_id, _call, _initialize, _run_session


def _structured_ok(response: dict | None) -> dict | None:
    if not response or "error" in response:
        return None
    result = response.get("result") or {}
    if result.get("isError"):
        return None
    return result.get("structuredContent")


class SnapshotLoaderBoundaryTest(unittest.TestCase):
    def test_rejects_non_object_array_and_bad_structure(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "snap.json"
            for bad in ([{"secret": "x"}], {"schema_version": "eprj3-doctor.material-snapshot/v1",
                                             "parts": [], "sources": []},
                        {"schema_version": "eprj3-doctor.material-snapshot/v1",
                         "parts": {}, "sources": "not-list"}):
                p.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaises(ValueError) as cm:
                    load_snapshot(p)
                self.assertIsInstance(cm.exception, ValueError)

    def test_rejects_nan_oversize_and_unc_device(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            nan = td / "nan.json"
            nan.write_text('{"schema_version":"x","parts":{},"sources":[],"n":NaN}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_snapshot(nan)
            with self.assertRaises(ValueError):
                load_snapshot(SNAP, max_bytes=16)
            for raw in (r"\\server\share\a.json", r"\\?\C:\secret.json", r"\\.\pipe\x",
                        "//server/share/a.json"):
                with self.assertRaises(ValueError):
                    load_snapshot(raw)

    def test_allowed_root_rejects_outside_traversal_and_same_prefix_sibling(self):
        with tempfile.TemporaryDirectory(prefix="material-root-") as td:
            base = Path(td)
            root = base / "allowed"
            root.mkdir()
            sibling = base / "allowed-evil"
            sibling.mkdir()
            outside = sibling / "snapshot.json"
            shutil.copyfile(SNAP, outside)
            with self.assertRaises(ValueError):
                load_snapshot(outside, allowed_roots=[root])
            with self.assertRaises(ValueError):
                load_snapshot(str(root / ".." / "allowed-evil" / "snapshot.json"), allowed_roots=[root])
            inside = root / "snapshot.json"
            shutil.copyfile(SNAP, inside)
            self.assertEqual(load_snapshot(inside, allowed_roots=[root])["schema_version"],
                             "eprj3-doctor.material-snapshot/v1")

    def test_symlink_escape_rejected_when_environment_allows(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            root = base / "root"
            root.mkdir()
            outside = base / "outside.json"
            shutil.copyfile(SNAP, outside)
            link = root / "link.json"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("当前环境不支持创建符号链接")
            with self.assertRaises(ValueError):
                load_snapshot(link, allowed_roots=[root])


class StudioManagedSnapshotTest(unittest.TestCase):
    def _server(self, state):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(state))
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        return port

    def test_get_query_cannot_select_external_snapshot_or_echo_fields(self):
        with tempfile.TemporaryDirectory() as td:
            victim = Path(td) / "victim.json"
            victim.write_text(json.dumps([{"secret": "OUTSIDE_SECRET_7f1a"}]), encoding="utf-8")
            st = StudioState(GOOD_BOARD, material_snapshot_path=SNAP)
            port = self._server(st)
            q = urllib.parse.urlencode({"designator": "R1", "material_snapshot": str(victim)})
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/review?{q}", timeout=10) as r:
                raw = r.read().decode("utf-8")
            self.assertEqual(r.status, 200)
            self.assertNotIn("OUTSIDE_SECRET_7f1a", raw)
            body = json.loads(raw)
            self.assertEqual(body["material_spec"]["snapshot_sha256"],
                             load_snapshot(SNAP)["snapshot_sha256"])

    def test_bad_managed_array_returns_400_and_thread_survives(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "array.json"
            bad.write_text(json.dumps([{"secret": "ARRAY_SECRET"}]), encoding="utf-8")
            st = StudioState(GOOD_BOARD, material_snapshot_path=bad)
            port = self._server(st)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/review?designator=R1", timeout=10)
            self.assertEqual(cm.exception.code, 400)
            body = json.loads(cm.exception.read().decode("utf-8"))
            self.assertEqual(body["error"], "invalid_material_snapshot")
            self.assertNotIn("ARRAY_SECRET", json.dumps(body))
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=10) as r:
                self.assertTrue(json.loads(r.read().decode("utf-8"))["ok"])

    def test_post_nonfinite_json_returns_clean_400(self):
        st = StudioState(GOOD_BOARD)
        port = self._server(st)
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/run",
            data=b'{"spec":{"schema_version":"1.0","tests":[{"id":"x","assert":"component_count","max":NaN}]}}',
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req, timeout=10)
        self.assertEqual(cm.exception.code, 400)
        self.assertEqual(json.loads(cm.exception.read().decode("utf-8"))["error"], "bad_body")


class StrictCliJsonTest(unittest.TestCase):
    def test_cli_rejects_nan_with_exit2_no_traceback(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            p.write_text('{"schema_version":"1.0","tests":[{"id":"x","assert":"component_count","max":NaN}]}',
                         encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = cli.main(["spec", "validate", str(p)])
            self.assertEqual(code, 2)
            self.assertIn("非有限", err.getvalue())
            self.assertNotIn("Traceback", err.getvalue())


class McpMaterialBoundaryTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.project = self.tmp / "project"
        shutil.copytree(GOOD_BOARD, self.project)
        (self.project / "snapshots").mkdir()
        shutil.copyfile(SNAP, self.project / "snapshots" / "lcsc.json")

    def tearDown(self):
        self.td.cleanup()

    def _spec(self, ref: str) -> dict:
        return {"schema_version": "1.0", "tests": [{
            "id": "M1", "assert": "procurement_spec_matches_design",
            "target": {"designator": "R1"}, "material_snapshot": ref,
        }]}

    def test_absolute_and_traversal_snapshots_rejected_in_mcp(self):
        outside = self.tmp / "outside.json"
        shutil.copyfile(SNAP, outside)
        root = self.project / "snapshots"
        calls = [
            ("run_design_tests", {"project_path": str(self.project), "spec": self._spec(str(SNAP)),
                                  "resource_root": str(root)}),
            ("run_design_tests", {"project_path": str(self.project), "spec": self._spec("../outside.json"),
                                  "resource_root": str(root)}),
            ("review_component", {"project_path": str(self.project), "designator": "R1",
                                  "material_snapshot": str(SNAP)}),
            ("review_component", {"project_path": str(self.project), "designator": "R1",
                                  "material_snapshot": "../outside.json"}),
        ]
        msgs = [_initialize(1)] + [_call(i + 2, n, a) for i, (n, a) in enumerate(calls)]
        by = _by_id(_run_session(msgs))
        for i in range(len(calls)):
            self.assertIsNone(_structured_ok(by[i + 2]), f"call {calls[i][0]} 应被拒绝")

    def test_project_local_relative_snapshot_still_valid_for_tests_and_review(self):
        ref = "snapshots/lcsc.json"
        spec = self._spec(ref)
        msgs = [
            _initialize(1),
            _call(2, "run_design_tests", {"project_path": str(self.project), "spec": spec,
                                         "resource_root": str(self.project)}),
            _call(3, "review_component", {"project_path": str(self.project), "designator": "R1",
                                          "material_snapshot": ref}),
        ]
        by = _by_id(_run_session(msgs))
        runs = _structured_ok(by[2])
        self.assertIsNotNone(runs, by[2])
        self.assertEqual(len(runs["results"]), 1)
        result = runs["results"][0]
        self.assertNotEqual(result.get("reason"), "material_snapshot_integrity")
        sha = load_snapshot(SNAP)["snapshot_sha256"]
        self.assertEqual(result["actual"]["snapshot_sha256"], sha)
        review = _structured_ok(by[3])
        self.assertIsNotNone(review, by[3])
        self.assertEqual(review["material_spec"]["snapshot_sha256"], sha)


if __name__ == "__main__":
    unittest.main()
