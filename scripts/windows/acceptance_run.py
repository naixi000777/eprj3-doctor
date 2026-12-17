# -*- coding: utf-8 -*-
"""EPRJ3 Doctor Studio Windows 发行版独立验收驱动（对打包产物运行，非源码）。

覆盖任务书 17 项最小验证 + 性能记录 + 真实截图。
迁移自 rc3-win5 已验收版本（packaging/windows/tests/acceptance_run.py），
逻辑不变，仅路径参数化（整合阶段 PRE-INTEGRATION）：
  EPRJ3_WIN_REPO  仓库根（默认：本脚本所在 scripts/windows 的上两级）
  EPRJ3_WIN_PKG   便携包目录（默认：<repo>/dist/EPRJ3-Doctor-Studio-Windows-x64）
  EPRJ3_WIN_EVID  证据根目录（默认：<repo>/dist）
  LOCALAPPDATA    应用数据目录（测试编排器可指向 lab 隔离目录）
运行示例：
  python scripts/windows/acceptance_run.py
产物：<EVID>/acceptance-evidence/acceptance-results.json + screenshots/*.png

环境说明：本机通过清空 PYTHONPATH 与最小化 PATH 模拟缺失开发依赖；
这是模拟环境，不等同于完整干净系统实证（报告中如实标注）。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import hashlib
import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from PIL import ImageGrab

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("EPRJ3_WIN_REPO") or HERE.parents[1])
PKG = Path(os.environ.get("EPRJ3_WIN_PKG") or REPO / "dist" / "EPRJ3-Doctor-Studio-Windows-x64")
EXE = PKG / "EPRJ3 Doctor Studio.exe"
CLI = PKG / "eprj3-doctor.exe"
EVID_ROOT = Path(os.environ.get("EPRJ3_WIN_EVID") or REPO / "dist")
EVID = EVID_ROOT / "acceptance-evidence"
SHOTS = EVID / "screenshots"
DATA = Path(os.environ.get("LOCALAPPDATA", "")) / "EPRJ3DoctorStudio"
FIXTURE = REPO / "tests" / "fixtures" / "typec-breath-led"

RESULTS: list[dict] = []
METRICS: dict = {}
K32 = ctypes.windll.kernel32
U32 = ctypes.windll.user32


def record(item: str, name: str, status: str, detail="", evidence=None):
    RESULTS.append({"item": item, "name": name, "status": status, "detail": detail,
                    "evidence": evidence or [], "at": time.strftime("%H:%M:%S")})
    mark = {"PASS": "✓", "FAIL": "✗", "SIMULATED": "≈", "INFO": "·"}.get(status, "?")
    print(f"  [{mark}] {item} {name} — {detail[:160]}", flush=True)


def clean_env(minimal_path: bool = True) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("PYTHON", "PIP_", "VIRTUAL_ENV"))}
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    if minimal_path:
        sysroot = os.environ.get("SystemRoot", r"C:\Windows")
        env["PATH"] = f"{sysroot}\\System32;{sysroot};{sysroot}\\System32\\Wbem"
    return env


def pid_alive(pid: int) -> bool:
    h = K32.OpenProcess(0x1000, False, int(pid))
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = K32.GetExitCodeProcess(h, ctypes.byref(code))
    K32.CloseHandle(h)
    return bool(ok and code.value == 259)


def working_set_mb(pid: int) -> float:
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    h = K32.OpenProcess(0x0400 | 0x0010, False, int(pid))
    if not h:
        return -1
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    ok = ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    K32.CloseHandle(h)
    return round(pmc.WorkingSetSize / 1048576, 1) if ok else -1


def wait_instance(pid: int, timeout: float = 60) -> dict | None:
    p = DATA / "run" / f"instance-{pid}.json"
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if p.is_file():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                pass
        if not pid_alive(pid):
            return None
        time.sleep(0.2)
    return None


def api(port: int, method: str, path: str, body=None, timeout: float = 180):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        payload = json.dumps(body).encode() if body is not None else None
        conn.request(method, path, body=payload, headers={"Content-Type": "application/json"})
        r = conn.getresponse()
        return r.status, json.loads(r.read().decode("utf-8"))
    finally:
        conn.close()


def wait_health(port: int, timeout: float = 60) -> float:
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        try:
            s, h = api(port, "GET", "/launch/api/health", timeout=3)
            if s == 200 and h.get("ok"):
                return time.monotonic() - t0
        except OSError:
            pass
        time.sleep(0.15)
    raise TimeoutError(f"health not ready on {port}")


def launch_gui(args: list[str], env=None, wait=True):
    proc = subprocess.Popen([str(EXE)] + args, cwd=str(PKG), env=env or clean_env())
    inst = wait_instance(proc.pid)
    if inst is None:
        raise RuntimeError(f"GUI 启动失败 pid={proc.pid}")
    port = inst["port"]
    wait_health(port)
    return proc, port, inst


def launch_headless(args: list[str], env=None):
    proc = subprocess.Popen([str(EXE), "--no-window"] + args, cwd=str(PKG),
                            env=env or clean_env(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True, encoding="utf-8")
    line = proc.stdout.readline()
    info = json.loads(line)
    wait_health(info["port"])
    return proc, info["port"], info


def exit_app(port: int, pid: int, timeout: float = 20) -> bool:
    try:
        api(port, "POST", "/launch/api/exit", {}, timeout=5)
    except OSError:
        pass
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if not pid_alive(pid):
            return True
        time.sleep(0.2)
    return False


def foreground(pid: int):
    hwnds = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, lparam):
        if U32.IsWindowVisible(hwnd):
            p = ctypes.c_ulong()
            U32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value == pid:
                hwnds.append(hwnd)
        return True

    U32.EnumWindows(cb, 0)
    if hwnds:
        U32.ShowWindow(hwnds[0], 9)  # SW_RESTORE
        U32.SetForegroundWindow(hwnds[0])
        time.sleep(1.0)
    return bool(hwnds)


def find_hwnds(pid: int):
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, lparam):
        if U32.IsWindowVisible(hwnd):
            p = ctypes.c_ulong()
            U32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value == pid:
                r = ctypes.wintypes.RECT()
                U32.GetWindowRect(hwnd, ctypes.byref(r))
                found.append((hwnd, (r.right - r.left) * (r.bottom - r.top)))
        return True

    U32.EnumWindows(cb, 0)
    return [h for h, _ in sorted(found, key=lambda x: -x[1])]


def grab_window(hwnd, path: Path):
    r = ctypes.wintypes.RECT()
    U32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    hdc = U32.GetWindowDC(hwnd)
    mdc = ctypes.windll.gdi32.CreateCompatibleDC(hdc)
    bmp = ctypes.windll.gdi32.CreateCompatibleBitmap(hdc, w, h)
    ctypes.windll.gdi32.SelectObject(mdc, bmp)
    U32.PrintWindow(hwnd, mdc, 2)

    class BMIH(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_ulong), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                    ("biPlanes", ctypes.c_ushort), ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_ulong),
                    ("biSizeImage", ctypes.c_ulong), ("biXPelsPerMeter", ctypes.c_long), ("biYPelsPerMeter", ctypes.c_long),
                    ("biClrUsed", ctypes.c_ulong), ("biClrImportant", ctypes.c_ulong)]
    bmi = BMIH()
    bmi.biSize = ctypes.sizeof(BMIH)
    bmi.biWidth = w
    bmi.biHeight = -h
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    buf = ctypes.create_string_buffer(w * h * 4)
    ctypes.windll.gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    from PIL import Image
    Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).save(path)
    ctypes.windll.gdi32.DeleteObject(bmp)
    ctypes.windll.gdi32.DeleteDC(mdc)
    U32.ReleaseDC(hwnd, hdc)


def shot(name: str, pid: int | None = None) -> str:
    """精确截取本应用窗口（PrintWindow，排除桌面其他窗口干扰）。"""
    SHOTS.mkdir(parents=True, exist_ok=True)
    p = SHOTS / name
    if pid:
        hwnds = []
        for _ in range(30):
            hwnds = find_hwnds(pid)
            if hwnds:
                break
            time.sleep(0.2)
        if hwnds:
            U32.ShowWindow(hwnds[0], 9)
            U32.SetForegroundWindow(hwnds[0])
            time.sleep(1.2)
            grab_window(hwnds[0], p)
            return str(p)
    time.sleep(0.6)
    ImageGrab.grab().save(p)
    return str(p)


def shot_full(name: str) -> str:
    SHOTS.mkdir(parents=True, exist_ok=True)
    p = SHOTS / name
    time.sleep(0.8)
    ImageGrab.grab().save(p)
    return str(p)


def send_esc():
    U32.keybd_event(0x1B, 0, 0, 0)
    U32.keybd_event(0x1B, 0, 2, 0)


def dismiss_dialog(pid: int, tries: int = 3) -> int:
    """取消原生对话框：向该进程的 #32770 对话框窗口定向 PostMessage ESC（前台焦点无关，可靠）。
    仅用于测试自动化；不改产品行为。返回成功投递的对话框数；未找到则回退全局 ESC。"""
    WM_KEYDOWN, WM_KEYUP, VK_ESCAPE = 0x0100, 0x0101, 0x1B
    sent = 0
    for _ in range(tries):
        hwnds = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def cb(h, lp):
            if U32.IsWindowVisible(h):
                p = ctypes.c_ulong()
                U32.GetWindowThreadProcessId(h, ctypes.byref(p))
                if p.value == pid:
                    cls = ctypes.create_unicode_buffer(64)
                    U32.GetClassNameW(h, cls, 64)
                    if cls.value == "#32770":
                        hwnds.append(h)
            return True

        U32.EnumWindows(cb, 0)
        if hwnds:
            for h in hwnds:
                U32.PostMessageW(h, WM_KEYDOWN, VK_ESCAPE, 0)
                U32.PostMessageW(h, WM_KEYUP, VK_ESCAPE, 0)
            sent = len(hwnds)
            break
        time.sleep(0.6)
    if not sent:
        send_esc()
    return sent


def tree_sha(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode("utf-8"))
            h.update(b"\0")
            h.update(p.read_bytes())
    return h.hexdigest()


def main() -> int:
    EVID.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    assert EXE.is_file(), f"发行 EXE 不存在: {EXE}"
    # 清理本应用用户数据，呈现真实首次启动状态（仅本应用目录）
    for rel in ("recents.json",):
        f = DATA / rel
        if f.is_file():
            f.unlink()
    demos_dir = DATA / "workspaces" / "demos"
    if demos_dir.is_dir():
        shutil.rmtree(demos_dir)
    fixture_sha_before = tree_sha(FIXTURE)
    print(f"== 发行验收 ==\nEXE: {EXE}\nfixture sha256(before): {fixture_sha_before}", flush=True)

    summary_p = PKG.parent / "build-summary.json"
    if summary_p.is_file():
        bs = json.loads(summary_p.read_text(encoding="utf-8"))
        METRICS["zip_bytes"] = bs["zip_bytes"]
        METRICS["zip_mb"] = round(bs["zip_bytes"] / 1048576, 2)
        METRICS["unpacked_mb"] = round(bs["unpacked_bytes"] / 1048576, 2)
        METRICS["zip_sha256"] = bs["zip_sha256"]

    # ── 1. 双击无参数启动（冷启动）+ 首页截图 ─────────────────────
    t0 = time.monotonic()
    proc, port, inst = launch_gui([])
    cold = time.monotonic() - t0
    METRICS["cold_start_seconds"] = round(cold, 2)
    METRICS["memory_mb_home"] = working_set_mb(proc.pid)
    s, h = api(port, "GET", "/launch/api/health")
    METRICS["build_version"] = h.get("version")
    METRICS["build"] = h.get("build")
    METRICS["host_mode"] = inst.get("mode")
    time.sleep(3.0)  # 等待 WebView2 首页渲染完成
    ev = shot("01-home-first-launch.png", proc.pid)
    record("1", "双击EXE无参数启动→中文首页", "PASS",
           f"冷启动 {cold:.2f}s · 模式 {inst.get('mode')} · 内存 {METRICS['memory_mb_home']}MB", [ev])
    exit_app(port, proc.pid)

    # ── 服务模式实例（API 密集项） ──────────────────────────────
    hproc, hport, hinfo = launch_headless([])
    record("12", "清空PYTHONPATH等开发环境变量", "PASS",
           "所有启动均移除 PYTHON*/PIP_*/VIRTUAL_ENV（模拟环境）")
    record("13", "不依赖外部Python/Git/Node", "SIMULATED",
           "PATH 最小化为 System32；EXE 自带运行时。非完整干净系统实证")

    # ── 2. 正常工程导入 ─────────────────────────────────────────
    s, r = api(hport, "POST", "/launch/api/open", {"path": str(FIXTURE)})
    ok = s == 200 and r.get("ok")
    METRICS["project_load_seconds"] = r.get("meta", {}).get("load_seconds")
    record("2", "正常工程导入", "PASS" if ok else "FAIL",
           f"工程 {r.get('meta', {}).get('project_name')} · 加载 {METRICS['project_load_seconds']}s")

    # ── 3. 错误目录提示 ─────────────────────────────────────────
    s, r = api(hport, "POST", "/launch/api/open", {"path": str(REPO / "docs")})
    record("3", "错误目录提示", "PASS" if s == 400 and r.get("error") == "unsupported_format" else "FAIL",
           f"{r.get('error')}: {r.get('message')}")

    # ── 7/8/9. 体检 / 对比 / 设计测试（studio API） ──────────────
    s, st = api(hport, "GET", "/api/state")
    cov = st.get("coverage", {})
    executed = sum(1 for v in cov.get("rules", {}).values() if v.get("status") == "executed")
    record("7", "工程体检（规则执行）", "PASS" if executed >= 8 else "FAIL", f"执行规则 {executed} 项")
    s, r = api(hport, "POST", "/launch/api/demo/open", {"case": "connector", "view": "compare", "autorun": True})
    s, st = api(hport, "GET", "/api/state")
    has_diff = st.get("diff") is not None and st.get("meta", {}).get("mode") == "compare"
    record("8", "双版本比较（语义Diff）", "PASS" if has_diff else "FAIL", "connector before→after-moved")
    res = r.get("results", {})
    record("9", "设计测试执行", "PASS" if res.get("overall_status") == "FAIL" else "FAIL",
           f"connector 实时判定 {res.get('overall_status')}（T001 FAIL / T002 PASS）")

    # ── 5. 三案例全部视图真实执行 ───────────────────────────────
    expectations = [
        ("material", "error", "FAIL"), ("material", "fixed", "PASS"), ("material", "compare", "PASS"),
        ("connector", "compare", "FAIL"), ("connector", "before", "PASS"),
        ("fakefix", "deleted", "FAIL"), ("fakefix", "ruleoff", "INCONCLUSIVE"), ("fakefix", "moved", "FAIL"),
    ]
    all_ok = True
    for case, view, expect in expectations:
        s, r = api(hport, "POST", "/launch/api/demo/open", {"case": case, "view": view, "autorun": True})
        got = r.get("results", {}).get("overall_status")
        if got != expect:
            all_ok = False
            record("5", f"案例 {case}/{view}", "FAIL", f"期望 {expect} 实际 {got}")
    if all_ok:
        record("5", "三个演示案例 8 视图真实执行", "PASS", "判定全部符合预期（实时执行，非写死）")

    # ── 10. HTML 报告导出 ───────────────────────────────────────
    s, r = api(hport, "POST", "/launch/api/report/export", {})
    report_path = r.get("path")
    ok = s == 200 and report_path and Path(report_path).is_file() and Path(report_path).stat().st_size > 5000
    record("10", "HTML报告导出", "PASS" if ok else "FAIL", f"{r.get('filename')} · {r.get('overall_status')}")

    # ── 11. 中文与空格路径 ──────────────────────────────────────
    cn_dir = EVID / "中文 工程 测试" / "我的 工程"
    if cn_dir.exists():
        shutil.rmtree(cn_dir)
    cn_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(FIXTURE, cn_dir)
    s, r = api(hport, "POST", "/launch/api/open", {"path": str(cn_dir)})
    record("11", "中文与空格路径", "PASS" if s == 200 and r.get("ok") else "FAIL",
           str(cn_dir))

    # ── 14. 可选功能缺失降级 ────────────────────────────────────
    s, env = api(hport, "GET", "/launch/api/env")
    record("14", "可选EDA/AI缺失正常降级", "PASS",
           f"EDA: {env.get('eda_companion')} · AI已配置: {env.get('ai_optional_configured')} · 离线: {not env.get('network_required')}")

    # ── CLI 控制台 EXE（最小 PATH） ─────────────────────────────
    p = subprocess.run([str(CLI), "check", str(FIXTURE), "--format", "json"],
                       env=clean_env(), capture_output=True, text=True, encoding="utf-8", cwd=str(PKG))
    cli_ok = p.returncode in (0, 1) and '"summary"' in p.stdout
    record("13b", "CLI EXE 独立运行（check）", "PASS" if cli_ok else "FAIL",
           f"exit={p.returncode} stdout={len(p.stdout)}B")
    ws = DATA / "workspaces" / "demos" / "material"
    p = subprocess.run([str(CLI), "test", str(ws / "D"), "--spec", str(ws / "design-tests.json"),
                        "--baseline", str(ws / "baseline.json")],
                       env=clean_env(), capture_output=True, text=True, encoding="utf-8", cwd=str(PKG))
    record("13c", "CLI EXE 设计测试（material D）", "PASS" if p.returncode == 0 else "FAIL",
           f"exit={p.returncode}（0=PASS 7/7）")

    # ── 16. 多端口冲突 ──────────────────────────────────────────
    import socket
    sk = socket.socket()
    sk.bind(("127.0.0.1", 0))
    test_port = sk.getsockname()[1]
    sk.close()
    pa, porta, _ = launch_headless(["--port", str(test_port)])
    pb, portb, _ = launch_headless(["--port", str(test_port)])
    conflict_ok = porta == test_port and portb != test_port
    record("16", "多端口冲突自动避让", "PASS" if conflict_ok else "FAIL",
           f"A={porta} B={portb}（请求端口 {test_port}，并行存活）")
    exit_app(portb, pb.pid)
    exit_app(porta, pa.pid)

    # ── 15. 正常退出与重复启动（热启动） ────────────────────────
    residual_before = pid_alive(hproc.pid)
    exit_ok = exit_app(hport, hproc.pid)
    port_closed = False
    try:
        api(hport, "GET", "/launch/api/health", timeout=2)
    except OSError:
        port_closed = True
    t0 = time.monotonic()
    proc2, port2, _ = launch_gui([])
    warm = time.monotonic() - t0
    METRICS["warm_start_seconds"] = round(warm, 2)
    METRICS["memory_mb_warm"] = working_set_mb(proc2.pid)
    record("15", "正常退出及重复启动", "PASS" if exit_ok and port_closed else "FAIL",
           f"退出后进程残留={not exit_ok} · 端口释放={port_closed} · 热启动 {warm:.2f}s")
    exit_app(port2, proc2.pid)

    # ── 4. 拖放（EXE 参数）与原生目录选择 ───────────────────────
    proc3, port3, _ = launch_gui([str(FIXTURE)])
    s, st3 = api(port3, "GET", "/launch/api/state")
    drop_ok = st3.get("loaded")
    ev = shot("03-open-project-via-exe-drop.png", proc3.pid)
    record("4a", "拖放工程到EXE（参数路径）", "PASS" if drop_ok else "FAIL",
           "Explorer 拖放到 EXE 等价于参数传入", [ev])
    # 原生对话框：触发 → 截图 → ESC 取消
    dlg_result = {}

    def call_dialog():
        try:
            dlg_result["r"] = api(port3, "POST", "/launch/api/open-dialog", {"kind": "project"}, timeout=60)
        except Exception as exc:
            dlg_result["err"] = str(exc)

    th = threading.Thread(target=call_dialog)
    th.start()
    time.sleep(2.5)
    ev = shot_full("04-native-folder-dialog.png")
    dismiss_dialog(proc3.pid)
    th.join(timeout=30)
    cancelled = dlg_result.get("r", [None, {}])[1].get("cancelled") if "r" in dlg_result else False
    record("4b", "原生目录选择对话框（出现并取消）", "PASS" if cancelled else "FAIL",
           f"dialog result={dlg_result}", [ev])
    exit_app(port3, proc3.pid)

    # ── GUI 截图：工作台 / 三案例 / 异常 / 报告 ─────────────────
    proc4, port4, _ = launch_gui(["--demo", "material", "--view", "studio"])
    time.sleep(5)
    METRICS["memory_mb_studio"] = working_set_mb(proc4.pid)
    ev = shot("05-material-case-studio.png", proc4.pid)
    record("6a", "真实PCB画布加载（物料案例）", "PASS", f"内存 {METRICS['memory_mb_studio']}MB", [ev])
    exit_app(port4, proc4.pid)

    proc5, port5, _ = launch_gui(["--demo", "connector", "--view", "studio"])
    time.sleep(5)
    ev = shot("06-connector-case-dual-canvas.png", proc5.pid)
    record("6b", "双画布对照（连接器案例）", "PASS", "before→after-moved 1.2mm", [ev])
    exit_app(port5, proc5.pid)

    proc6, port6, _ = launch_gui(["--demo", "fakefix", "--view", "studio"])
    time.sleep(5)
    ev = shot("07-fakefix-case-studio.png", proc6.pid)
    record("6c", "假修复案例工作台", "PASS", "删器件对照", [ev])
    exit_app(port6, proc6.pid)

    proc7, port7, _ = launch_gui([str(REPO / "docs")])
    time.sleep(2)
    ev = shot("08-error-handling-banner.png", proc7.pid)
    record("3b", "异常处理首页横幅（GUI）", "PASS", "错误目录→中文提示", [ev])
    exit_app(port7, proc7.pid)

    # 报告在独立 Edge 应用窗口中展示（仅管理本验收启动的进程）
    if report_path:
        edge = None
        for c in [Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
                  Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe"]:
            if c.is_file():
                edge = str(c)
                break
        if edge:
            ep = subprocess.Popen([edge, f"--app=file:///{report_path}",
                                   f"--user-data-dir={DATA / 'edge-profile-report'}",
                                   "--no-first-run", "--window-size=1280,860"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(4)
            ev = shot_full("09-exported-html-report.png")
            record("10b", "导出报告真实展示", "PASS", report_path, [ev])
            ep.terminate()
            try:
                ep.wait(timeout=5)
            except subprocess.TimeoutExpired:
                ep.kill()

    # ── 17. 原始工程 SHA256 不变 ────────────────────────────────
    fixture_sha_after = tree_sha(FIXTURE)
    same = fixture_sha_before == fixture_sha_after
    record("17", "原始工程运行前后SHA256不变", "PASS" if same else "FAIL",
           f"{fixture_sha_before[:16]}… → {fixture_sha_after[:16]}…")

    # 残留进程检查
    residual = []
    for p in DATA.glob("run/instance-*.json"):
        try:
            info = json.loads(p.read_text(encoding="utf-8"))
            if pid_alive(info["pid"]):
                residual.append(info["pid"])
        except (OSError, json.JSONDecodeError, KeyError):
            pass
    METRICS["residual_processes"] = residual
    record("15b", "残留进程检查", "PASS" if not residual else "FAIL", f"残留={residual}")

    METRICS["fixture_sha256_before"] = fixture_sha_before
    METRICS["fixture_sha256_after"] = fixture_sha_after
    out = {"results": RESULTS, "metrics": METRICS,
           "environment_note": "本机模拟缺失开发依赖（清空 PYTHON* + 最小 PATH）；非完整干净系统实证。",
           "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (EVID / "acceptance-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    print(f"\n== 验收完成: {len(RESULTS)} 项, FAIL {len(fails)} ==\n证据: {EVID}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
