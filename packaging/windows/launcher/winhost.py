# -*- coding: utf-8 -*-
"""Windows 桌面宿主：WebView2 独立窗口优先，Edge 应用窗口 / 默认浏览器回退。

模式 W（webview）：pywebview EdgeChromium 独立窗口，原生目录对话框 + 原生拖放。
模式 E（edge）：系统 Edge --app 独立窗口 + 原生控制台（tkinter），控制台含拖放区。
模式 B（browser）：默认浏览器 + 原生控制台（tkinter），控制台提供明确退出方式。
所有模式共用同一 127.0.0.1 本地服务；退出仅管理本应用创建的进程。
"""
from __future__ import annotations

import http.client
import json
import queue
import re
import subprocess
import threading
import time
import webbrowser
from concurrent.futures import Future
from pathlib import Path

from . import appinfo
from .state import ProjectError


def choose_mode(force_browser: bool = False) -> str:
    if not force_browser and appinfo.webview2_version():
        try:
            import webview  # noqa: F401
            return "webview"
        except Exception:
            pass
    return "edge" if appinfo.edge_path() else "browser"


def _api(ctx, method: str, path: str, body: dict | None = None, timeout: float = 300):
    conn = http.client.HTTPConnection("127.0.0.1", ctx.port, timeout=timeout)
    try:
        payload = json.dumps(body or {}).encode("utf-8") if method == "POST" else None
        headers = {"Content-Type": "application/json"} if payload else {}
        conn.request(method, path, body=payload, headers=headers)
        resp = conn.getresponse()
        return json.loads(resp.read().decode("utf-8"))
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 模式 W：pywebview WebView2 独立窗口
# ---------------------------------------------------------------------------

def run_webview(ctx, url: str, initial_path: str = "/") -> bool:
    """返回 True 表示正常退出；False 表示宿主初始化失败（调用方回退）。"""
    import webview
    from webview.dom import DOMEventHandler

    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    holder = ctx.holder

    def pick(kind: str):
        if kind in ("project", "compare"):
            r = window.create_file_dialog(webview.FOLDER_DIALOG)
        else:
            r = window.create_file_dialog(webview.OPEN_DIALOG, file_types=("JSON 文件 (*.json)",))
        if not r:
            return None
        return r[0] if isinstance(r, (tuple, list)) else r

    ctx.pick_path = pick
    ctx.eval_js = lambda script: window.evaluate_js(script)

    def open_and_go(path: str):
        try:
            holder.open(path)
            window.load_url(url + "/studio")
        except ProjectError as exc:
            msg = json.dumps(exc.to_dict(), ensure_ascii=False)
            try:
                window.evaluate_js(f"window.__homeError && window.__homeError({msg})")
            except Exception:
                pass

    def on_drop(event):
        files = (event or {}).get("dataTransfer", {}).get("files", [])
        paths = [f.get("pywebviewFullPath") for f in files if f.get("pywebviewFullPath")]
        if paths:
            open_and_go(paths[0])

    def on_loaded():
        try:
            el = window.dom.get_element("#dropzone")
            if el is not None:
                el.events.drop += DOMEventHandler(on_drop, prevent_default=True, stop_propagation=True)
        except Exception:
            pass

    window = webview.create_window(
        appinfo.APP_NAME, url + initial_path, width=1440, height=900, min_size=(1024, 700),
        background_color="#101317", text_select=True,
    )
    ctx.request_shutdown = lambda: window.destroy()
    window.events.loaded += on_loaded
    window.events.closing += lambda: ctx.shutdown_event.set()

    try:
        webview.start()
    except Exception as exc:
        print(f"[host] WebView2 宿主失败，回退浏览器模式: {type(exc).__name__}: {exc}", flush=True)
        return False
    return True


# ---------------------------------------------------------------------------
# 模式 E/B：tkinter 控制台 + Edge 应用窗口 / 默认浏览器
# ---------------------------------------------------------------------------

class _UiDispatcher:
    """把对话框等 UI 调用封送到 tkinter 主线程。"""

    def __init__(self, root):
        self.root = root
        self.q: queue.Queue = queue.Queue()
        self._pump()

    def _pump(self):
        try:
            while True:
                fn, fut = self.q.get_nowait()
                try:
                    fut.set_result(fn())
                except Exception as exc:
                    fut.set_exception(exc)
        except queue.Empty:
            pass
        try:
            self.root.after(40, self._pump)
        except Exception:
            pass

    def call(self, fn, timeout: float = 600):
        fut: Future = Future()
        self.q.put((fn, fut))
        return fut.result(timeout=timeout)


def run_browser(ctx, url: str, use_edge: bool, initial_path: str = "/") -> None:
    import tkinter as tk
    from tkinter import filedialog, ttk

    page_url = url + initial_path

    dnd_ok = False
    try:
        from tkinterdnd2 import DND_FILES, TkinterDnD
        root = TkinterDnD.Tk()
        dnd_ok = True
    except Exception:
        root = tk.Tk()

    holder = ctx.holder
    dispatcher = _UiDispatcher(root)
    edge_proc = None

    # -- 页面宿主 ----------------------------------------------------------
    if use_edge:
        edge = appinfo.edge_path()
        try:
            edge_proc = subprocess.Popen([
                edge, f"--app={page_url}", f"--user-data-dir={appinfo.edge_profile_dir()}",
                "--no-first-run", "--no-default-browser-check",
                "--window-size=1440,900", "--window-position=60,40",
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            edge_proc = None
    if edge_proc is None:
        webbrowser.open(page_url)
        ctx.mode = "browser"
    else:
        ctx.mode = "edge"

        def watch_edge():
            time.sleep(1.5)
            if edge_proc.poll() is not None:
                # Edge 启动失败 → 默认浏览器兜底
                webbrowser.open(page_url)
                ctx.mode = "browser"
                return
            edge_proc.wait()
            if not ctx.shutdown_event.is_set():
                ctx.trigger_shutdown()

        threading.Thread(target=watch_edge, daemon=True).start()

    # -- 原生对话框 --------------------------------------------------------
    def pick(kind: str):
        def _dlg():
            if kind in ("project", "compare"):
                return filedialog.askdirectory(parent=root, title="选择 .eprj3 工程文件夹")
            return filedialog.askopenfilename(parent=root, title="选择 JSON 文件",
                                              filetypes=[("JSON 文件", "*.json")])
        try:
            return dispatcher.call(_dlg) or None
        except Exception:
            return None

    ctx.pick_path = pick

    # -- 控制台窗口 --------------------------------------------------------
    root.title(f"{appinfo.APP_NAME} — 控制台")
    root.configure(bg="#16191f")
    root.geometry("400x600+80+60")
    root.minsize(360, 520)
    try:
        root.tk.call("tk", "scaling", root.winfo_fpixels("1i") / 72.0)
    except Exception:
        pass

    BG, BG2, TX, TX2, TEAL, LINE = "#16191f", "#1c2027", "#e8ecf2", "#aab3c2", "#2dd4bf", "#2a2f3a"
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=TX, font=("Microsoft YaHei UI", 10))
    style.configure("Sub.TLabel", background=BG, foreground=TX2, font=("Microsoft YaHei UI", 9))
    style.configure("Title.TLabel", background=BG, foreground=TEAL, font=("Microsoft YaHei UI", 13, "bold"))
    style.configure("TButton", background=BG2, foreground=TX, borderwidth=1,
                    focusthickness=0, font=("Microsoft YaHei UI", 10), padding=(10, 7))
    style.map("TButton", background=[("active", "#2b3140")], foreground=[("active", TEAL)])
    style.configure("Accent.TButton", background="#123f3a", foreground=TEAL, font=("Microsoft YaHei UI", 10, "bold"))
    style.map("Accent.TButton", background=[("active", "#1a5c53")])
    style.configure("Exit.TButton", background="#3a2326", foreground="#f0564f")
    style.map("Exit.TButton", background=[("active", "#4d2b2f")])

    frm = ttk.Frame(root, padding=14)
    frm.pack(fill="both", expand=True)
    ttk.Label(frm, text=appinfo.APP_NAME, style="Title.TLabel").pack(anchor="w")
    ttk.Label(frm, text=appinfo.APP_SUBTITLE, style="Sub.TLabel").pack(anchor="w", pady=(0, 8))
    status_var = tk.StringVar(value=f"服务 http://127.0.0.1:{ctx.port}")
    proj_var = tk.StringVar(value="当前工程：未打开")
    ttk.Label(frm, textvariable=status_var, style="Sub.TLabel").pack(anchor="w")
    ttk.Label(frm, textvariable=proj_var, style="Sub.TLabel").pack(anchor="w", pady=(0, 10))

    msg_var = tk.StringVar(value="")
    msg_lbl = ttk.Label(frm, textvariable=msg_var, style="Sub.TLabel", wraplength=340)
    msg_lbl.pack(anchor="w", pady=(0, 6))

    def set_msg(text: str):
        root.after(0, lambda: msg_var.set(text))

    def refresh_status():
        def work():
            try:
                s = _api(ctx, "GET", "/launch/api/state", timeout=10)
                meta = s.get("meta") or {}
                name = meta.get("project_name") or "未打开"
                mode = "对比" if meta.get("mode") == "compare" else "单工程"
                root.after(0, lambda: proj_var.set(f"当前工程：{name}（{mode}）"))
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def act(method, path, body=None, after=None):
        def work():
            try:
                r = _api(ctx, method, path, body)
                if r.get("error"):
                    set_msg(f"⚠ {r.get('message') or r.get('error')}")
                elif after:
                    after(r)
                refresh_status()
            except Exception as exc:
                set_msg(f"⚠ 操作失败: {exc}")
        threading.Thread(target=work, daemon=True).start()

    def open_project():
        def work():
            p = pick("project")
            if p:
                act("POST", "/launch/api/open", {"path": p},
                    after=lambda r: set_msg(f"✓ 已打开 {r.get('meta', {}).get('project_name', '')}"))
        threading.Thread(target=work, daemon=True).start()

    def compare_versions():
        def work():
            a = pick("project")
            if not a:
                return
            set_msg("请选择修改后（第二个）工程文件夹…")
            b = pick("compare")
            if not b:
                return
            act("POST", "/launch/api/open", {"path": a, "compare": b},
                after=lambda r: set_msg("✓ 已加载双版本对照"))
        threading.Thread(target=work, daemon=True).start()

    def export_report():
        act("POST", "/launch/api/report/export", {},
            after=lambda r: set_msg(f"✓ 报告已导出：{r.get('filename', '')}"))

    buttons = [
        ("打开工程…", open_project, "Accent.TButton"),
        ("比较两个版本…", compare_versions, "TButton"),
        ("运行设计测试", lambda: act("POST", "/launch/api/run", {},
                                  after=lambda r: set_msg(f"✓ 测试完成：{r.get('overall_status', '?')}")), "TButton"),
        ("导出 HTML 报告", export_report, "TButton"),
        ("打开首页", lambda: webbrowser.open(url), "TButton"),
        ("打开报告目录", lambda: act("POST", "/launch/api/report/open-dir", {}), "TButton"),
    ]
    for text, cmd, st in buttons:
        ttk.Button(frm, text=text, command=cmd, style=st).pack(fill="x", pady=3)

    drop_text = "拖入工程文件夹到此处" if dnd_ok else "将工程文件夹拖到 EXE 图标即可打开"
    drop = tk.Label(frm, text=f"⬇ {drop_text}", bg=BG2, fg=TX2,
                    font=("Microsoft YaHei UI", 10), relief="flat", bd=0,
                    highlightthickness=1, highlightbackground=LINE, pady=14)
    drop.pack(fill="x", pady=(10, 4))
    if dnd_ok:
        drop.drop_target_register(DND_FILES)

        def on_drop(event):
            raw = event.data or ""
            paths = [m[0] or m[1] for m in re.findall(r"\{([^}]*)\}|(\S+)", raw)]
            if paths:
                act("POST", "/launch/api/open", {"path": paths[0]},
                    after=lambda r: set_msg(f"✓ 已打开 {r.get('meta', {}).get('project_name', '')}"))
        drop.dnd_bind("<<Drop>>", on_drop)

    ttk.Label(frm, text="仅本机 127.0.0.1 · 工程不上传 · 可选 AI 默认关闭",
              style="Sub.TLabel").pack(anchor="w", pady=(6, 2))
    ttk.Button(frm, text="退出 EPRJ3 Doctor Studio", command=lambda: ctx.trigger_shutdown(),
               style="Exit.TButton").pack(fill="x", pady=(6, 0))

    ctx.request_shutdown = lambda: root.after(0, root.quit)
    root.protocol("WM_DELETE_WINDOW", lambda: ctx.trigger_shutdown())
    refresh_status()
    root.after(2000, lambda: refresh_status())
    root.mainloop()

    # 仅清理本应用启动的 Edge 应用窗口进程
    if edge_proc is not None and edge_proc.poll() is None:
        try:
            edge_proc.terminate()
            edge_proc.wait(timeout=5)
        except Exception:
            pass
    try:
        root.destroy()
    except Exception:
        pass


def run_host(ctx, url: str, mode: str, initial_path: str = "/") -> str:
    """按模式运行宿主；webview 失败自动回退。返回实际使用的模式。"""
    if mode == "webview":
        ctx.mode = "webview"
        if run_webview(ctx, url, initial_path):
            return "webview"
        mode = "edge" if appinfo.edge_path() else "browser"
    run_browser(ctx, url, use_edge=(mode == "edge"), initial_path=initial_path)
    return ctx.mode
