# -*- mode: python ; coding: utf-8 -*-
"""EPRJ3 Doctor Studio Windows onedir 发行构建（双 EXE 共享一个 COLLECT）。

EPRJ3 Doctor Studio.exe  GUI 启动器（首页 + WebView2/浏览器宿主 + RC3 Studio）
eprj3-doctor.exe         控制台 CLI（与 pip 安装命令一致，供高级用户/CI/MCP）
"""
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files

WIN = Path(SPECPATH).resolve()
REPO = WIN.parents[1]
SRC = REPO / "src"
LAUNCHER = WIN / "launcher"


def _staged_file(env_name: str) -> Path | None:
    """Only accept generated build inputs physically inside EPRJ3_BUILD_STAGING.

    Path.is_relative_to gives a component boundary (a sibling such as
    ``stage-evil`` is not accepted), then resolve() catches symlink escapes.
    """
    raw = os.environ.get(env_name)
    if not raw:
        return None
    staging_raw = os.environ.get("EPRJ3_BUILD_STAGING")
    if not staging_raw:
        raise SystemExit(f"{env_name} requires EPRJ3_BUILD_STAGING containment root")
    staging_root = Path(staging_raw).resolve(strict=True)
    candidate = Path(raw)
    if mbi_reparse(candidate):
        raise SystemExit(f"{env_name} must not be a symlink/reparse point: {candidate}")
    resolved = candidate.resolve(strict=True)
    if not resolved.is_relative_to(staging_root):
        raise SystemExit(f"{env_name} escapes build staging root: {resolved} is not inside {staging_root}")
    if not resolved.is_file():
        raise SystemExit(f"{env_name} is not a staged regular file: {resolved}")
    return resolved


def mbi_reparse(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return True
    if getattr(st, "st_mode", 0) and os.path.islink(path):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & 0x400)


# All generated artifacts come from the external staging dir; never regenerate
# _build_info.json/icons/version files inside the checked-out source tree.
build_info_path = _staged_file("EPRJ3_BUILD_INFO")
if build_info_path is None:
    raise SystemExit("EPRJ3_BUILD_INFO is required; build through packaging/windows/build.ps1")
staged_icon = _staged_file("EPRJ3_BUILD_ICON")
icon_path = staged_icon if staged_icon is not None else (WIN / "assets" / "app.ico")
if not icon_path.is_file():
    raise SystemExit(f"product icon not found: {icon_path}")
gui_version_file = _staged_file("EPRJ3_GUI_VERSION_FILE")
cli_version_file = _staged_file("EPRJ3_CLI_VERSION_FILE")

# 核心包全部模块显式纳入（存在函数内延迟导入）
core_modules = ["eprj3_doctor." + p.stem for p in (SRC / "eprj3_doctor").glob("*.py") if p.stem != "__init__"]

datas = [
    (str(LAUNCHER / "static"), "launcher_static"),
    (str(SRC / "eprj3_doctor" / "studio_static"), "eprj3_doctor/studio_static"),
    (str(SRC / "eprj3_doctor" / "examples"), "eprj3_doctor/examples"),
    # RC3 studio /api/review 默认快照相对路径（parents[2]）在冻结环境对应 _internal 根
    (str(REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"),
     "docs/rc3/evidence/material-snapshot"),
    (str(build_info_path), "."),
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
    icon=str(icon_path),
    version=str(gui_version_file) if gui_version_file is not None else None,
)

# 控制台 CLI：同一核心，不需要窗口宿主
b = Analysis(
    [str(WIN / "entry_cli.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[
        (str(SRC / "eprj3_doctor" / "studio_static"), "eprj3_doctor/studio_static"),
        (str(SRC / "eprj3_doctor" / "examples"), "eprj3_doctor/examples"),
        (str(REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"),
         "docs/rc3/evidence/material-snapshot"),
        (str(build_info_path), "."),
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
    icon=str(icon_path),
    version=str(cli_version_file) if cli_version_file is not None else None,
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
