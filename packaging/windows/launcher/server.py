# -*- coding: utf-8 -*-
"""Windows 启动层本地 HTTP 服务：中文首页 + RC3 Studio 复用 + 启动器 API。

复用策略：直接继承 RC3 studio._make_handler(state) 生成的处理器，
通过 StateProxy 支持运行时切换工程；不重写任何 RC3 API/规则/解析逻辑。
安全边界：仅绑定 127.0.0.1；Host/Origin 校验（防 DNS rebinding）；
静态资源防路径穿越；POST 体 8MB 上限；不暴露任意文件读取/命令执行。
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from eprj3_doctor import studio as rc3_studio

from . import appinfo, demos
from .state import ProjectError, StateHolder

_MAX_BODY = 8 * 1024 * 1024


class AppContext:
    """宿主（webview/浏览器）与 HTTP 服务之间的共享上下文。"""

    def __init__(self, holder: StateHolder):
        self.holder = holder
        self.mode = "pending"
        self.port = 0
        self.started_at = time.monotonic()
        self.shutdown_event = threading.Event()
        self.pick_path = None          # callable(kind) -> str | None（由宿主注入）
        self.request_shutdown = None   # callable()（由宿主注入）
        self.open_url = None           # callable(url)（浏览器模式打开页面）
        self.eval_js = None            # callable(script) -> Any（仅 webview 宿主注入，测试探针用）

    def trigger_shutdown(self):
        self.shutdown_event.set()
        fn = self.request_shutdown
        if fn:
            threading.Thread(target=fn, daemon=True).start()


def _safe_name(name: str) -> str:
    return re.sub(r'[^\w\u4e00-\u9fff.-]+', '_', name or "project")[:60] or "project"


def make_server(holder: StateHolder, ctx: AppContext, port: int = 0):
    base_handler = rc3_studio._make_handler(holder.proxy)
    static_dir = appinfo.launcher_static_dir()
    studio_static = rc3_studio._STATIC_DIR

    class Handler(base_handler):
        # -- 基础工具 ------------------------------------------------------
        def log_message(self, *args):
            pass

        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").split(":")[0].strip().lower()
            return host in ("127.0.0.1", "localhost", "")

        def _origin_ok(self) -> bool:
            origin = self.headers.get("Origin")
            if not origin:
                return True
            allowed = (f"http://127.0.0.1:{ctx.port}", f"http://localhost:{ctx.port}")
            return origin in allowed

        def _json(self, obj, code: int = 200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _file(self, path: Path, ctype: str, extra_headers: dict | None = None):
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _static(self, rel: str):
            root = static_dir.resolve()
            try:
                target = (root / rel).resolve()
                allowed = target.is_relative_to(root) and target.is_file()
            except (OSError, ValueError):
                allowed = False
            if not allowed:
                return self._json({"error": "not_found"}, 404)
            ctype = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
                     ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml",
                     ".ico": "image/x-icon", ".png": "image/png", ".json": "application/json"}.get(
                         target.suffix, "application/octet-stream")
            extra = None
            if target.suffix.lower() in (".html", ".htm"):
                extra = {"Content-Security-Policy": rc3_studio.STUDIO_CSP,
                         "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}
            return self._file(target, ctype, extra)

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length", 0))
            if length > _MAX_BODY:
                raise ValueError("请求体过大")
            raw = self.rfile.read(length) if length else b"{}"
            return json.loads(raw.decode("utf-8") or "{}")

        def _studio_index(self):
            index = studio_static / "index.html"
            if not index.is_file():
                return self._json({"error": "frontend_missing",
                                   "message": "前端资源缺失，请重新解压完整发行包"}, 500)
            html = index.read_text(encoding="utf-8")
            inject = '<script src="/home/static/studio-bridge.js"></script>\n</body>'
            html = html.replace("</body>", inject, 1)
            data = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", rc3_studio.STUDIO_CSP)
            self.end_headers()
            self.wfile.write(data)

        def _require_project(self) -> bool:
            if holder.current is None:
                self._json({"error": "no_project", "message": "尚未打开工程，请先在首页选择工程"}, 409)
                return False
            return True

        # -- GET -----------------------------------------------------------
        def do_GET(self):
            if not self._host_ok():
                return self._json({"error": "forbidden_host"}, 403)
            path = urlparse(self.path).path
            try:
                if path == "/" or path == "/home":
                    return self._static("home.html")
                if path == "/favicon.ico":
                    ico = static_dir / "logo.ico"
                    if ico.is_file():
                        return self._file(ico, "image/x-icon")
                    return self._json({"error": "not_found"}, 404)
                if path.startswith("/home/static/"):
                    return self._static(path[len("/home/static/"):])
                if path in ("/studio", "/studio/"):
                    return self._studio_index()
                if path.startswith("/launch/api/"):
                    return self._launch_get(path)
                if path.startswith("/api/") and path != "/api/health" and holder.current is None:
                    return self._json({"error": "no_project", "message": "尚未打开工程"}, 409)
                return super().do_GET()
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:
                self._json({"error": "internal", "message": f"{type(exc).__name__}: {exc}"}, 500)

        def _launch_get(self, path: str):
            if path == "/launch/api/health":
                return self._json({
                    "ok": True, "app": appinfo.APP_NAME, "version": appinfo.display_version(),
                    "build": appinfo.build_info(), "mode": ctx.mode, "port": ctx.port,
                    "pid": os.getpid(), "uptime_seconds": round(time.monotonic() - ctx.started_at, 1),
                    "project": holder.summary(),
                })
            if path == "/launch/api/env":
                return self._json(appinfo.env_status())
            if path == "/launch/api/diagnostics":
                return self._json(appinfo.diagnostics())
            if path == "/launch/api/instances":
                return self._json({"instances": appinfo.list_instances()})
            if path == "/launch/api/recents":
                return self._json({"recents": holder.recents()})
            if path == "/launch/api/state":
                s = holder.summary()
                cur = holder.current
                if cur is not None and cur.results:
                    r = cur.results
                    s["results"] = {"overall_status": r.get("overall_status"), "counts": r.get("counts"),
                                    "exit_code": r.get("exit_code")}
                return self._json(s)
            if path == "/launch/api/demo/list":
                out = {}
                for case, meta in demos.CASES.items():
                    ws = demos.workspace(case)
                    out[case] = {**meta, "prepared": (ws / "manifest.json").is_file(),
                                 "workspace": str(ws)}
                return self._json({"cases": out})
            if path == "/launch/api/report/latest":
                files = sorted(appinfo.reports_dir().glob("report-*.html"),
                               key=lambda p: p.stat().st_mtime, reverse=True)
                return self._json({"reports": [{"filename": p.name, "path": str(p),
                                                "mtime": p.stat().st_mtime} for p in files[:20]]})
            return self._json({"error": "not_found"}, 404)

        # -- POST ----------------------------------------------------------
        def do_POST(self):
            if not self._host_ok():
                return self._json({"error": "forbidden_host"}, 403)
            if not self._origin_ok():
                return self._json({"error": "forbidden_origin"}, 403)
            path = urlparse(self.path).path
            try:
                if path.startswith("/launch/api/"):
                    body = self._body()
                    return self._launch_post(path, body)
                if path.startswith("/api/") and holder.current is None:
                    return self._json({"error": "no_project", "message": "尚未打开工程"}, 409)
                return super().do_POST()
            except ProjectError as exc:
                return self._json(exc.to_dict(), 400)
            except (ValueError, json.JSONDecodeError) as exc:
                return self._json({"error": "bad_body", "message": str(exc)}, 400)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:
                self._json({"error": "internal", "message": f"{type(exc).__name__}: {exc}"}, 500)

        def _launch_post(self, path: str, body: dict):
            if path == "/launch/api/open":
                if not body.get("path"):
                    raise ProjectError("missing_path", "缺少工程路径")
                out = holder.open(body["path"], compare=body.get("compare"), spec=body.get("spec"),
                                  baseline=body.get("baseline"), config=body.get("config"),
                                  profile=body.get("profile"))
                out["redirect"] = "/studio"
                return self._json(out)
            if path == "/launch/api/open-dialog":
                kind = body.get("kind", "project")
                if kind not in ("project", "compare", "spec", "baseline", "config"):
                    raise ProjectError("bad_kind", f"未知选择类型: {kind}")
                if not ctx.pick_path:
                    return self._json({"error": "dialog_unavailable",
                                       "message": "当前模式不支持原生对话框，请直接输入路径"}, 501)
                picked = ctx.pick_path(kind)
                if not picked:
                    return self._json({"cancelled": True})
                return self._json({"ok": True, "path": picked})
            if path == "/launch/api/reload":
                return self._json(holder.reload())
            if path == "/launch/api/recents/clear":
                return self._json(holder.clear_recents())
            if path == "/launch/api/demo/prepare":
                case = body.get("case", "")
                if case not in demos.CASES:
                    raise ProjectError("unknown_case", f"未知演示案例: {case}")
                prov = demos.prepare(case, force=bool(body.get("force")))
                return self._json({"ok": True, "provenance": prov})
            if path == "/launch/api/demo/reset":
                case = body.get("case", "")
                if case not in demos.CASES:
                    raise ProjectError("unknown_case", f"未知演示案例: {case}")
                return self._json(demos.reset(case))
            if path == "/launch/api/demo/open":
                case = body.get("case", "")
                if case not in demos.CASES:
                    raise ProjectError("unknown_case", f"未知演示案例: {case}")
                out = demos.open_case(holder, case, body.get("view"),
                                      autorun=bool(body.get("autorun", True)))
                return self._json(out)
            if path == "/launch/api/run":
                if not self._require_project():
                    return
                return self._json(holder.current.run_tests(body.get("spec")))
            if path == "/launch/api/report/export":
                if not self._require_project():
                    return
                import uuid
                state = holder.current
                # 绑定用户当前已应用规格（可未写盘）；无 override 时用服务端规格（rc3-win3 P0-2）
                export = state.build_export(spec_override=body.get("spec"))
                meta = holder.meta
                ts = time.strftime("%Y%m%d-%H%M%S")
                # 唯一导出标识（rc3-win2 P1-4）：同秒/同名/双实例不覆盖，HTML/JSON 共用
                export_id = f"{ts}-{uuid.uuid4().hex[:8]}"
                base = f"report-{_safe_name(meta.get('project_name'))}-{export_id}"
                rp = appinfo.reports_dir() / f"{base}.html"
                rp.write_text(export["html"], encoding="utf-8")
                # 伴随 JSON 与 HTML 内嵌 payload 完全一致（rc3-win2 P0-2/P0-3）
                (appinfo.reports_dir() / f"{base}.json").write_text(
                    json.dumps(export["payload"], ensure_ascii=False, indent=2), encoding="utf-8")
                return self._json({"ok": True, "path": str(rp), "filename": rp.name,
                                   "kind": export["kind"], "export_id": export_id,
                                   "overall_status": export["overall_status"],
                                   "reports_dir": str(appinfo.reports_dir())})
            if path == "/launch/api/report/open-dir":
                os.startfile(str(appinfo.reports_dir()))
                return self._json({"ok": True, "reports_dir": str(appinfo.reports_dir())})
            if path == "/launch/api/report/open":
                fn = body.get("filename", "")
                target = (appinfo.reports_dir() / fn).resolve()
                if target.parent != appinfo.reports_dir().resolve() or not target.is_file():
                    raise ProjectError("bad_report", "报告文件不存在")
                os.startfile(str(target))
                return self._json({"ok": True})
            if path == "/launch/api/open-reports-dir":
                os.startfile(str(appinfo.reports_dir()))
                return self._json({"ok": True})
            if path == "/launch/api/exit":
                self._json({"ok": True, "message": "正在退出"})
                ctx.trigger_shutdown()
                return
            if path == "/launch/api/debug/dom":
                # 测试专用 DOM 探针：仅当 EPRJ3_STUDIO_DEBUG=1 且 webview 宿主可用时启用，
                # 供独立验收读取真实页面 DOM 与 CLI 交叉对照。默认关闭，不扩大常规权限。
                if os.environ.get("EPRJ3_STUDIO_DEBUG") != "1":
                    return self._json({"error": "debug_disabled",
                                       "message": "DOM 探针默认关闭（需 EPRJ3_STUDIO_DEBUG=1）"}, 403)
                if not ctx.eval_js:
                    return self._json({"error": "dom_unavailable",
                                       "message": "当前宿主不支持 DOM 读取（需 WebView2 独立窗口）"}, 501)
                script = body.get("script", "")
                if not isinstance(script, str) or not script:
                    raise ProjectError("bad_script", "缺少 script")
                try:
                    result = ctx.eval_js(script)
                except Exception as exc:
                    return self._json({"error": "eval_failed", "message": str(exc)}, 500)
                return self._json({"ok": True, "result": result})
            return self._json({"error": "not_found"}, 404)

    class _Server(ThreadingHTTPServer):
        # Windows 下 SO_REUSEADDR 会允许"绑定"到已被他人监听的端口（导致静默共享、
        # 实际不服务）。关闭 reuse 以便端口被占用时真正抛 OSError，触发自动避让。
        allow_reuse_address = False
        daemon_threads = True

    httpd = _Server(("127.0.0.1", port), Handler)
    actual_port = httpd.server_address[1]
    ctx.port = actual_port
    return httpd, actual_port
