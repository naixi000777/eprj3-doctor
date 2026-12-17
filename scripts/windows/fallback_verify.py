# -*- coding: utf-8 -*-
"""在预集成包上本机强制实测两条回退链（Edge 应用窗口 / 默认浏览器），关闭 INCONCLUSIVE。

强制路径（依据 launcher/winhost.py choose_mode）：
- Edge 应用窗口：EXE --browser（force_browser=True）+ 正常 ProgramFiles → edge_path() 命中 → mode=edge。
- 默认浏览器：EXE --browser + 子进程 env 将 ProgramFiles(x86)/ProgramFiles 指向不存在目录、
  LOCALAPPDATA 隔离（无 Edge）、PATH 最小化 → edge_path()=None → mode=browser → webbrowser.open。
仅改进程级环境变量，不改系统配置、不装 VM。WebView2 在位不影响强制路径。

每模式验证：模式确认 / 控制台窗口出现 / 宿主浏览器窗口出现(新窗口或导航) / 中文首页可达 /
真实画布+体检可用 / 退出后端口释放。结果写 lab/test-results/windows/fallback-verify.json。
运行：python scripts/windows/fallback_verify.py
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LAB = REPO.parent / "final-integration-lab"   # 整合实验目录（仓库相对推导，不随仓库分发）；显式 env 优先
# 隔离应用数据 + 指向预集成包（必须在 import acceptance_run 之前设置）
RESULTS = Path(os.environ.get("EPRJ3_WIN_EVID") or (LAB / "test-results" / "windows"))
os.environ["LOCALAPPDATA"] = str(RESULTS / "fallback-appdata")
os.environ["EPRJ3_WIN_PKG"] = os.environ.get("EPRJ3_WIN_PKG") or str(
    LAB / "build" / "windows" / "dist" / "EPRJ3-Doctor-Studio-Windows-x64-PRE-INTEGRATION")
os.environ["EPRJ3_WIN_EVID"] = str(RESULTS)
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.path.insert(0, str(HERE))
import acceptance_run as A  # noqa: E402

U32 = ctypes.windll.user32
K32 = ctypes.windll.kernel32
SHOTS = RESULTS / "fallback-screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
BROWSERS = {"msedge.exe", "chrome.exe", "firefox.exe", "iexplore.exe", "brave.exe", "opera.exe"}


def enum_windows():
    out = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, lp):
        if U32.IsWindowVisible(hwnd):
            n = U32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            U32.GetWindowTextW(hwnd, buf, n + 1)
            pid = ctypes.c_ulong()
            U32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            out.append({"hwnd": int(hwnd), "pid": int(pid.value), "title": buf.value})
        return True

    U32.EnumWindows(cb, 0)
    return out


def proc_name(pid: int) -> str:
    h = K32.OpenProcess(0x1000, False, int(pid))
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = ctypes.c_ulong(1024)
        if K32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return Path(buf.value).name.lower()
        return ""
    finally:
        K32.CloseHandle(h)


def raw_get(port: int, path: str):
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        conn.request("GET", path)
        r = conn.getresponse()
        return r.status, r.read().decode("utf-8", errors="replace")
    finally:
        conn.close()


def browser_windows(exe_pid: int):
    out = []
    for w in enum_windows():
        if w["pid"] == exe_pid:
            continue
        pn = proc_name(w["pid"])
        if pn in BROWSERS:
            out.append({**w, "proc": pn})
    return out


def find_host_window(exe_pid: int, before_hwnds: set, timeout: float = 25):
    """宿主浏览器窗口：优先标题含 EPRJ3（排除控制台）的浏览器窗口；否则新出现的浏览器窗口。"""
    t0 = time.monotonic()
    diag = []
    while time.monotonic() - t0 < timeout:
        bw = browser_windows(exe_pid)
        diag = bw
        titled = [w for w in bw if "EPRJ3" in w["title"] and "控制台" not in w["title"]]
        if titled:
            w = titled[0]
            return w, (w["hwnd"] not in before_hwnds), diag
        new = [w for w in bw if w["hwnd"] not in before_hwnds]
        if new:
            return new[0], True, diag
        time.sleep(0.4)
    return None, False, diag


def find_console(exe_pid: int, timeout: float = 15):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        for w in enum_windows():
            if w["pid"] == exe_pid and "控制台" in w["title"]:
                return w
        time.sleep(0.3)
    return None


def grab(hwnd: int, path: Path):
    U32.ShowWindow(hwnd, 9)
    U32.SetForegroundWindow(hwnd)
    time.sleep(1.2)
    A.grab_window(hwnd, path)
    return path.stat().st_size


def check(results, name, ok, detail, evidence=None):
    st = "PASS" if ok else "FAIL"
    results.append({"check": name, "status": st, "detail": detail, "evidence": evidence or []})
    print(f"  [{'✓' if ok else '✗'}] {name} — {detail[:170]}", flush=True)


def run_mode(mode: str) -> dict:
    print(f"\n== 强制回退实测: {mode} ==", flush=True)
    results = []
    env = A.clean_env()  # 最小 PATH，去 PYTHON*
    if mode == "browser":
        # 使 edge_path() 返回 None：ProgramFiles 指向不存在目录 + 隔离 LOCALAPPDATA（无 Edge）
        env["ProgramFiles(x86)"] = str(RESULTS / "fallback-appdata" / "no_pf_x86")
        env["ProgramFiles"] = str(RESULTS / "fallback-appdata" / "no_pf")
    args = ["--browser", "--demo", "connector", "--view", "studio"]
    cmd = [str(A.EXE)] + args
    before = {w["hwnd"] for w in enum_windows()}
    proc = subprocess.Popen(cmd, cwd=str(A.PKG), env=env)
    rec = {"mode_requested": mode, "command": " ".join(cmd),
           "env_overrides": ({k: env[k] for k in ("ProgramFiles(x86)", "ProgramFiles")} if mode == "browser"
                             else {"PATH": "minimal(System32)", "ProgramFiles": "kept"}),
           "pid": proc.pid, "checks": results}
    try:
        inst = A.wait_instance(proc.pid, timeout=60)
        if not inst:
            check(results, "启动", False, "实例登记未出现（启动失败）")
            rec["status"] = "FAIL"
            return rec
        port = inst["port"]
        A.wait_health(port)
        h = A.api(port, "GET", "/launch/api/health")[1]
        actual_mode = h.get("mode")
        rec["mode_actual"] = actual_mode
        rec["port"] = port
        check(results, "模式确认", actual_mode == mode, f"health.mode={actual_mode} 期望={mode}（instance.mode={inst.get('mode')}）")

        # 控制台窗口（tkinter，EXE 进程）
        console = find_console(proc.pid)
        check(results, "控制台窗口出现", console is not None,
              f"console={console}", [str(SHOTS / f"{mode}-console.png")] if console else [])
        if console:
            grab(console["hwnd"], SHOTS / f"{mode}-console.png")

        # 宿主浏览器窗口
        host, is_new, diag = find_host_window(proc.pid, before)
        ok_host = host is not None
        rec["browser_windows_diag"] = diag
        check(results, "宿主浏览器窗口出现", ok_host,
              f"host={host} new_window={is_new} proc={proc_name(host['pid']) if host else None} "
              f"browser_windows={len(diag)}",
              [str(SHOTS / f"{mode}-studio.png")] if host else [])
        if host:
            grab(host["hwnd"], SHOTS / f"{mode}-studio.png")
        # 全屏补充证据
        time.sleep(0.5)
        A.SHOTS = SHOTS
        A.shot_full(f"{mode}-fullscreen.png")

        # 中文首页可达（GET / 返回 HTML，用 raw_get）
        s, home = raw_get(port, "/")
        check(results, "中文首页可达", s == 200 and "工程" in home and "EPRJ3" in home, f"GET / status={s}")

        # 真实画布 + 体检可用（--demo connector 已 autorun）
        s, st = A.api(port, "GET", "/api/state")
        has_diff = st.get("diff") is not None and st.get("meta", {}).get("mode") == "compare"
        n_find = len(st.get("inspection", {}).get("findings", []))
        check(results, "真实画布/语义Diff可用", s == 200 and has_diff,
              f"mode={st.get('meta', {}).get('mode')} diff={'有' if has_diff else '无'} inspection_findings={n_find}")
        s, run = A.api(port, "POST", "/launch/api/run", {})
        overall = run.get("overall_status")
        check(results, "设计测试可运行", s == 200 and overall == "FAIL",
              f"connector overall={overall}（T001 FAIL / T002 PASS）")
        s, exp = A.api(port, "POST", "/launch/api/report/export", {})
        rp = Path(exp.get("path", ""))
        check(results, "体检/验收报告可导出", s == 200 and rp.is_file() and rp.stat().st_size > 5000,
              f"kind={exp.get('kind')} file={rp.name} bytes={rp.stat().st_size if rp.is_file() else 0}",
              [str(rp)])

        # 退出 + 端口释放
        ok_exit = A.exit_app(port, proc.pid)
        port_closed = False
        try:
            A.api(port, "GET", "/launch/api/health", timeout=2)
        except OSError:
            port_closed = True
        inst_gone = not (A.DATA / "run" / f"instance-{proc.pid}.json").is_file()
        check(results, "退出后端口释放", ok_exit and port_closed and inst_gone,
              f"exit_ok={ok_exit} port_closed={port_closed} instance_removed={inst_gone}")
        rec["status"] = "PASS" if all(c["status"] == "PASS" for c in results) else "FAIL"
    except Exception as exc:
        check(results, "异常", False, f"{type(exc).__name__}: {exc}")
        rec["status"] = "FAIL"
        try:
            A.exit_app(rec.get("port", 0), proc.pid)
        except Exception:
            pass
    return rec


def main():
    print(f"EXE: {A.EXE}\nDATA: {A.DATA}\nSHOTS: {SHOTS}", flush=True)
    modes = [run_mode("edge"), run_mode("browser")]
    out = {"task": "强制回退链本机实测", "stage": "PRE-INTEGRATION",
           "package": str(A.PKG), "exe": str(A.EXE),
           "webview2_present": A.appinfo.webview2_version() if hasattr(A, "appinfo") else None,
           "note": "仅改进程级环境变量强制路径；不改系统配置/不装VM；WebView2 在位不影响。"
                   "宿主窗口按 Studio 页标题+浏览器进程名定位，前后窗口集对比判定新窗口；PrintWindow 真实截图。",
           "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "modes": modes}
    # webview2 在位情况（独立探测）
    sys.path.insert(0, str(REPO / "packaging" / "windows"))
    try:
        from launcher import appinfo
        out["webview2_present"] = appinfo.webview2_version()
        out["edge_path_normal"] = appinfo.edge_path()
    except Exception:
        pass
    p = RESULTS / "fallback-verify.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = [m for m in modes if m["status"] != "PASS"]
    print(f"\n== 回退实测: {len(modes)} 模式, 非PASS {len(fails)} ==\n证据: {p}", flush=True)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
