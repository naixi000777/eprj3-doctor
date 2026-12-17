#!/usr/bin/env python3
"""P0-1 打包回归：独立目录构建 wheel → 全新 venv 安装 → 仓库外启动 → HTTP/资源验证。

排除 editable / 历史构建缓存 / 源码路径 / PYTHONPATH 干扰。
步骤：复制源码到临时目录 → pip wheel 构建 → 全新 venv 安装 wheel →
确认导入路径在 site-packages 且 studio_static 资源齐全 → 仓库外启动 studio →
首页与 JS/CSS HTTP 200。浏览器验证由 rc3_package_browser.mjs 接力。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PORT = 8799
DEMO_BEFORE = Path(os.environ.get("EPRJ3_RC3_DEMO", "../rc3-demo")) / "before"


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="rc3-pkg-"))
    build_src = work / "src-copy"
    dist = work / "dist"
    venv = work / "venv"
    outside = work / "outside"  # 仓库外启动 cwd
    outside.mkdir()
    print(f"[work] {work}")

    # 1. 复制源码（仅构建所需，排除 .venv/.git/缓存）
    build_src.mkdir()
    shutil.copytree(REPO / "src", build_src / "src")
    for f in ("pyproject.toml", "README.md", "packaging/PYPI_README.md"):
        if (REPO / f).is_file():
            target = build_src / f
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / f, target)
    if (REPO / "LICENSE").is_file():
        shutil.copy(REPO / "LICENSE", build_src / "LICENSE")

    # 2. 全新 venv
    run([sys.executable, "-m", "venv", str(venv)])
    vpy = venv / "Scripts" / "python.exe"
    vcli = venv / "Scripts" / "eprj3-doctor.exe"

    # 3. 构建 wheel（标准 build isolation，自动提供 setuptools>=68 + wheel）
    r = run([str(vpy), "-m", "pip", "wheel", str(build_src), "--no-deps", "-w", str(dist)])
    if r.returncode != 0:
        print("WHEEL BUILD FAILED:\n", r.stdout[-2000:], r.stderr[-2000:]); return 1
    wheels = list(dist.glob("*.whl"))
    print("[wheel]", [w.name for w in wheels])

    # 4. 检查 wheel 内含 studio_static 资源
    import zipfile
    packaged = []
    with zipfile.ZipFile(wheels[0]) as z:
        packaged = [n for n in z.namelist() if "studio_static" in n]
    print("[packaged studio_static]", packaged)
    need = {"index.html", "app.js", "canvas.js", "style.css"}
    have = {Path(n).name for n in packaged}
    if not need <= have:
        print("FAIL: wheel 缺少前端资源", need - have); return 1

    # 5. 安装 wheel（非 editable）
    r = run([str(vpy), "-m", "pip", "install", str(wheels[0]), "--no-deps", "--force-reinstall"])
    if r.returncode != 0:
        print("INSTALL FAILED:\n", r.stderr[-2000:]); return 1

    # 6. 确认导入路径在 site-packages（非源码）
    r = run([str(vpy), "-c", "import eprj3_doctor, pathlib; p=pathlib.Path(eprj3_doctor.__file__); print(p); print('static_index', (p.parent/'studio_static'/'index.html').is_file())"])
    print("[import check]\n", r.stdout)
    if "site-packages" not in r.stdout:
        print("FAIL: 导入路径不在 site-packages"); return 1
    if "static_index True" not in r.stdout:
        print("FAIL: 安装后 studio_static/index.html 缺失"); return 1

    # 7. 仓库外启动 studio（清空 PYTHONPATH）
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    proc = subprocess.Popen([str(vcli), "studio", str(DEMO_BEFORE), "--port", str(PORT), "--no-browser"],
                            cwd=str(outside), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        ok = {}
        for path in ("/", "/static/app.js", "/static/canvas.js", "/static/style.css", "/api/health"):
            for _ in range(40):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=3) as resp:
                        ok[path] = resp.status
                    break
                except Exception:
                    time.sleep(0.3)
            else:
                ok[path] = "FAIL"
        print("[http]", json.dumps(ok))
        all200 = all(v == 200 for v in ok.values())
        # 首页含 app.js 引用
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=3) as resp:
            home = resp.read().decode("utf-8")
        home_ok = "app.js" in home and "EPRJ3 Doctor Studio" in home
        result = {"work": str(work), "wheel": wheels[0].name, "packaged": sorted(have),
                  "http": ok, "all_200": all200, "home_ok": home_ok, "port": PORT}
        (REPO / "docs" / "rc3" / "evidence" / "package-smoke.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("[result]", json.dumps(result, ensure_ascii=False))
        if not (all200 and home_ok):
            print("FAIL: HTTP/首页验证未通过"); return 1
        print("PASS: wheel 安装后前端资源齐全，HTTP 200。浏览器验证接力端口", PORT)
        # 保持服务运行供浏览器验证；写 pid 供后续清理
        (work / "studio.pid").write_text(str(proc.pid))
        print("[studio pid]", proc.pid, "保持运行供浏览器验证")
        return 0
    except Exception as exc:
        proc.kill()
        print("ERROR", exc); return 1


if __name__ == "__main__":
    raise SystemExit(main())
