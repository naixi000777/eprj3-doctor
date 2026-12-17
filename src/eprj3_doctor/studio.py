"""RC3 EPRJ3 Doctor Studio：本地可视化工作台服务（Python 标准库，零第三方依赖）。

安全边界：
- 默认仅绑定 127.0.0.1；不上传用户工程。
- 校验回环 Host；POST 校验同源 Origin 且只接受 application/json（无 Origin 的本机 CLI 兼容）。
- 静态资源仅来自包内 studio_static 目录（防路径穿越）。
- API 只返回解析后的 IR / 基线 / 测试结果，不暴露任意本地文件读取或命令执行。
- 写操作仅限把测试规格保存到启动时指定的 spec 路径（受控目录）。
- POST 请求体大小受限。

前端基于真实工程 IR 绘制 PCB 画布；所有 PASS/FAIL 判定来自后端确定性逻辑，
前端不自行推导或覆盖正式判定。
"""

from __future__ import annotations

import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from . import __version__
from .baseline import create_baseline, inspect_baseline, load_baseline
from .coverage import build_coverage
from .design_tests import (
    generate_candidate_tests,
    load_spec_file,
    loads_spec_json,
    run_design_tests,
    validate_spec,
)
from .fix_contract import semantic_diff, verify_fix
from .project_parser import parse_eprj3_project
from .rules import run_rules
from .rules_config import load_rules_config

_STATIC_DIR = Path(__file__).resolve().parent / "studio_static"
_MAX_BODY = 8 * 1024 * 1024  # 8MB
# Studio 页面的脚本全部来自同源外部模块（无内联脚本、无 eval）。
# 样式保留 'unsafe-inline'：现有画布/检查器会动态设置 style 属性，直接收紧会破坏可视化；
# 脚本与对象边界仍由本策略、同源静态服务和动态文本转义三层约束。
STUDIO_CSP = (
    "default-src 'none'; script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self'; connect-src 'self'; object-src 'none'; "
    "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
)


def _resolve_static_file(base: Path, rel: str) -> Path | None:
    """在静态根目录内解析文件；拒绝目录穿越与同前缀兄弟目录。

    resolve() 同时消除 ``..``、Windows 反斜杠与符号链接；随后用
    Path.is_relative_to 做真实目录包含判断（不能比较字符串前缀）。
    """
    root = base.resolve()
    try:
        target = (root / rel).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            return None
    except (OSError, ValueError):
        return None
    return target


def _spec_sha256(spec: dict | None) -> str | None:
    """规格内容指纹：用于判定缓存结果是否对应当前有效规格（防保存新规格后导出旧结果）。"""
    if spec is None:
        return None
    return hashlib.sha256(json.dumps(spec, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


class StudioState:
    """工作台共享状态（单工程 / 前后对比）。线程锁保护写操作。"""

    def __init__(self, project: str | Path, *, compare: str | Path | None = None,
                 spec_path: str | Path | None = None, baseline_path: str | Path | None = None,
                 profile: str | None = None, config_path: str | Path | None = None,
                 material_snapshot_path: str | Path | None = None):
        self.lock = threading.Lock()
        self.profile = profile
        self.config_path = config_path
        self.before_parsed = parse_eprj3_project(project)
        self.before_ir = self.before_parsed.to_dict()
        after_parsed = parse_eprj3_project(compare) if compare else None
        self.after_ir = after_parsed.to_dict() if after_parsed else None
        self.spec_path = Path(spec_path).resolve() if spec_path else None
        self.baseline_path = Path(baseline_path).resolve() if baseline_path else None
        self.baseline = load_baseline(self.baseline_path) if self.baseline_path else None
        self.spec: dict | None = None
        if self.spec_path and self.spec_path.is_file():
            from .design_tests import resolve_spec_resources
            self.spec = resolve_spec_resources(load_spec_file(self.spec_path), self.spec_path.parent)
        self.results: dict | None = None
        # 结果对应的规格指纹；保存/切换规格后失效，导出据此重算（rc3-win2 P0-2）
        self.results_spec_sha256: str | None = None
        self.cfg = load_rules_config(config_path, profile=profile, project_dir=self.before_parsed.project_dir)
        # before/after 各自按自身根目录解析 .eprj3doctor.json；显式 config/profile 两侧共用。
        self.after_cfg = (
            load_rules_config(config_path, profile=profile, project_dir=after_parsed.project_dir)
            if after_parsed else self.cfg
        )
        # 物料快照只能在启动时作为受管配置指定；HTTP GET 参数绝不参与本机路径解析。
        self.material_snapshot_path: Path | None = None
        self.material_snapshot_root: Path | None = None
        if material_snapshot_path is not None:
            from .material_snapshot import resolve_snapshot_path
            managed = resolve_snapshot_path(material_snapshot_path)
            self.material_snapshot_path = managed
            self.material_snapshot_root = managed.parent
        else:
            bundled = (Path(__file__).resolve().parents[2] / "docs" / "rc3"
                       / "evidence" / "material-snapshot" / "lcsc-resistors.json")
            if bundled.is_file():
                resolved = bundled.resolve()
                self.material_snapshot_path = resolved
                self.material_snapshot_root = resolved.parent

    def _coverage(self, ir: dict) -> dict:
        cfg = self.after_cfg if self.after_ir is not None and ir is self.after_ir else self.cfg
        report = run_rules(ir, cfg)
        return build_coverage(ir, cfg, report, profile=self.profile, config_path=self.config_path)

    def review_component(self, designator: str, board: str | None = None) -> dict:
        """只读器件审查；可信快照只来自启动时受管路径，坏快照显式报错。"""
        from .component_review import review_component, attach_bom
        with self.lock:
            ir = self.after_ir if self.after_ir is not None else self.before_ir
            rep = run_rules(ir, self.cfg)
            baseline_ir = self.before_ir if self.after_ir is not None else None
            rev = review_component(attach_bom(ir, rep.get("bom", [])), designator, board,
                                   baseline_ir=baseline_ir)
            if self.material_snapshot_path is not None and rev.get("found"):
                from .material_snapshot import load_snapshot, lookup_part, evaluate_material_spec
                snap = load_snapshot(
                    self.material_snapshot_path,
                    allowed_roots=[self.material_snapshot_root] if self.material_snapshot_root else None,
                )
                supplier = rev["pcb"].get("supplier_part") or rev["schematic"].get("supplier_part")
                manufacturer = rev["pcb"].get("manufacturer_part") or rev["schematic"].get("manufacturer_part")
                design_value = rev["pcb"].get("value") or rev["schematic"].get("value")
                part = lookup_part(snap, supplier)
                rev["material_spec"] = evaluate_material_spec(supplier, manufacturer, design_value, part)
                rev["material_spec"]["snapshot_sha256"] = snap.get("_verified_sha256")
            return rev

    def _diff(self) -> dict | None:
        if self.after_ir is None:
            return None
        sd = semantic_diff(self.before_ir, self.after_ir)
        b_report = run_rules(self.before_ir, self.cfg)
        a_report = run_rules(self.after_ir, self.after_cfg)
        b_cov = build_coverage(self.before_ir, self.cfg, b_report,
                               profile=self.profile, config_path=self.config_path)
        a_cov = build_coverage(self.after_ir, self.after_cfg, a_report,
                               profile=self.profile, config_path=self.config_path)
        ctx_b = {"config_sha256": b_cov["effective_config"].get("sha256"),
                 "enabled_rules": sorted(k for k, v in b_cov["rules"].items() if v.get("status") == "executed"),
                 "documents_parsed": b_cov["documents_parsed"], "rules_executed": len(b_cov["rules"])}
        ctx_a = {"config_sha256": a_cov["effective_config"].get("sha256"),
                 "enabled_rules": sorted(k for k, v in a_cov["rules"].items() if v.get("status") == "executed"),
                 "documents_parsed": a_cov["documents_parsed"], "rules_executed": len(a_cov["rules"])}
        vf = verify_fix(b_report, a_report, before_ir=self.before_ir, after_ir=self.after_ir,
                        context_before=ctx_b, context_after=ctx_a)
        return {"semantic_diff": sd, "verified_fix": vf}

    def state_payload(self) -> dict:
        with self.lock:
            boards = [{"uuid": d.get("board_uuid"), "title": d.get("title")}
                      for d in self.before_ir.get("pcb", {}).get("documents", [])]
            # 单工程体检真实 findings（rc3-win2 P0-1）：与同配置 CLI run_rules 一致。
            before_report = run_rules(self.before_ir, self.cfg)
            inspection = {"source": "before", "summary": before_report["summary"],
                          "findings": before_report["findings"]}
            inspection_after = None
            if self.after_ir is not None:
                after_report = run_rules(self.after_ir, self.after_cfg)
                inspection_after = {"source": "after", "summary": after_report["summary"],
                                    "findings": after_report["findings"]}
            payload = {
                "meta": {
                    "tool_version": __version__,
                    "mode": "compare" if self.after_ir is not None else "single",
                    "project_name": self.before_ir.get("project", {}).get("name"),
                    "boards": boards,
                    "spec_path": str(self.spec_path) if self.spec_path else None,
                    "baseline_path": str(self.baseline_path) if self.baseline_path else None,
                },
                "before": self.before_ir,
                "after": self.after_ir,
                "baseline": inspect_baseline(self.baseline_path) if self.baseline_path else None,
                "spec": self.spec,
                "results": self.results,
                "diff": self._diff(),
                "coverage": self._coverage(self.before_ir),
                "inspection": inspection,
                "inspection_after": inspection_after,
            }
            return payload

    def run_tests(self, spec: dict | None) -> dict:
        with self.lock:
            use_spec = spec if spec is not None else self.spec
            if use_spec is None:
                return {"error": "no_spec", "message": "未提供测试规格"}
            ok, errors = validate_spec(use_spec)
            if not ok:
                return {"error": "invalid_spec", "spec_errors": errors}
            result = run_design_tests(
                use_spec, self.after_ir if self.after_ir is not None else self.before_ir,
                baseline=self.baseline,
                before_ir=self.before_ir if self.after_ir is not None else None,
                profile=self.profile, config_path=self.config_path,
            )
            self.results = result
            self.spec = use_spec
            self.results_spec_sha256 = _spec_sha256(use_spec)
            return result

    def save_spec(self, spec: dict) -> dict:
        ok, errors = validate_spec(spec)
        if not ok:
            return {"error": "invalid_spec", "spec_errors": errors}
        if self.spec_path is None:
            return {"error": "no_spec_path", "message": "启动时未指定 --spec，无法保存"}
        with self.lock:
            self.spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
            self.spec = spec
            # 规格已变更：旧结果不得再标作当前结论（rc3-win2 P0-2）
            self.results = None
            self.results_spec_sha256 = None
        return {"ok": True, "path": str(self.spec_path)}

    def build_export(self, spec_override: dict | None = None) -> dict:
        """导出单一事实来源（rc3-win2 P0-2/P0-3，rc3-win3 绑定当前已应用规格）。

        - spec_override：用户当前已应用规格（可未写盘）。导出据此重算，不要求先保存到磁盘，
          也不把 transient override 写回服务端已保存状态。
        - 有规格：结果缺失或规格指纹不匹配 → 按该规格重算后渲染设计测试报告。
        - 无规格：渲染真实体检报告，设计测试单列「未运行」，不伪造设计 PASS/ERROR。
        返回 {kind, html, payload, overall_status}；payload 即 HTML 内嵌 JSON，
        启动层伴随 JSON 与之完全一致。
        """
        from .html_design_report import render_design_test_html, render_inspection_html
        with self.lock:
            ir = self.after_ir if self.after_ir is not None else self.before_ir
            cov = self._coverage(ir)
            spec = spec_override if spec_override is not None else self.spec
            if spec is not None:
                sha = _spec_sha256(spec)
                result = self.results
                if result is None or self.results_spec_sha256 != sha:
                    result = run_design_tests(
                        spec, ir, baseline=self.baseline,
                        before_ir=self.before_ir if self.after_ir is not None else None,
                        profile=self.profile, config_path=self.config_path,
                    )
                    # 仅当导出的是服务端自身规格时才回写缓存；transient override 不污染已保存状态
                    if spec_override is None:
                        self.results = result
                        self.results_spec_sha256 = sha
                html_text = render_design_test_html(
                    result, before_ir=self.before_ir, after_ir=self.after_ir, spec=spec)
                payload = {"kind": "design_test", "result": result, "spec": spec}
                return {"kind": "design_test", "html": html_text, "payload": payload,
                        "overall_status": result.get("overall_status")}
            cfg = self.after_cfg if self.after_ir is not None and ir is self.after_ir else self.cfg
            report = run_rules(ir, cfg)
            html_text = render_inspection_html(report, cov, before_ir=ir)
            payload = {"kind": "inspection", "inspection": report, "coverage": cov,
                       "design_tests": {"status": "not_run", "reason": "no_spec_provided"}}
            return {"kind": "inspection", "html": html_text, "payload": payload,
                    "overall_status": None}


def _make_handler(state: StudioState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # 静默默认日志
            pass

        def _host_ok(self) -> bool:
            """只接受回环 Host，防 DNS rebinding。"""
            raw = (self.headers.get("Host") or "").strip().lower()
            if not raw:
                return False
            hostname = raw.rsplit(":", 1)[0] if raw.count(":") == 1 else raw
            return hostname in ("127.0.0.1", "localhost")

        def _origin_ok(self) -> bool:
            """拒绝跨站浏览器请求；无 Origin 的本机 CLI/curl 调用仍兼容。"""
            origin = self.headers.get("Origin")
            if origin is None:
                return True
            port = self.server.server_address[1]
            allowed = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
            if port == 80:
                allowed.update(("http://127.0.0.1", "http://localhost"))
            return origin.strip().lower().rstrip("/") in allowed

        def _json_content_type_ok(self) -> bool:
            """POST 必须为 application/json，迫使浏览器跨源请求先经过 CORS 预检。"""
            ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            return ctype == "application/json"

        def _send_json(self, obj: Any, code: int = 200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, path: Path, content_type: str):
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            if path.suffix.lower() in (".html", ".htm"):
                self.send_header("Content-Security-Policy", STUDIO_CSP)
            self.end_headers()
            self.wfile.write(data)

        def _read_body(self) -> dict:
            length = int(self.headers.get("Content-Length", 0))
            if length < 0 or length > _MAX_BODY:
                raise ValueError("body_too_large")
            raw = self.rfile.read(length) if length else b"{}"
            return loads_spec_json(raw.decode("utf-8") or "{}")

        def do_GET(self):
            if not self._host_ok():
                return self._send_json({"error": "forbidden_host"}, 403)
            path = urlparse(self.path).path
            if path == "/api/health":
                return self._send_json({"ok": True, "tool_version": __version__})
            if path == "/api/state":
                return self._send_json(state.state_payload())
            if path == "/api/impact":
                from urllib.parse import parse_qs
                from .impact import analyze_impact, net_presence_crosscheck
                q = parse_qs(urlparse(self.path).query)
                desig = (q.get("designator") or [None])[0]
                ir = state.after_ir if state.after_ir is not None else state.before_ir
                out = {"net_presence": net_presence_crosscheck(ir)}
                if desig:
                    out["impact"] = analyze_impact(ir, desig, (q.get("board") or [None])[0])
                return self._send_json(out)
            if path == "/api/review":
                from urllib.parse import parse_qs
                q = parse_qs(urlparse(self.path).query)
                desig = (q.get("designator") or [None])[0]
                if not desig:
                    return self._send_json({"error": "designator_required"}, 400)
                try:
                    rev = state.review_component(desig, (q.get("board") or [None])[0])
                except (ValueError, OSError) as exc:
                    return self._send_json(
                        {"error": "invalid_material_snapshot", "message": str(exc)}, 400
                    )
                return self._send_json(rev)
            if path == "/" or path == "/index.html":
                index = _STATIC_DIR / "index.html"
                if index.is_file():
                    return self._send_file(index, "text/html; charset=utf-8")
                return self._send_json({"error": "frontend_not_built"}, 500)
            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                target = _resolve_static_file(_STATIC_DIR, rel)
                if target is None:
                    return self._send_json({"error": "not_found"}, 404)
                ctype = {".js": "application/javascript", ".css": "text/css", ".svg": "image/svg+xml",
                         ".json": "application/json", ".html": "text/html"}.get(target.suffix, "application/octet-stream")
                return self._send_file(target, ctype + "; charset=utf-8")
            return self._send_json({"error": "not_found"}, 404)

        def do_POST(self):
            if not self._host_ok():
                return self._send_json({"error": "forbidden_host"}, 403)
            if not self._origin_ok():
                return self._send_json({"error": "forbidden_origin"}, 403)
            if not self._json_content_type_ok():
                return self._send_json({"error": "unsupported_media_type"}, 415)
            path = urlparse(self.path).path
            try:
                body = self._read_body()
            except (ValueError, json.JSONDecodeError) as exc:
                return self._send_json({"error": "bad_body", "message": str(exc)}, 400)
            if path == "/api/run":
                return self._send_json(state.run_tests(body.get("spec")))
            if path == "/api/spec/validate":
                ok, errors = validate_spec(body.get("spec"))
                return self._send_json({"ok": ok, "errors": errors})
            if path == "/api/spec/save":
                return self._send_json(state.save_spec(body.get("spec") or {}))
            if path == "/api/spec/generate":
                ir = state.after_ir if state.after_ir is not None else state.before_ir
                spec = generate_candidate_tests(
                    ir, designators=body.get("designators"), locks=body.get("locks"),
                    baseline_sha=(state.baseline or {}).get("semantic_sha256"),
                    baseline_full_sha=(state.baseline or {}).get("full_semantic_sha256"),
                )
                return self._send_json(spec)
            if path == "/api/export/html":
                export = state.build_export(spec_override=body.get("spec"))
                return self._send_json({"html": export["html"], "kind": export["kind"],
                                        "overall_status": export["overall_status"],
                                        "payload": export["payload"]})
            return self._send_json({"error": "not_found"}, 404)

    return Handler


def serve_studio(
    project: str | Path, *, compare: str | Path | None = None,
    spec_path: str | Path | None = None, baseline_path: str | Path | None = None,
    port: int = 8765, profile: str | None = None, config_path: str | Path | None = None,
    open_browser: bool = True, material_snapshot_path: str | Path | None = None,
) -> int:
    """启动 Studio 本地服务（阻塞）。仅绑定 127.0.0.1。"""
    state = StudioState(project, compare=compare, spec_path=spec_path, baseline_path=baseline_path,
                        profile=profile, config_path=config_path,
                        material_snapshot_path=material_snapshot_path)
    handler = _make_handler(state)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    url = f"http://127.0.0.1:{port}"
    print(f"[studio] EPRJ3 Doctor Studio {__version__} 已启动: {url}")
    print(f"[studio] 工程: {state.before_ir.get('project', {}).get('name')} | 模式: {'对比' if compare else '单工程'}")
    print("[studio] 仅绑定 127.0.0.1，不上传工程。Ctrl+C 停止。")
    if open_browser:
        import webbrowser
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[studio] 已停止")
    finally:
        httpd.server_close()
    return 0
