# -*- coding: utf-8 -*-
"""EPRJ3 Doctor Studio Windows 启动入口。

双击（无参数）→ 中文首页；拖放文件夹到 EXE / 传入工程路径 → 直接打开工程。
--browser 强制浏览器模式；--no-window 无窗口服务（测试/集成用）。
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import sys
import threading

from . import appinfo, demos
from .server import AppContext, make_server
from .state import ProjectError, StateHolder


def _dpi_aware():
    if os.name == "nt":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="EPRJ3 Doctor Studio", add_help=True,
                                 description="EPRJ3 Doctor Studio — 硬件工程体检与改版验收工作台（Windows 便携版）")
    ap.add_argument("project", nargs="?", help=".eprj3 工程文件夹路径（可拖放到 EXE）")
    ap.add_argument("--compare", help="修改后工程（双版本对照）")
    ap.add_argument("--spec", help="设计测试规格 JSON")
    ap.add_argument("--baseline", help="基线 JSON")
    ap.add_argument("--config", help="规则配置 JSON")
    ap.add_argument("--profile", help="工艺配置档（jlcpcb-standard / jlcpcb-precision / prototype-relaxed）")
    ap.add_argument("--demo", choices=sorted(demos.CASES), help="启动时打开内置演示案例")
    ap.add_argument("--view", choices=("home", "studio"), default="home",
                    help="启动后显示的页面（默认首页；studio 直接进入工作台）")
    ap.add_argument("--port", type=int, default=0, help="本地端口（默认自动选择可用端口）")
    ap.add_argument("--browser", action="store_true", help="强制浏览器模式（不使用 WebView2 独立窗口）")
    ap.add_argument("--no-window", action="store_true", help="无窗口服务模式（测试/集成）")
    ap.add_argument("--version", action="store_true", help="显示版本并退出")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if args.version:
        bi = appinfo.build_info()
        print(f"{appinfo.APP_NAME} {appinfo.display_version()}")
        print(json.dumps(bi, ensure_ascii=False, indent=2))
        return 0

    _dpi_aware()
    holder = StateHolder()
    ctx = AppContext(holder)

    # 端口：指定端口被占用时自动改用可用端口（多实例并行安全）
    try:
        httpd, port = make_server(holder, ctx, args.port)
    except OSError:
        httpd, port = make_server(holder, ctx, 0)
    url = f"http://127.0.0.1:{port}"

    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True, name="studio-http")
    server_thread.start()

    initial_error = None
    if args.demo:
        try:
            demos.open_case(holder, args.demo, autorun=True)
        except Exception as exc:
            initial_error = {"error": "demo_failed", "message": str(exc)}
    elif args.project:
        try:
            holder.open(args.project, compare=args.compare, spec=args.spec,
                        baseline=args.baseline, config=args.config, profile=args.profile)
        except ProjectError as exc:
            initial_error = exc.to_dict()
        except Exception as exc:
            initial_error = {"error": "open_failed", "message": str(exc)}

    if args.no_window:
        ctx.mode = "headless"
        info = appinfo.register_instance(port, ctx.mode)
        print(json.dumps({"url": url, "port": port, "pid": os.getpid(), "mode": ctx.mode,
                          "initial_error": initial_error, "version": appinfo.display_version()},
                         ensure_ascii=True), flush=True)
        try:
            while not ctx.shutdown_event.wait(0.5):
                pass
        except KeyboardInterrupt:
            pass
        finally:
            appinfo.unregister_instance()
            httpd.shutdown()
            httpd.server_close()
        return 0

    from .winhost import choose_mode, run_host
    mode = choose_mode(force_browser=args.browser)
    ctx.mode = mode
    appinfo.register_instance(port, mode)
    if initial_error:
        # 启动参数错误不崩溃：首页展示错误横幅
        holder.last_error = initial_error
    try:
        initial_path = "/studio" if (args.view == "studio" and holder.current is not None) else "/"
        actual = run_host(ctx, url, mode, initial_path=initial_path)
        appinfo.register_instance(port, actual)
    finally:
        appinfo.unregister_instance()
        httpd.shutdown()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
