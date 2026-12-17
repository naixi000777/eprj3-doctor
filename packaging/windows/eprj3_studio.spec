# -*- mode: python ; coding: utf-8 -*-
"""EPRJ3 Doctor Studio Windows onedir 发行构建（双 EXE 共享一个 COLLECT）。

EPRJ3 Doctor Studio.exe  GUI 启动器（首页 + WebView2/浏览器宿主 + RC3 Studio）
eprj3-doctor.exe         控制台 CLI（与 pip 安装命令一致，供高级用户/CI/MCP）
"""
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files

WIN = Path(SPECPATH).resolve()
REPO = WIN.parents[1]
SRC = REPO / "src"
LAUNCHER = WIN / "launcher"

# 核心包全部模块显式纳入（存在函数内延迟导入）
core_modules = ["eprj3_doctor." + p.stem for p in (SRC / "eprj3_doctor").glob("*.py") if p.stem != "__init__"]

datas = [
    (str(LAUNCHER / "static"), "launcher_static"),
    (str(SRC / "eprj3_doctor" / "studio_static"), "eprj3_doctor/studio_static"),
    # RC3 studio /api/review 默认快照相对路径（parents[2]）在冻结环境对应 _internal 根
    (str(REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"),
     "docs/rc3/evidence/material-snapshot"),
    (str(WIN / "_build_info.json"), "."),
]
binaries = []
hidden = list(core_modules) + [
    "launcher", "launcher.appinfo", "launcher.state", "launcher.demos",
    "launcher.server", "launcher.winhost", "launcher.main",
    "webview.platforms.edgechromium", "webview.platforms.winforms", "webview.platforms.mshtml",
]
for pkg in ("webview", "pythonnet", "clr_loader", "tkinterdnd2"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hidden += h

a = Analysis(
    [str(WIN / "entry_gui.py")],
    pathex=[str(SRC), str(WIN)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz_a = PYZ(a.pure)

exe_gui = EXE(
    pyz_a,
    a.scripts,
    [],
    exclude_binaries=True,
    name="EPRJ3 Doctor Studio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(WIN / "assets" / "app.ico"),
)

# 控制台 CLI：同一核心，不需要窗口宿主
b = Analysis(
    [str(WIN / "entry_cli.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[
        (str(SRC / "eprj3_doctor" / "studio_static"), "eprj3_doctor/studio_static"),
        (str(REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"),
         "docs/rc3/evidence/material-snapshot"),
        (str(WIN / "_build_info.json"), "."),
    ],
    hiddenimports=list(core_modules),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["webview", "pythonnet", "clr_loader", "tkinterdnd2", "tkinter", "PIL", "launcher"],
    noarchive=False,
)
pyz_b = PYZ(b.pure)

exe_cli = EXE(
    pyz_b,
    b.scripts,
    [],
    exclude_binaries=True,
    name="eprj3-doctor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    icon=str(WIN / "assets" / "app.ico"),
)

coll = COLLECT(
    exe_gui,
    a.binaries,
    a.datas,
    exe_cli,
    b.binaries,
    b.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="EPRJ3-Doctor-Studio-Windows-x64",
)
