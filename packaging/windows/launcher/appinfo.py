# -*- coding: utf-8 -*-
"""应用路径、构建信息、实例登记与环境探测（Windows 启动层）。

设计约束：
- 仅管理本应用创建的实例；不终止其他进程。
- 用户数据只写入 %LOCALAPPDATA%/EPRJ3DoctorStudio。
- 诊断信息脱敏：不包含完整用户工程路径与工程内容。
"""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import sys
import time
import uuid
from pathlib import Path

APP_NAME = "EPRJ3 Doctor Studio"
APP_SUBTITLE = "硬件工程体检与改版验收工作台"
APP_ID = "EPRJ3DoctorStudio"
BUILD_CHANNEL = "windows-x64-portable"

_THIS = Path(__file__).resolve()


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def repo_root() -> Path | None:
    """开发模式下的仓库根（packaging/windows/launcher/appinfo.py → 上 3 级）。"""
    if is_frozen():
        return None
    return _THIS.parents[3]


def app_root() -> Path:
    """发行包根目录（EXE 所在目录）；开发模式为仓库根。"""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return repo_root()


def resource_root() -> Path:
    """打包资源根（PyInstaller _internal）；开发模式为仓库根。"""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return repo_root()


def launcher_static_dir() -> Path:
    if is_frozen():
        return resource_root() / "launcher_static"
    return _THIS.parent / "static"


def samples_root() -> Path:
    return app_root() / "samples"


def sample_fixture(name: str) -> Path:
    """演示源 fixture（只读）。name: typec-breath-led | sch-pcb-mismatch。"""
    if is_frozen():
        return samples_root() / name
    root = repo_root() / "tests" / "fixtures"
    if name == "sch-pcb-mismatch":
        return root / name / "project"
    return root / name


def material_snapshot_path() -> Path:
    if is_frozen():
        return samples_root() / "material-snapshot" / "lcsc-resistors.json"
    return repo_root() / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    d = Path(base) / APP_ID
    d.mkdir(parents=True, exist_ok=True)
    return d


def reports_dir() -> Path:
    d = data_dir() / "reports"
    d.mkdir(parents=True, exist_ok=True)
    return d


def workspaces_dir() -> Path:
    d = data_dir() / "workspaces"
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_dir() -> Path:
    d = data_dir() / "run"
    d.mkdir(parents=True, exist_ok=True)
    return d


def edge_profile_dir() -> Path:
    d = data_dir() / "edge-profile"
    d.mkdir(parents=True, exist_ok=True)
    return d


def core_version() -> str:
    try:
        from eprj3_doctor import __version__
        return __version__
    except Exception:
        return "unknown"


def build_info() -> dict:
    """真实构建信息（build.ps1 生成 _build_info.json 并随包分发）。"""
    p = resource_root() / "_build_info.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "product": APP_NAME,
        "core_version": core_version(),
        "build_tag": "dev",
        "commit": "dev-worktree",
        "build_time": None,
        "channel": BUILD_CHANNEL,
        "python": sys.version.split()[0],
        "pyinstaller": None,
    }


def display_version() -> str:
    bi = build_info()
    tag = bi.get("build_tag") or "dev"
    return f"{bi.get('core_version', core_version())} · {tag}"


# ---------------------------------------------------------------------------
# 进程存活探测（仅用于清理本应用自己的实例登记，绝不终止他人进程）
# ---------------------------------------------------------------------------

def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)  # POSIX: 信号 0 仅探测
            return True
        except OSError:
            return False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    k32 = ctypes.windll.kernel32
    handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        if k32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return code.value == STILL_ACTIVE
        return True
    finally:
        k32.CloseHandle(handle)


def _instance_file(pid: int) -> Path:
    return run_dir() / f"instance-{pid}.json"


def register_instance(port: int, mode: str) -> dict:
    info = {
        "app": APP_ID,
        "pid": os.getpid(),
        "port": port,
        "mode": mode,
        "version": display_version(),
        "build_tag": build_info().get("build_tag"),
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "instance_id": uuid.uuid4().hex[:12],
        "url": f"http://127.0.0.1:{port}",
    }
    _instance_file(os.getpid()).write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def unregister_instance() -> None:
    try:
        _instance_file(os.getpid()).unlink(missing_ok=True)
    except OSError:
        pass


def list_instances() -> list[dict]:
    """列出本应用存活实例；顺带清理已退出实例的残留登记。"""
    out = []
    for p in run_dir().glob("instance-*.json"):
        try:
            info = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        pid = int(info.get("pid", 0))
        if pid_alive(pid):
            out.append(info)
        else:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass
    return sorted(out, key=lambda x: x.get("started_at", ""))


# ---------------------------------------------------------------------------
# 环境探测
# ---------------------------------------------------------------------------

def webview2_version() -> str | None:
    if os.name != "nt":
        return None
    import winreg
    key = r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, key) as k:
                pv, _ = winreg.QueryValueEx(k, "pv")
                if pv and pv != "0.0.0.0":
                    return str(pv)
        except OSError:
            continue
    return None


def edge_path() -> str | None:
    candidates = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    for c in candidates:
        if c.is_file():
            return str(c)
    return shutil.which("msedge")


def env_status() -> dict:
    """真实环境状态（首页展示用；不读取任何密钥内容，只报告是否配置）。"""
    bi = build_info()
    return {
        "app_version": display_version(),
        "build": bi,
        "mode": "frozen" if is_frozen() else "dev",
        "python_embedded": sys.version.split()[0],
        "webview2_runtime": webview2_version(),
        "edge_available": bool(edge_path()),
        "core_third_party_deps": "无（Python 标准库）",
        "ai_optional_configured": bool(os.environ.get("EPRJ3_AI_API_KEY")),
        "eda_companion": "未检测到（基础功能不需要 EDA 客户端）",
        "network_required": False,
        "data_dir": str(data_dir()),
        "reports_dir": str(reports_dir()),
    }


def diagnostics() -> dict:
    """可复制的脱敏诊断信息：不含完整工程路径/工程内容/密钥。"""
    env = env_status()
    env.pop("data_dir", None)
    env.pop("reports_dir", None)
    return {
        "app": APP_NAME,
        "version": display_version(),
        "environment": env,
        "instances_alive": len(list_instances()),
        "pid": os.getpid(),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "privacy": "工程路径与内容已脱敏；本信息仅包含版本与环境能力。",
    }
