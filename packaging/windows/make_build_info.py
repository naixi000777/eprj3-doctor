# -*- coding: utf-8 -*-
"""生成构建版本追溯信息（rc3-win3）：区分 RC3 基线与含未提交变更的实际构建输入指纹。

输出 _build_info.json（UTF-8 无 BOM），字段：
- base_commit / base_src_tree：正式 RC3 基线（tag rc3）。
- head_commit：当前 HEAD。
- working_tree_dirty / dirty_files：src 与启动层相对 HEAD 的未提交修改。
- input_fingerprint / input_files：实际构建输入（src + 启动层 + 打包脚本/资源/文档源）
  的内容指纹，排除生成物（_build_info.json、图标产物、dist/build/.venv/__pycache__）与运行目录。
正式发布前可凭 base_commit + input_fingerprint 用公开源码复建。
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

WIN = Path(__file__).resolve().parent
REPO = WIN.parents[1]


def git(*args) -> str:
    # 仅去尾部空白/换行，保留 porcelain 首行前导空格（rc3-win4 P2：
    # 原 .strip() 会破坏 " M path" 首行，导致 dirty_files 漏掉首个修改文件）。
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True,
                          text=True, encoding="utf-8").stdout.rstrip()


def input_files() -> list[Path]:
    files: set[Path] = set()
    # 核心 src（解析器/规则/断言/Studio/前端）
    for p in (REPO / "src" / "eprj3_doctor").rglob("*"):
        if p.is_file() and p.suffix in (".py", ".js", ".css", ".html", ".svg") and "__pycache__" not in p.parts:
            files.add(p)
    # 启动层
    for p in (WIN / "launcher").rglob("*"):
        if p.is_file() and p.suffix in (".py", ".js", ".css", ".html", ".svg") and "__pycache__" not in p.parts:
            files.add(p)
    # 打包脚本/资源/文档源（构建输入）
    for rel in ("eprj3_studio.spec", "entry_gui.py", "entry_cli.py", "build.ps1",
                "requirements-build.txt", "make_notices.py", "make_build_info.py",
                "assets/make_icon.py", "docs/SAMPLES_NOTICE.md"):
        p = WIN / rel
        if p.is_file():
            files.add(p)
    for p in (WIN / "docs").glob("*.txt"):
        files.add(p)
    return sorted(files, key=lambda x: str(x.relative_to(REPO)).replace("\\", "/"))


def fingerprint(files: list[Path]) -> str:
    h = hashlib.sha256()
    for p in files:
        rel = str(p.relative_to(REPO)).replace("\\", "/")
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def main() -> None:
    base_commit = git("rev-parse", "rc3^{commit}")
    base_src_tree = git("rev-parse", "rc3:src")
    head_commit = git("rev-parse", "HEAD")
    # 工作树修改状态（src + 启动层），排除生成物
    porcelain = git("status", "--porcelain", "--", "src", "packaging/windows")
    dirty_files = []
    import re
    for ln in porcelain.splitlines():
        if not ln.strip():
            continue
        m = re.match(r"^(..)\s+(.*)$", ln)
        if not m:
            continue
        status, path = m.group(1).strip(), m.group(2).strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ")[-1].strip('"')
        if any(seg in path for seg in ("__pycache__", ".venv", "/build/", "/dist/", "_build_info.json",
                                        "assets/app.ico", "assets/app.png", "static/logo.ico")):
            continue
        dirty_files.append({"status": status, "path": path})
    files = input_files()
    fp = fingerprint(files)
    core_ver = "unknown"
    sys.path.insert(0, str(REPO / "src"))
    try:
        from eprj3_doctor import __version__
        core_ver = __version__
    except Exception:
        pass
    pyi = "unknown"
    try:
        import PyInstaller
        pyi = PyInstaller.__version__
    except Exception:
        pass
    info = {
        "product": "EPRJ3 Doctor Studio",
        "core_version": core_ver,
        "build_tag": sys.argv[1] if len(sys.argv) > 1 else "dev",
        "channel": "windows-x64-portable",
        "base_commit": base_commit,
        "base_src_tree": base_src_tree,
        "head_commit": head_commit,
        "working_tree_dirty": bool(dirty_files),
        "dirty_files": dirty_files,
        "input_fingerprint": fp,
        "input_files": len(files),
        "build_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version.split()[0],
        "pyinstaller": pyi,
        "traceability_note": "base_* 为正式 RC3 基线；input_fingerprint 覆盖 src+启动层+打包输入的实际内容（含未提交变更），排除生成物与运行目录。",
    }
    out = WIN / "_build_info.json"
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[build-info] base={base_commit[:12]} base_src_tree={base_src_tree[:12]} head={head_commit[:12]}")
    print(f"[build-info] dirty={bool(dirty_files)} ({len(dirty_files)} files) input_fingerprint={fp[:16]}… inputs={len(files)}")


if __name__ == "__main__":
    main()