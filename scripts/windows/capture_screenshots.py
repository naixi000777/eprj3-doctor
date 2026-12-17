# -*- coding: utf-8 -*-
"""用 Edge headless 采集 PRE-INTEGRATION 包真实运行截图（中文首页/演示画布/体检报告）。

先以 --no-window 启动打包产物 Studio 服务，经 API 打开演示案例与导出报告，
再用 msedge --headless=new --screenshot 渲染真实页面。输出 manifest.json。
运行：python scripts/windows/capture_screenshots.py
参数化：EPRJ3_WIN_PKG / EPRJ3_SHOT_OUT / EPRJ3_EDGE_EXE。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import http.client
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LAB = REPO.parent / "final-integration-lab"   # 整合实验目录（仓库相对推导，不随仓库分发）；显式 env 优先
PKG = Path(os.environ.get("EPRJ3_WIN_PKG")
           or (LAB / "build" / "windows" / "dist" / "EPRJ3-Doctor-Studio-Windows-x64-PRE-INTEGRATION"))
OUT = Path(os.environ.get("EPRJ3_SHOT_OUT") or (LAB / "evidence" / "screenshots"))
EXE = PKG / "EPRJ3 Doctor Studio.exe"


def edge_exe() -> str:
    if os.environ.get("EPRJ3_EDGE_EXE"):
        return os.environ["EPRJ3_EDGE_EXE"]
    for c in [Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
              Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe",
              Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Edge/Application/msedge.exe"]:
        if c.is_file():
            return str(c)
    raise FileNotFoundError("msedge.exe not found")


def api(port, method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
    try:
        payload = json.dumps(body).encode() if body is not None else None
        conn.request(method, path, body=payload, headers={"Content-Type": "application/json"})
        r = conn.getresponse()
        return r.status, json.loads(r.read().decode("utf-8"))
    finally:
        conn.close()


def wait_health(port, timeout=60):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        try:
            s, h = api(port, "GET", "/launch/api/health")
            if s == 200 and h.get("ok"):
                return h
        except OSError:
            pass
        time.sleep(0.2)
    raise TimeoutError("health not ready")


def shot(edge, url, out_png, profile, budget=12000):
    cmd = [edge, "--headless=new", "--disable-gpu", "--hide-scrollbars",
           "--no-first-run", "--no-default-browser-check",
           f"--user-data-dir={profile}", "--window-size=1600,1000",
           f"--virtual-time-budget={budget}", f"--screenshot={out_png}", url]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if not out_png.is_file() or out_png.stat().st_size < 2000:
        raise RuntimeError(f"screenshot failed: {out_png} rc={p.returncode} err={p.stderr[-400:]}")
    return out_png.stat().st_size


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # 隔离应用数据目录（报告/演示副本/Edge profile 全部落在 lab）
    appdata = OUT / "appdata"
    appdata.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "PIP_", "VIRTUAL_ENV"))}
    env["LOCALAPPDATA"] = str(appdata)
    env["PYTHONIOENCODING"] = "utf-8"
    edge = edge_exe()
    profile = OUT / "edge-profile"
    profile.mkdir(parents=True, exist_ok=True)

    proc = subprocess.Popen([str(EXE), "--no-window"], cwd=str(PKG), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    info = json.loads(proc.stdout.readline())
    port = info["port"]
    health = wait_health(port)
    version = health.get("version")
    build = health.get("build", {})
    base = f"http://127.0.0.1:{port}"
    manifest = {"stage": "PRE-INTEGRATION", "package": str(PKG), "version": version,
                "build_tag": build.get("build_tag"), "input_fingerprint": build.get("input_fingerprint"),
                "edge": edge, "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "shots": []}
    try:
        # 1) 中文首页
        u = base + "/"
        f = OUT / "preintegration-home.png"
        n = shot(edge, u, f, profile)
        manifest["shots"].append({"file": f.name, "url": u, "bytes": n,
                                  "content": "中文首页（首次体验三案例 / 打开工程 / 环境状态）"})
        # 2) 演示案例画布（连接器偏移 双画布对照）
        api(port, "POST", "/launch/api/demo/open", {"case": "connector", "view": "compare", "autorun": True})
        time.sleep(1.0)
        u = base + "/studio"
        f = OUT / "preintegration-demo-canvas.png"
        n = shot(edge, u, f, profile, budget=15000)
        manifest["shots"].append({"file": f.name, "url": u, "bytes": n,
                                  "content": "连接器偏移演示案例工作台（双画布对照 + 设计测试 FAIL 定位）"})
        # 3) 体检报告（普通工程 sch-pcb-mismatch 无规格导出 inspection）
        proj = REPO / "tests" / "fixtures" / "sch-pcb-mismatch" / "project"
        api(port, "POST", "/launch/api/open", {"path": str(proj)})
        s, exp = api(port, "POST", "/launch/api/report/export", {})
        rp = Path(exp["path"])
        u = rp.as_uri()
        f = OUT / "preintegration-inspection-report.png"
        n = shot(edge, u, f, profile, budget=10000)
        manifest["shots"].append({"file": f.name, "url": u, "bytes": n,
                                  "content": f"体检报告（inspection，findings={exp.get('overall_status')}，{rp.name}）",
                                  "report_path": str(rp)})
        manifest["report_export"] = {"kind": exp.get("kind"), "filename": exp.get("filename")}
    finally:
        try:
            api(port, "POST", "/launch/api/exit", {})
        except OSError:
            pass
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
