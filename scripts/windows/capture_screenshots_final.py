# -*- coding: utf-8 -*-
"""统一候选包真实运行截图 → lab/evidence/screenshots-final/（供产品文档引用）。

四类：中文首页 / 演示双画布 / 信任未决提示（旧规格+v2基线采购锁定）/ 设计测试报告（含基线绑定段）。
Edge headless 渲染真实页面；先 --no-window 起候选包服务，经 API 装载状态。附 manifest.json。
运行：python scripts/windows/capture_screenshots_final.py
"""
from __future__ import annotations
import json, os, subprocess, sys, time, http.client
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LAB = REPO.parent / "final-integration-lab"   # 整合实验目录（仓库相对推导，不随仓库分发）；显式 env 优先
PKG = Path(os.environ.get("EPRJ3_WIN_PKG")
           or (LAB / "build" / "windows" / "dist-final" / "EPRJ3-Doctor-Studio-Windows-x64"))
OUT = Path(os.environ.get("EPRJ3_SHOT_OUT") or (LAB / "evidence" / "screenshots-final"))
FIX = Path(os.environ.get("EPRJ3_CAND_FIX")
           or (LAB / "test-results" / "windows" / "regression-candidate-evidence" / "fixtures"))
EXE = PKG / "EPRJ3 Doctor Studio.exe"
PROJ = REPO / "tests" / "fixtures" / "typec-breath-led"


def edge_exe():
    for c in [Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
              Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe"]:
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


def shot(edge, url, out_png, profile, budget=15000):
    cmd = [edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           "--no-default-browser-check", f"--user-data-dir={profile}", "--window-size=1600,1000",
           f"--virtual-time-budget={budget}", f"--screenshot={out_png}", url]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if not out_png.is_file() or out_png.stat().st_size < 2000:
        raise RuntimeError(f"screenshot failed {out_png} rc={p.returncode} {p.stderr[-300:]}")
    return out_png.stat().st_size


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    appdata = OUT / "appdata"; appdata.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "PIP_", "VIRTUAL_ENV"))}
    env["LOCALAPPDATA"] = str(appdata); env["PYTHONIOENCODING"] = "utf-8"
    edge = edge_exe(); profile = OUT / "edge-profile"; profile.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([str(EXE), "--no-window"], cwd=str(PKG), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    info = json.loads(proc.stdout.readline()); port = info["port"]
    health = wait_health(port); build = health.get("build", {})
    base = f"http://127.0.0.1:{port}"
    manifest = {"stage": "competition-candidate-1", "package": str(PKG), "version": health.get("version"),
                "build_tag": build.get("build_tag"), "input_fingerprint": build.get("input_fingerprint"),
                "edge": edge, "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "shots": []}
    try:
        f = OUT / "candidate-home.png"
        n = shot(edge, base + "/", f, profile)
        manifest["shots"].append({"file": f.name, "url": base + "/", "bytes": n, "content": "中文首页（统一候选徽标 competition-candidate-1）"})
        # 双画布
        api(port, "POST", "/launch/api/demo/open", {"case": "connector", "view": "compare", "autorun": True})
        time.sleep(1.0)
        f = OUT / "candidate-dual-canvas.png"
        n = shot(edge, base + "/studio", f, profile)
        manifest["shots"].append({"file": f.name, "url": base + "/studio", "bytes": n, "content": "连接器偏移演示双画布对照 + T001 FAIL 定位"})
        # 信任未决提示：旧规格（仅legacy锚）+ v2基线采购锁定 → 迁移未决横幅
        api(port, "POST", "/launch/api/open", {"path": str(PROJ), "spec": str(FIX / "old-spec.json"),
                                               "baseline": str(FIX / "baseline-v2.json")})
        api(port, "POST", "/launch/api/run", {})
        time.sleep(1.0)
        f = OUT / "candidate-trust-pending.png"
        n = shot(edge, base + "/studio", f, profile)
        manifest["shots"].append({"file": f.name, "url": base + "/studio", "bytes": n,
                                  "content": "信任未决提示：旧规格缺完整锚 → 迁移未决横幅（baseline_full_anchor_required）"})
        # 设计测试报告（正确full锚，含基线绑定段）
        s, exp = api(port, "POST", "/launch/api/report/export", {"spec": json.loads((FIX / "good-full-spec.json").read_text(encoding="utf-8"))})
        rp = Path(exp["path"])
        f = OUT / "candidate-design-report.png"
        n = shot(edge, rp.as_uri(), f, profile, budget=10000)
        manifest["shots"].append({"file": f.name, "url": rp.as_uri(), "bytes": n,
                                  "content": "设计测试验收报告（含基线绑定与信任状态段，full_sha256 可见）", "report_path": str(rp)})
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
