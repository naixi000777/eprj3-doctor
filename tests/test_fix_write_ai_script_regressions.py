"""Regression coverage for FIX-18/29/35/39 and code-level FIX-24 packaging.

All tests run locally/offline except none require external network.  Mock HTTP
servers bind loopback only; build toolchain installation is exercised outside
this unit suite by the full build command recorded in the task report.
"""

from __future__ import annotations

import contextlib
import copy
import email.message
import hashlib
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from eprj3_doctor import __version__ as CORE_VERSION
from eprj3_doctor import apply_fix, ai_report
from eprj3_doctor.apply_fix import (
    _apply_assign_designator,
    _apply_move_silkscreen,
    _write_text,
    apply_actions,
)
from eprj3_doctor.fix_contract import suggest_fixes
from eprj3_doctor.log_parser import parse_log_line, parse_log_text
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "tests" / "fixtures"
SCRIPTS = REPO / "scripts"
PACKAGING = REPO / "packaging" / "windows"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
if str(PACKAGING) not in sys.path:
    sys.path.insert(0, str(PACKAGING))
if str(PACKAGING / "assets") not in sys.path:
    sys.path.insert(0, str(PACKAGING / "assets"))

import check_toolchain  # noqa: E402
import make_build_info as mbi  # noqa: E402
import make_version_info  # noqa: E402
import rc3_demo_prepare  # noqa: E402
import verify_build  # noqa: E402


def _report(path: Path) -> dict:
    return run_rules(parse_eprj3_project(path).to_dict())


def _safe_actions(path: Path) -> list[dict]:
    ir = parse_eprj3_project(path).to_dict()
    return [a for a in suggest_fixes(run_rules(ir), ir) if a["risk_level"] == "safe"]


def _eda_line(head: dict, payload: dict | None = None) -> str:
    inner = "" if payload is None else json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return json.dumps(head, ensure_ascii=False, separators=(",", ":")) + "||" + inner + "|\n"


class ApplyFixHardeningTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.silk_src = FIXTURES / "silk-over-pad" / "project"
        self.manual_src = FIXTURES / "sch-pcb-mismatch" / "project"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_manual_action_cannot_self_assert_safe(self) -> None:
        ir = parse_eprj3_project(self.manual_src).to_dict()
        actions = suggest_fixes(run_rules(ir), ir)
        self.assertTrue(actions and all(a["risk_level"] == "manual" for a in actions))
        forged = copy.deepcopy(actions[0])
        forged["risk_level"] = "safe"
        out = self.tmp / "forged-manual"
        result = apply_actions(self.manual_src, [forged], out_dir=out, backend="text")
        self.assertFalse(result["applied"])
        self.assertEqual(result["skipped"][0]["action_id"], forged["action_id"])
        self.assertIn("manual", result["skipped"][0]["reason"])
        rel = forged["target"]["file"]
        self.assertEqual((self.manual_src / rel).read_bytes(), (out / rel).read_bytes())

    def test_fabricated_or_tampered_safe_action_rejected(self) -> None:
        canonical = _safe_actions(self.silk_src)[0]
        tampered = copy.deepcopy(canonical)
        tampered["params"]["to_x_mm"] = 999.0
        tampered["risk_level"] = "safe"
        fabricated = {
            "action_id": "A999",
            "risk_level": "safe",
            "action": "move_silkscreen",
            "target": {"file": canonical["target"]["file"]},
            "params": {"object_id": "anything", "from_x_mm": 0, "from_y_mm": 0, "to_x_mm": 1, "to_y_mm": 1},
        }
        out = self.tmp / "forged-params"
        result = apply_actions(self.silk_src, [tampered, fabricated], out_dir=out, backend="text")
        self.assertFalse(result["applied"])
        self.assertEqual(len(result["skipped"]), 2)
        self.assertTrue(any("不一致" in s["reason"] or "可信" in s["reason"] for s in result["skipped"]))
        rel = canonical["target"]["file"]
        self.assertEqual((self.silk_src / rel).read_bytes(), (out / rel).read_bytes())

    def test_target_file_traversal_absolute_unc_rejected(self) -> None:
        canonical = _safe_actions(self.silk_src)[0]
        outside = self.tmp / "outside"
        outside.mkdir()
        victim = outside / "victim.txt"
        victim.write_text("KEEP-OUTSIDE", encoding="utf-8")
        malicious_paths = [
            "../outside/victim.txt",
            "pcb/../../outside/victim.txt",
            "..\\outside\\victim.txt",
            str(victim),
            str(self.silk_src / canonical["target"]["file"]),
            r"\\server\share\victim.txt",
            "//server/share/victim.txt",
            "pcb/PCB1.epcb2:ads",
        ]
        for idx, bad_path in enumerate(malicious_paths):
            with self.subTest(path=bad_path):
                action = copy.deepcopy(canonical)
                action["target"]["file"] = bad_path
                before = (self.silk_src / canonical["target"]["file"]).read_bytes()
                result = apply_actions(
                    self.silk_src, [action], out_dir=self.tmp / f"traversal-{idx}", backend="text"
                )
                self.assertFalse(result["applied"])
                self.assertIn("target.file", result["skipped"][0]["reason"])
                self.assertEqual(victim.read_text(encoding="utf-8"), "KEEP-OUTSIDE")
                self.assertEqual((self.silk_src / canonical["target"]["file"]).read_bytes(), before)

    def test_reparse_point_target_rejected(self) -> None:
        if os.name != "nt":
            self.skipTest("目录联接（junction）的 reparse-point 行为仅在 Windows 上可测")
        src = self.tmp / "linked-project"
        shutil.copytree(self.silk_src, src)
        canonical = _safe_actions(src)[0]
        pcb_dir = src / "pcb"
        real_dir = src / "pcb-real"
        pcb_dir.rename(real_dir)
        link_dir = pcb_dir
        try:
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link_dir), str(real_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                real_dir.rename(pcb_dir)
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")
            dry = apply_actions(src, [canonical], out_dir=self.tmp / "dry-reparse", dry_run=True, backend="text")
            self.assertFalse(dry["applied"])
            self.assertIn("重解析点", dry["skipped"][0]["reason"])
            with self.assertRaises(ValueError):
                apply_fix._safe_target_path(src, canonical["target"]["file"])
        finally:
            if link_dir.exists():
                subprocess.run(["cmd", "/c", "rmdir", str(link_dir)], capture_output=True, text=True, check=False)
            if real_dir.exists() and not pcb_dir.exists():
                real_dir.rename(pcb_dir)

    def test_atomic_write_failure_leaves_original_and_no_temp_file(self) -> None:
        target = self.tmp / "atomic.txt"
        target.write_bytes(b"ORIGINAL")
        with mock.patch.object(apply_fix.os, "replace", side_effect=OSError("simulated replace failure")):
            with self.assertRaises(OSError):
                _write_text(target, "CHANGED", False)
        self.assertEqual(target.read_bytes(), b"ORIGINAL")
        leftovers = list(self.tmp.glob(".atomic.txt.*.tmp"))
        self.assertEqual(leftovers, [])

    def test_eda_json_exact_ids_and_designator_charset(self) -> None:
        path = self.tmp / "mini.esch2"
        path.write_text(
            _eda_line({"type": "DOCHEAD", "ticket": 1, "id": ""}, {"docType": "SCH_PAGE", "client": "c", "uuid": "u"})
            + _eda_line({"type": "COMPONENT", "ticket": 2, "id": "compA"}, {"x": 0, "y": 0})
            + _eda_line({"type": "ATTR", "ticket": 3, "id": "attrB"}, {"parentId": "compA-other", "key": "Designator", "value": "R9"})
            + _eda_line({"type": "ATTR", "ticket": 4, "id": "attrA"}, {"parentId": "compA", "key": "Designator", "value": "U?"}),
            encoding="utf-8",
        )
        _apply_assign_designator(path, {"params": {"component_id": "compA", "suggested_designator": "U1"}})
        lines = path.read_text(encoding="utf-8").splitlines()
        records = [parse_log_line(line, i, i + 1) for i, line in enumerate(lines)]
        self.assertTrue(all(rec is not None and rec.parse_error is None for rec in records))
        by_id = {rec.id: rec for rec in records if rec and rec.id}
        self.assertEqual(by_id["attrB"].data["value"], "R9")
        self.assertEqual(by_id["attrA"].data["value"], "U1")

        # Charset validation rejects quote/newline designator and leaves file byte-identical.
        original = path.read_bytes()
        for bad in ('U2"\n|forged', "U2\nR3", "", "U2/evil"):
            with self.subTest(designator=bad), self.assertRaises(ValueError):
                _apply_assign_designator(path, {"params": {"component_id": "compA", "suggested_designator": bad}})
            self.assertEqual(path.read_bytes(), original)

        # Prefix collision for object_id: decoy first must not be edited.
        pcb = self.tmp / "mini.epcb2"
        pcb.write_text(
            _eda_line({"type": "DOCHEAD", "ticket": 1, "id": ""}, {"docType": "PCB", "client": "c", "uuid": "p"})
            + _eda_line({"type": "STRING", "ticket": 2, "id": "silk1-other"}, {"x": 100, "y": 100, "text": "decoy", "layerId": 3})
            + _eda_line({"type": "STRING", "ticket": 3, "id": "silk1"}, {"x": 200, "y": 300, "text": "real", "layerId": 3}),
            encoding="utf-8",
        )
        _apply_move_silkscreen(
            pcb,
            {"params": {"object_id": "silk1", "from_x_mm": 200 * 0.0254, "from_y_mm": 300 * 0.0254, "to_x_mm": 10.0, "to_y_mm": 11.0}},
        )
        recs = [parse_log_line(line, i, i + 1) for i, line in enumerate(pcb.read_text(encoding="utf-8").splitlines())]
        by_id = {rec.id: rec for rec in recs if rec and rec.id}
        self.assertEqual(by_id["silk1-other"].data["x"], 100)
        self.assertEqual(by_id["silk1"].data["x"], round(10.0 / 0.0254, 4))
        self.assertEqual(by_id["silk1"].data["y"], round(11.0 / 0.0254, 4))

        # Appending a new Designator ATTR uses JSON encoding for head/id and payload.
        no_attr = self.tmp / "new.esch2"
        no_attr.write_text(
            _eda_line({"type": "DOCHEAD", "ticket": 1, "id": ""}, {"docType": "SCH_PAGE", "client": "c", "uuid": "u"})
            + _eda_line({"type": "COMPONENT", "ticket": 2, "id": "compNew"}, {"x": 0, "y": 0}),
            encoding="utf-8",
        )
        _apply_assign_designator(no_attr, {"params": {"component_id": "compNew", "suggested_designator": "U7"}})
        parsed_lines = [parse_log_line(line, i, i + 1) for i, line in enumerate(no_attr.read_text(encoding="utf-8").splitlines())]
        self.assertTrue(all(rec is not None and rec.parse_error is None for rec in parsed_lines))
        attrs = [rec for rec in parsed_lines if rec and rec.type == "ATTR"]
        self.assertEqual(len(attrs), 1)
        self.assertEqual(attrs[0].data["parentId"], "compNew")
        self.assertEqual(attrs[0].data["value"], "U7")
        self.assertIsNotNone(attrs[0].ticket)


class _MockHandler(BaseHTTPRequestHandler):
    def _handle(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        self.server.requests.append(  # type: ignore[attr-defined]
            {"path": self.path, "authorization": self.headers.get("Authorization"), "body": raw.decode("utf-8", "replace")}
        )
        mode = self.server.mode  # type: ignore[attr-defined]
        if mode == "redirect_external":
            self.send_response(302)
            self.send_header("Location", self.server.location)  # type: ignore[attr-defined]
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if mode == "redirect_relative":
            self.send_response(302)
            self.send_header("Location", "/elsewhere")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if mode == "http500_echo":
            payload = json.dumps({"error": {"message": f"echo {self.server.secret}"}}).encode("utf-8")  # type: ignore[attr-defined]
            self.send_response(500)
        elif mode == "success_echo":
            payload = json.dumps(
                {
                    "choices": [{"message": {"content": f"analysis {self.server.secret}"}}],  # type: ignore[attr-defined]
                    "usage": {"total_tokens": 1},
                }
            ).encode("utf-8")
            self.send_response(200)
        else:
            payload = b'{"choices":[{"message":{"content":"ok"}}]}'
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_POST = _handle
    do_GET = _handle

    def log_message(self, format: str, *args) -> None:
        return


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, mode: str = "ok", secret: str = "") -> None:
        self.mode = mode
        self.secret = secret
        self.location = ""
        self.requests: list[dict] = []
        super().__init__(("127.0.0.1", 0), _MockHandler)

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}/v1"


class AiRedirectHardeningTest(unittest.TestCase):
    SECRET = "sk-regression-super-secret-998877"
    REPORT = {"project": {"name": "mock", "format": "folder", "files": {}}, "summary": {}, "findings": []}

    def setUp(self) -> None:
        self.servers: list[_Server] = []
        self.threads: list[threading.Thread] = []

    def tearDown(self) -> None:
        for s in self.servers:
            s.shutdown()
            s.server_close()
        for t in self.threads:
            t.join(timeout=5)

    def _start(self, mode: str = "ok") -> _Server:
        s = _Server(mode, self.SECRET)
        t = threading.Thread(target=s.serve_forever, daemon=True)
        t.start()
        self.servers.append(s)
        self.threads.append(t)
        return s

    def _request(self, base: str, capture: dict | None = None) -> dict:
        return ai_report.request_ai_analysis(
            self.REPORT, model="mock-model", api_base=base, api_key=self.SECRET, timeout=5, capture=capture
        )

    def test_cross_port_redirect_never_reaches_second_server(self) -> None:
        target = self._start()
        origin = self._start("redirect_external")
        origin.location = f"{target.base}/chat/completions"
        capture: dict = {}
        with self.assertRaises(ai_report.AiReportError) as cm:
            self._request(origin.base, capture)
        self.assertIn("重定向", str(cm.exception))
        self.assertEqual(len(origin.requests), 1)
        self.assertEqual(origin.requests[0]["authorization"], f"Bearer {self.SECRET}")
        self.assertEqual(target.requests, [])
        archived = json.dumps(capture, ensure_ascii=False)
        self.assertNotIn(self.SECRET, archived)
        self.assertNotIn(self.SECRET, str(cm.exception))

    def test_same_origin_relative_redirect_is_refused_without_replay(self) -> None:
        origin = self._start("redirect_relative")
        with self.assertRaises(ai_report.AiReportError):
            self._request(origin.base)
        self.assertEqual(len(origin.requests), 1)

    def test_redirect_location_validation_including_https_downgrade(self) -> None:
        handler = ai_report._NoRedirectHandler()
        req = ai_report.urllib.request.Request("https://api.example.invalid/v1/chat/completions", method="POST")
        for location, expected in (
            ("http://api.example.invalid/v1/other", "降级"),
            ("javascript:alert(1)", "非法"),
            ("https://user:pass@api.example.invalid/x", "非法"),
            ("", "Location"),
            ("/v1/other\r\nX-Injected: 1", "Location"),
        ):
            with self.subTest(location=location):
                headers = email.message.Message()
                if location != "":
                    headers["Location"] = location
                with self.assertRaises(ai_report.AiReportError) as cm:
                    handler.redirect_request(req, None, 302, "Found", headers, location)
                self.assertIn(expected, str(cm.exception))

    def test_server_error_and_success_echo_cannot_persist_key(self) -> None:
        err_server = self._start("http500_echo")
        capture_err: dict = {}
        with self.assertRaises(ai_report.AiReportError) as cm:
            self._request(err_server.base, capture_err)
        self.assertNotIn(self.SECRET, str(cm.exception))
        self.assertNotIn(self.SECRET, json.dumps(capture_err, ensure_ascii=False))
        self.assertEqual(str(err_server.requests[0]["authorization"]), f"Bearer {self.SECRET}")
        self.assertNotIn(self.SECRET, err_server.requests[0]["body"])

        ok_server = self._start("success_echo")
        capture_ok: dict = {}
        result = self._request(ok_server.base, capture_ok)
        self.assertNotIn(self.SECRET, json.dumps(result, ensure_ascii=False))
        self.assertNotIn(self.SECRET, json.dumps(capture_ok, ensure_ascii=False))
        self.assertEqual(result["content"], "analysis [REDACTED]")
        self.assertEqual(len(ok_server.requests), 1)


class DemoCleanupSafetyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.source = (FIXTURES / "silk-over-pad" / "project").resolve()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _prepare(self, out, **kwargs) -> Path:
        params = dict(repo=REPO, source=self.source, generator="unit-test")
        params.update(kwargs)
        return rc3_demo_prepare.prepare_output_dir(out, **params)

    def test_protected_roots_and_repo_descendants_rejected(self) -> None:
        confirm = ""
        for bad in (Path(REPO.anchor), REPO, REPO.parent, self.source, self.source.parent, REPO / "docs" / "closed-loop"):
            with self.subTest(path=bad):
                with self.assertRaises(rc3_demo_prepare.OutputSafetyError):
                    self._prepare(bad, force=True, confirm_scope=str(bad))
        self.assertFalse(list((REPO / "docs").glob("closed-loop.unit-*")))

    def test_symlink_or_junction_target_rejected_and_victim_preserved(self) -> None:
        victim = self.tmp / "victim"
        victim.mkdir()
        (victim / "sentinel.txt").write_text("KEEP", encoding="utf-8")
        link = self.tmp / "link"
        try:
            os.symlink(victim, link, target_is_directory=True)
        except OSError:
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(victim)], capture_output=True, text=True, check=False
            )
            if result.returncode != 0:
                self.skipTest(f"symlink/junction creation unavailable: {result.stderr}")
        try:
            with self.assertRaises(rc3_demo_prepare.OutputSafetyError) as cm:
                self._prepare(link, force=True, confirm_scope=str(link))
            self.assertIn("符号链接", str(cm.exception))
            self.assertEqual((victim / "sentinel.txt").read_text(encoding="utf-8"), "KEEP")
        finally:
            if link.is_symlink():
                link.unlink()
            elif link.exists():
                subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, text=True, check=False)

    def test_non_marker_directory_refused_even_with_force(self) -> None:
        victim = self.tmp / "user-dir"
        victim.mkdir()
        (victim / "sentinel.txt").write_text("KEEP", encoding="utf-8")
        with self.assertRaises(rc3_demo_prepare.OutputSafetyError) as cm:
            self._prepare(victim, force=True, confirm_scope=str(victim))
        self.assertIn("marker", str(cm.exception))
        self.assertEqual((victim / "sentinel.txt").read_text(encoding="utf-8"), "KEEP")

    def test_fresh_unique_and_marked_force_semantics(self) -> None:
        parent = self.tmp / "parent"
        parent.mkdir()
        (parent / "sentinel.txt").write_text("KEEP", encoding="utf-8")
        fresh = self._prepare(parent / "fresh")
        self.assertTrue((fresh / rc3_demo_prepare.OUTPUT_MARKER).is_file())
        self.assertEqual((parent / "sentinel.txt").read_text(encoding="utf-8"), "KEEP")
        (fresh / "extra.tmp").write_text("generated", encoding="utf-8")
        with self.assertRaises(rc3_demo_prepare.OutputSafetyError):
            self._prepare(fresh)
        with self.assertRaises(rc3_demo_prepare.OutputSafetyError):
            self._prepare(fresh, force=True)
        with self.assertRaises(rc3_demo_prepare.OutputSafetyError):
            self._prepare(fresh, force=True, confirm_scope=str(parent / "other"))
        rebuilt = self._prepare(fresh, force=True, confirm_scope=str(fresh))
        self.assertEqual(rebuilt, fresh)
        self.assertFalse((fresh / "extra.tmp").exists())
        self.assertNotIn("extra.tmp", [p.name for p in fresh.iterdir()])
        default1 = self._prepare(None)
        default2 = self._prepare(None)
        try:
            self.assertNotEqual(default1, default2)
            self.assertTrue((default1 / rc3_demo_prepare.OUTPUT_MARKER).is_file())
            self.assertEqual((parent / "sentinel.txt").read_text(encoding="utf-8"), "KEEP")
        finally:
            for p in (default1, default2):
                if p.is_absolute() and not p.is_relative_to(self.tmp) and p.exists():
                    shutil.rmtree(p)

    def test_demo_cli_fresh_outputs_and_missing_flagship_does_not_clean(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(REPO / "src")
        env["PYTHONUTF8"] = "1"
        closed = self.tmp / "closed"
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "demo_closed_loop.py"), "--out", str(closed), "--backend", "text"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120, check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)
        self.assertIn("CLOSED_LOOP PASS", proc.stdout)
        self.assertTrue((closed / rc3_demo_prepare.OUTPUT_MARKER).is_file())

        fake = self.tmp / "fake"
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "demo_fake_fix.py"), "--out", str(fake)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120, check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)
        self.assertIn("FAKE_FIX_DEMO PASS", proc.stdout)
        self.assertIn("correctly FAIL", proc.stdout)

        nonexistent_source = self.tmp / "no-such-flagship-source"
        out = self.tmp / "flagship-out"
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "rc3_flagship_prepare.py"), "--source", str(nonexistent_source), "--out", str(out)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=60, check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("样例源不存在", proc.stderr)
        self.assertFalse(out.exists())
        self.assertNotIn("Traceback", proc.stderr)


class PackagingHardeningTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_toolchain_lock_matches_requirements_and_mock_versions(self) -> None:
        pins = check_toolchain.expected_pins()
        self.assertEqual(pins["pyinstaller"], "6.22.3")
        self.assertEqual(pins["pillow"], "13.0.0")
        lock = check_toolchain.load_lock()
        expected_python = lock["python"]["version"]
        if sys.version.split()[0] == expected_python:
            self.assertEqual(check_toolchain.check_python(), [])
        else:
            # 核心 CI 覆盖 3.10/3.11/3.12；打包只允许锁定的 3.11.9，校验器必须拒绝其它宿主。
            self.assertTrue(any("!= pinned" in e for e in check_toolchain.check_python()))
        versions = lock["build_dependencies"]

        def fake_version(name: str) -> str:
            for key, value in versions.items():
                if check_toolchain._norm(key) == check_toolchain._norm(name):
                    return value
            raise check_toolchain.importlib.metadata.PackageNotFoundError(name)

        with mock.patch.object(check_toolchain.importlib.metadata, "version", side_effect=fake_version):
            installed_errors = check_toolchain.check_installed()
            if sys.version.split()[0] == expected_python:
                self.assertEqual(installed_errors, [])
            else:
                # check_installed 复验 Python；非打包 CI 解释器应只报该版本约束。
                self.assertTrue(installed_errors)
                self.assertTrue(all("Python version" in e and "!= pinned" in e for e in installed_errors))
            with mock.patch.object(check_toolchain.importlib.metadata, "version", return_value="0.0.0"):
                errors = check_toolchain.check_installed()
                self.assertTrue(any("!= pinned" in e for e in errors))

    def test_build_info_deterministic_outside_repo_and_rejects_repo_output(self) -> None:
        out1 = self.tmp / "info1.json"
        out2 = self.tmp / "info2.json"
        release_tag = f"release-{CORE_VERSION}"
        env = {"SOURCE_DATE_EPOCH": "1760000000"}
        with mock.patch.dict(os.environ, env, clear=False):
            self.assertEqual(mbi.main([release_tag, "--out", str(out1)]), 0)
            self.assertEqual(mbi.main([release_tag, "--out", str(out2)]), 0)
        self.assertEqual(out1.read_bytes(), out2.read_bytes())
        info = json.loads(out1.read_text(encoding="utf-8"))
        self.assertEqual(info["build_time"], "2025-10-09T08:53:20Z")
        self.assertEqual(info["input_fingerprint"], mbi.fingerprint(mbi.input_files(REPO)))
        self.assertEqual(info["input_files"], len(info["input_manifest"]))
        self.assertTrue(all(not str(item["path"]).startswith(("/", "\\")) and ".." not in Path(item["path"]).parts for item in info["input_manifest"]))
        self.assertEqual(info["input_manifest"], sorted(info["input_manifest"], key=lambda x: x["path"]))
        sentinel = REPO / "_build_info_should_not_create.json"
        try:
            self.assertEqual(mbi.main(["tag", "--out", str(sentinel)]), 1)
            self.assertFalse(sentinel.exists())
        finally:
            if sentinel.exists():
                sentinel.unlink()

    def test_same_prefix_sibling_and_symlink_escape_rejected(self) -> None:
        root = self.tmp / "repo"
        sibling = self.tmp / "repo-evil"
        (root / "src").mkdir(parents=True)
        sibling.mkdir()
        secret = sibling / "secret.txt"
        secret.write_text("SIBLING-SECRET", encoding="utf-8")
        with self.assertRaises(ValueError):
            mbi.fingerprint([secret], root)
        with self.assertRaises(ValueError):
            mbi.manifest_entries([secret], root)
        link = root / "src" / "inside-link.txt"
        try:
            os.symlink(secret, link)
        except OSError:
            pass
        else:
            with self.assertRaises(ValueError):
                mbi.fingerprint([link], root)

    def test_version_resources_and_icon_staging(self) -> None:
        # 纯版本计算不依赖打包器，可先在所有核心 CI 环境验证。
        self.assertEqual(make_version_info.product_version_string("9.8.7", "v9.8.7"), "9.8.7")
        self.assertEqual(make_version_info.product_version_string("9.8.7", "release-9.8.7"), "9.8.7")
        self.assertEqual(make_version_info.product_version_string("9.8.7", "ci-build-42"), "9.8.7+ci-build-42")
        if importlib.util.find_spec("PyInstaller") is None:
            self.skipTest("PyInstaller 仅属固定 Windows 打包工具链；资源文件生成在打包构建中验证")
        version_parts = [int(x) for x in re.findall(r"\d+", CORE_VERSION)[:4]]
        version_parts += [0] * (4 - len(version_parts))
        expected_numeric = tuple(version_parts)
        expected_file_version = ".".join(str(n) for n in expected_numeric)
        release_tag = f"release-{CORE_VERSION}"
        out_dir = self.tmp / "version"
        rc = make_version_info.main(["--build-tag", release_tag, "--out-dir", str(out_dir)])
        self.assertEqual(rc, 0)
        gui = (out_dir / "version_gui.txt").read_text(encoding="utf-8")
        cli = (out_dir / "version_cli.txt").read_text(encoding="utf-8")
        for text in (gui, cli):
            for required in ("CompanyName", "FileDescription", "FileVersion", "ProductName", "ProductVersion", "OriginalFilename"):
                self.assertIn(required, text)
            self.assertIn("EPRJ3 Doctor Studio", text)
            self.assertIn("eprj3-doctor contributors", text)
            self.assertIn(f"filevers={expected_numeric}", text)
            self.assertIn(f"prodvers={expected_numeric}", text)
            self.assertRegex(text, rf"StringStruct\('FileVersion', '{re.escape(expected_file_version)}'\)")
            # The default release-equivalent tag must expose a clean x.y.z ProductVersion.
            self.assertRegex(text, rf"StringStruct\('ProductVersion', '{re.escape(CORE_VERSION)}'\)")
        self.assertIn("EPRJ3 Doctor CLI", cli)
        self.assertIn("EPRJ3 Doctor Studio.exe", gui)
        # Explicit non-release tags remain SemVer build metadata; helper is version-driven.
        custom_dir = self.tmp / "version-custom"
        rc = make_version_info.main(["--build-tag", "ci-build-42", "--out-dir", str(custom_dir)])
        self.assertEqual(rc, 0)
        custom = (custom_dir / "version_gui.txt").read_text(encoding="utf-8")
        self.assertIn(f"StringStruct('ProductVersion', '{CORE_VERSION}+ci-build-42')", custom)
        # 图标渲染只在安装 Pillow 的打包环境执行；核心 CI 不引入该运行时依赖。
        try:
            import make_icon  # noqa: PLC0415
        except ModuleNotFoundError as exc:
            if exc.name == "PIL":
                self.skipTest("Pillow 仅属 Windows 打包构建依赖，当前核心测试环境未安装")
            raise
        tracked_icons = [
            PACKAGING / "assets" / "app.ico",
            PACKAGING / "assets" / "app.png",
            PACKAGING / "launcher" / "static" / "logo.ico",
        ]
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked_icons}
        rc = make_icon.main(["--out-dir", str(self.tmp / "icons")])
        self.assertEqual(rc, 0)
        for name in ("app.ico", "app.png", "logo.ico"):
            self.assertTrue((self.tmp / "icons" / name).is_file())
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked_icons})

    def test_verify_build_accepts_consistent_package_and_detects_tamper(self) -> None:
        info = mbi.build_info(f"release-{CORE_VERSION}")
        lock = check_toolchain.load_lock()["build_dependencies"]
        info["toolchain"] = {"expected": dict(lock), "actual": dict(lock), "verified": True}
        info["python"] = check_toolchain.load_lock()["python"]["version"]
        info["pyinstaller"] = lock["pyinstaller"]
        pkg = self.tmp / "EPRJ3-Doctor-Studio-Windows-x64"
        internal = pkg / "_internal"
        internal.mkdir(parents=True)
        info_path = internal / "_build_info.json"
        info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        (pkg / "EPRJ3 Doctor Studio.exe").write_bytes(b"MZ-GUI-test")
        (pkg / "eprj3-doctor.exe").write_bytes(b"MZ-CLI-test")
        (pkg / "samples").mkdir()
        (pkg / "samples" / "note.txt").write_text("sample", encoding="utf-8")
        sums_lines = []
        for p in sorted(pkg.rglob("*")):
            if p.is_file() and p.name != "SHA256SUMS.txt":
                sums_lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(pkg).as_posix()}")
        (pkg / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
        args = ["--build-info", str(info_path), "--source-root", str(REPO), "--package-dir", str(pkg)]
        self.assertEqual(verify_build.main(args), 0)
        (pkg / "samples" / "note.txt").write_text("tampered", encoding="utf-8")
        self.assertEqual(verify_build.main(args), 1)

    def test_release_candidate_notice_truthful_and_legacy_preintegration_excluded(self) -> None:
        candidate = (PACKAGING / "docs" / "CANDIDATE.txt").read_text(encoding="utf-8")
        legacy = (PACKAGING / "docs" / "PRE-INTEGRATION.txt").read_text(encoding="utf-8")
        # Current ordinary release notice describes the unsigned prerelease, not CC1/pre-integration
        # and not a time-bound publication state.
        for required in (
            f"EPRJ3 Doctor Studio {CORE_VERSION}",
            "未签名修复预发行（unsigned prerelease）",
            "GitHub unsigned Pre-release 修复版本的发布包",
            "本说明文件随包分发",
            f"release-{CORE_VERSION}",
            "不代表已经通过独立技术验收",
            "head_commit",
            "input_fingerprint",
            "dirty_files",
            "随包复核范围",
            "未代码签名",
            "NotSigned",
            "未加可信 RFC3161 时间戳",
            "v0.3.2",
            "未复验",
            "真实嘉立创 EDA 专业版客户端",
            "全新、无开发环境的 Windows 10/11 虚拟机",
            f"未对 {CORE_VERSION} 重新实测各模型厂商",
            "不表示通过独立验收",
        ):
            self.assertIn(required, candidate)
        for stale_or_false in (
            "competition-candidate-1",
            "WAITING_INDEPENDENT_ACCEPTANCE",
            "尚未公开发布",
            "尚未发布",
            "尚未打tag",
            "HEAD 仍为",
            "待上传",
            "唯一已发布仍是",
            "修复发行候选",
            "已独立验收",
            "已通过独立技术验收",
            "已通过独立验收",
            "已完成独立验收",
        ):
            self.assertNotIn(stale_or_false, candidate)
        # Historical pre-integration notice remains as a legacy input, never shipped in ordinary builds.
        self.assertIn("PRE-INTEGRATION", legacy)
        ps = (PACKAGING / "build.ps1").read_text(encoding="utf-8")
        self.assertIn('if ($PRE_INTEGRATION -and $n -eq "CANDIDATE.txt") { return $false }', ps)
        self.assertIn('if (-not $PRE_INTEGRATION -and $n -eq "PRE-INTEGRATION.txt") { return $false }', ps)
        self.assertNotIn('if ($CANDIDATE -and $n -eq "PRE-INTEGRATION.txt") { return $false }', ps)
        # Emulate the PowerShell selection rules for ordinary vs legacy pre-integration builds.
        notices = ["CANDIDATE.txt", "PRE-INTEGRATION.txt", "说明手册.txt"]
        ordinary = [n for n in notices if n != "PRE-INTEGRATION.txt"]
        pre_integration = [n for n in notices if n != "CANDIDATE.txt"]
        self.assertEqual(ordinary, ["CANDIDATE.txt", "说明手册.txt"])
        self.assertIn("PRE-INTEGRATION.txt", pre_integration)
        self.assertNotIn("CANDIDATE.txt", pre_integration)

    def test_build_script_and_spec_static_hardening_invariants(self) -> None:
        ps = (PACKAGING / "build.ps1").read_text(encoding="utf-8")
        self.assertTrue(all(ord(ch) < 128 for ch in ps), "build.ps1 must remain ASCII-only")
        self.assertNotIn("pip install --upgrade pip", ps)
        self.assertNotIn(".StartsWith($DIST)", ps)
        self.assertIn("Test-PathWithin", ps)
        self.assertIn("check_toolchain.py", ps)
        self.assertIn("verify_build.py", ps)
        self.assertIn("make_version_info.py", ps)
        self.assertIn("Get-AuthenticodeSignature", ps)
        self.assertIn("TimeStamperCertificate", ps)
        self.assertRegex(ps, r'\[string\]\$BuildTag\s*=\s*""')
        self.assertIn('$BuildTag = "release-" + $versionMatch.Groups[1].Value.Trim()', ps)
        self.assertNotRegex(ps, r'\[string\]\$BuildTag\s*=\s*"(?:pre-integration|competition-candidate)')
        self.assertIn('$env:EPRJ3_GUI_VERSION_FILE = $GUI_VERSION_FILE', ps)
        self.assertIn('$env:EPRJ3_CLI_VERSION_FILE = $CLI_VERSION_FILE', ps)
        self.assertIn('--build-tag $BuildTag --out-dir $VERSION_STAGE', ps)
        spec = (PACKAGING / "eprj3_studio.spec").read_text(encoding="utf-8")
        self.assertIn("is_relative_to", spec)
        self.assertIn("EPRJ3_BUILD_STAGING", spec)
        self.assertIn("EPRJ3_BUILD_INFO", spec)
        self.assertIn("version=str(", spec)
        self.assertIn("version=str(gui_version_file)", spec)
        self.assertIn("version=str(cli_version_file)", spec)
        self.assertNotIn('(str(WIN / "_build_info.json"), ".")', spec)


if __name__ == "__main__":
    unittest.main()
