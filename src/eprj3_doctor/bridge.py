"""EPRJ3 Doctor 扩展本地只读直连桥（Python 标准库，零第三方依赖）。

安全边界：
- 仅绑定 127.0.0.1；不上传用户工程，不暴露任意本地文件读取或命令执行。
- 仅允许 GET 与 OPTIONS；POST/PUT/DELETE 一律返回 405。
- 校验回环 Host（127.0.0.1 / localhost），防 DNS rebinding。
- 强制令牌鉴权（X-EPRJ3-Bridge-Token 或 Authorization: Bearer），使用 hmac.compare_digest 比较。
- 支持 CORS 预检与 Private Network Access（Access-Control-Allow-Private-Network: true），
  以便嘉立创 EDA 专业版扩展 iframe 通过 sys_ClientUrl.request / fetch 访问。
"""

from __future__ import annotations

import hmac
import json
import secrets
import shutil
import tempfile
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from . import __version__
from .baseline import load_baseline
from .coverage import build_coverage
from .design_tests import (
    SUPPORTED_ASSERTIONS,
    load_spec_file,
    resolve_spec_resources,
    run_design_tests,
)
from .fix_contract import semantic_diff, verify_fix
from .project_parser import parse_eprj3_project
from .rules import CANONICAL_RULE_IDS, run_rules
from .rules_config import load_rules_config

BRIDGE_SCHEMA = "eprj3-doctor.ext-bridge/v1"
DEFAULT_BRIDGE_PORT = 8765


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class BridgeState:
    """本地直连桥共享状态（只读解析与受控刷新）。"""

    def __init__(
        self,
        project: str | Path | None = None,
        *,
        compare: str | Path | None = None,
        spec_path: str | Path | None = None,
        baseline_path: str | Path | None = None,
        profile: str | None = None,
        config_path: str | Path | None = None,
        demo: bool = False,
    ):
        self.lock = threading.Lock()
        self.demo = bool(demo)
        self.profile = profile
        self.config_path = config_path
        self._tmp_dir: tempfile.TemporaryDirectory[str] | None = None

        if self.demo:
            from .demo_declarative import SAMPLE_DIR, _apply_damaging_revision

            self._tmp_dir = tempfile.TemporaryDirectory(prefix="eprj3-bridge-demo-")
            tmp_root = Path(self._tmp_dir.name)
            before_dir = tmp_root / "before" / "project"
            after_dir = tmp_root / "after" / "project"
            shutil.copytree(SAMPLE_DIR / "project", before_dir)
            shutil.copytree(SAMPLE_DIR / "project", after_dir)
            _apply_damaging_revision(after_dir)
            self.project_path: Path | None = before_dir.resolve()
            self.compare_path: Path | None = after_dir.resolve()
            self.spec_path: Path | None = (SAMPLE_DIR / "acceptance" / "design-tests.json").resolve()
            self.baseline_path: Path | None = (SAMPLE_DIR / "acceptance" / "baseline.json").resolve()
        else:
            if project is None or not str(project).strip():
                raise ValueError("必须指定工程目录或启用 --demo")
            self.project_path = Path(project).resolve()
            self.compare_path = Path(compare).resolve() if compare else None
            self.spec_path = Path(spec_path).resolve() if spec_path else None
            self.baseline_path = Path(baseline_path).resolve() if baseline_path else None

        self.before_ir: dict[str, Any] = {}
        self.after_ir: dict[str, Any] | None = None
        self.spec: dict[str, Any] | None = None
        self.baseline: dict[str, Any] | None = None
        self.cfg: dict[str, Any] = {}
        self.after_cfg: dict[str, Any] = {}
        self._load_from_disk()

    def _load_from_disk(self) -> None:
        assert self.project_path is not None
        before_parsed = parse_eprj3_project(self.project_path)
        self.before_ir = before_parsed.to_dict()
        after_parsed = parse_eprj3_project(self.compare_path) if self.compare_path else None
        self.after_ir = after_parsed.to_dict() if after_parsed else None
        self.baseline = load_baseline(self.baseline_path) if self.baseline_path else None
        if self.spec_path and self.spec_path.is_file():
            self.spec = resolve_spec_resources(load_spec_file(self.spec_path), self.spec_path.parent)
        else:
            self.spec = None
        self.cfg = load_rules_config(
            self.config_path, profile=self.profile, project_dir=before_parsed.project_dir
        )
        self.after_cfg = (
            load_rules_config(self.config_path, profile=self.profile, project_dir=after_parsed.project_dir)
            if after_parsed
            else self.cfg
        )

    def close(self) -> None:
        if self._tmp_dir is not None:
            self._tmp_dir.cleanup()
            self._tmp_dir = None

    def _mode(self) -> str:
        if self.demo:
            return "demo"
        return "compare" if self.after_ir is not None else "single"

    def health_payload(self) -> dict[str, Any]:
        with self.lock:
            return {
                "ok": True,
                "schema_version": BRIDGE_SCHEMA,
                "tool_version": __version__,
                "project_name": self.before_ir.get("project", {}).get("name"),
                "mode": self._mode(),
                "demo": self.demo,
                "has_spec": self.spec is not None,
                "has_baseline": self.baseline is not None,
                "has_compare": self.after_ir is not None,
                "rules_total": len(CANONICAL_RULE_IDS),
                "assertions_total": len(SUPPORTED_ASSERTIONS),
            }

    def report_payload(self, *, refresh: bool = False) -> dict[str, Any]:
        with self.lock:
            if refresh and not self.demo:
                self._load_from_disk()
            target_ir = self.after_ir if self.after_ir is not None else self.before_ir
            target_cfg = self.after_cfg if self.after_ir is not None else self.cfg

            check_raw = run_rules(target_ir, target_cfg)
            coverage = build_coverage(
                target_ir,
                target_cfg,
                check_raw,
                profile=self.profile,
                config_path=self.config_path,
            )
            check_report = {
                "summary": check_raw["summary"],
                "findings": check_raw["findings"],
                "coverage": coverage,
            }

            design_test_report = None
            if self.spec is not None:
                design_test_report = run_design_tests(
                    self.spec,
                    target_ir,
                    baseline=self.baseline,
                    before_ir=self.before_ir if self.after_ir is not None else None,
                    profile=self.profile,
                    config_path=self.config_path,
                )

            verified_fix = None
            if self.after_ir is not None:
                sd = semantic_diff(self.before_ir, self.after_ir)
                b_report = run_rules(self.before_ir, self.cfg)
                b_cov = build_coverage(
                    self.before_ir, self.cfg, b_report, profile=self.profile, config_path=self.config_path
                )
                ctx_b = {
                    "config_sha256": b_cov["effective_config"].get("sha256"),
                    "enabled_rules": sorted(k for k, v in b_cov["rules"].items() if v.get("status") == "executed"),
                    "documents_parsed": b_cov["documents_parsed"],
                    "rules_executed": len(b_cov["rules"]),
                }
                ctx_a = {
                    "config_sha256": coverage["effective_config"].get("sha256"),
                    "enabled_rules": sorted(k for k, v in coverage["rules"].items() if v.get("status") == "executed"),
                    "documents_parsed": coverage["documents_parsed"],
                    "rules_executed": len(coverage["rules"]),
                }
                vf = verify_fix(
                    b_report,
                    check_raw,
                    before_ir=self.before_ir,
                    after_ir=self.after_ir,
                    context_before=ctx_b,
                    context_after=ctx_a,
                )
                verified_fix = {
                    "verdict": vf.get("verdict"),
                    "reason": vf.get("reason"),
                    "semantic_diff_summary": sd.get("summary") if isinstance(sd, dict) else None,
                }

            return {
                "schema_version": BRIDGE_SCHEMA,
                "tool_version": __version__,
                "generated_at": _utc_now(),
                "refreshed": bool(refresh),
                "project_name": self.before_ir.get("project", {}).get("name"),
                "mode": self._mode(),
                "rules_total": len(CANONICAL_RULE_IDS),
                "assertions_total": len(SUPPORTED_ASSERTIONS),
                "design_test_report": design_test_report,
                "check_report": check_report,
                "verified_fix": verified_fix,
            }


def _make_bridge_handler(state: BridgeState, token: str):
    class BridgeHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _host_ok(self) -> bool:
            raw = (self.headers.get("Host") or "").strip().lower()
            if not raw:
                return False
            hostname = raw.rsplit(":", 1)[0] if raw.count(":") == 1 else raw
            return hostname in ("127.0.0.1", "localhost")

        def _cors_headers(self) -> None:
            origin = self.headers.get("Origin")
            if origin:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
                self.send_header(
                    "Access-Control-Allow-Headers",
                    "Authorization, X-EPRJ3-Bridge-Token, Content-Type",
                )
                self.send_header("Access-Control-Allow-Private-Network", "true")

        def _token_ok(self) -> bool:
            provided = (self.headers.get("X-EPRJ3-Bridge-Token") or "").strip()
            if not provided:
                auth = (self.headers.get("Authorization") or "").strip()
                if auth.lower().startswith("bearer "):
                    provided = auth[7:].strip()
            if not provided:
                return False
            return hmac.compare_digest(provided, token)

        def _send_json(self, obj: Any, code: int = 200) -> None:
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self._cors_headers()
            self.end_headers()
            self.wfile.write(body)

        def _reject_write(self) -> None:
            if not self._host_ok():
                return self._send_json({"error": "forbidden_host"}, 403)
            return self._send_json({"error": "method_not_allowed"}, 405)

        def do_POST(self):
            return self._reject_write()

        def do_PUT(self):
            return self._reject_write()

        def do_DELETE(self):
            return self._reject_write()

        def do_OPTIONS(self):
            if not self._host_ok():
                return self._send_json({"error": "forbidden_host"}, 403)
            path = urlparse(self.path).path
            if not path.startswith("/api/ext/"):
                return self._send_json({"error": "not_found"}, 404)
            self.send_response(204)
            self.send_header("Cache-Control", "no-store")
            self._cors_headers()
            self.end_headers()

        def do_GET(self):
            if not self._host_ok():
                return self._send_json({"error": "forbidden_host"}, 403)
            if not self._token_ok():
                return self._send_json(
                    {"error": "unauthorized", "message": "缺少或无效的本地直连桥令牌"},
                    401,
                )
            parsed = urlparse(self.path)
            path = parsed.path
            if path == "/api/ext/health":
                return self._send_json(state.health_payload())
            if path == "/api/ext/report":
                q = parse_qs(parsed.query)
                raw_refresh = (q.get("refresh") or [""])[0].strip().lower()
                refresh = raw_refresh in ("1", "true", "yes")
                return self._send_json(state.report_payload(refresh=refresh))
            return self._send_json({"error": "not_found"}, 404)

    return BridgeHandler


def serve_bridge(
    project: str | Path | None = None,
    *,
    compare: str | Path | None = None,
    spec_path: str | Path | None = None,
    baseline_path: str | Path | None = None,
    port: int = DEFAULT_BRIDGE_PORT,
    profile: str | None = None,
    config_path: str | Path | None = None,
    demo: bool = False,
    token: str | None = None,
) -> int:
    """启动本地只读直连桥服务（阻塞）。仅绑定 127.0.0.1。"""
    use_token = token.strip() if token and token.strip() else secrets.token_hex(16)
    state = BridgeState(
        project,
        compare=compare,
        spec_path=spec_path,
        baseline_path=baseline_path,
        profile=profile,
        config_path=config_path,
        demo=demo,
    )
    handler = _make_bridge_handler(state, use_token)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    actual_port = httpd.server_address[1]
    print(f"[bridge] EPRJ3 Doctor 扩展本地直连桥 {__version__} 已启动（仅绑定 127.0.0.1，只读）")
    print(f"[bridge] 工程: {state.before_ir.get('project', {}).get('name')} | 模式: {state._mode()}")
    print(f"[bridge] 扩展一键连接串: http://127.0.0.1:{actual_port}#{use_token}")
    print("[bridge] 请在嘉立创 EDA 扩展面板点击「直连本地引擎」并粘贴上方连接串。Ctrl+C 停止。")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[bridge] 已停止")
    finally:
        httpd.server_close()
        state.close()
    return 0
