# -*- coding: utf-8 -*-
"""生成构建版本追溯与可重建输入清单，不向源码树写任何生成物。

输出 _build_info.json（UTF-8 无 BOM）到 --out / EPRJ3_BUILD_INFO；缺省在系统
临时区的独立 build 目录，且拒绝写入源码仓库内。字段保留原有追溯信息，并新增
逐文件 input_manifest 与 toolchain，供 verify_build.py 独立核验。

- base_commit / base_src_tree：正式 RC3 基线（tag rc3）。
- head_commit：当前 HEAD；dirty_files：相对 HEAD 的未提交修改。
- input_fingerprint / input_manifest：实际构建输入内容与逐文件 SHA256。
- SOURCE_DATE_EPOCH 可固定 build_time，便于同输入重建字节稳定元数据。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import stat
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WIN = Path(__file__).resolve().parent
REPO = WIN.parents[1]
LOCK_PATH = WIN / "toolchain-lock.json"

# 打包脚本/资源/文档源（构建输入；输出与生成物不在其列）。
PACKAGING_INPUTS = (
    "eprj3_studio.spec",
    "entry_gui.py",
    "entry_cli.py",
    "build.ps1",
    "requirements-build.txt",
    "toolchain-lock.json",
    "check_toolchain.py",
    "make_notices.py",
    "make_build_info.py",
    "make_version_info.py",
    "verify_build.py",
    "assets/make_icon.py",
    "docs/SAMPLES_NOTICE.md",
)
_GENERATED_PARTS = frozenset({"__pycache__", ".venv", "build", "dist", ".git"})


def git(*args: str) -> str:
    # 仅去尾部空白/换行，保留 porcelain 首行前导空格。
    try:
        proc = subprocess.run(
            ["git", "-C", str(REPO), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError:
        return ""
    return (proc.stdout or "").rstrip()


def _is_reparse(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _reject_reparse_chain(path: Path, root: Path) -> None:
    try:
        cursor = path
        root_res = root.resolve(strict=True)
        while True:
            if _is_reparse(cursor):
                raise ValueError(f"输入/输出路径包含符号链接或重解析点: {cursor}")
            if cursor.resolve(strict=False) == root_res:
                return
            if cursor.parent == cursor:
                return
            cursor = cursor.parent
    except OSError as exc:
        raise ValueError(f"无法验证路径链: {path} ({exc})") from exc


def _safe_relative(path: Path, root: Path) -> str:
    """返回严格位于 root 内的 POSIX 相对路径；越界/同前缀兄弟/链接一律拒绝。"""
    root_res = root.resolve(strict=True)
    candidate = Path(path).absolute()
    _reject_reparse_chain(candidate, root_res)
    resolved = candidate.resolve(strict=True)
    if not resolved.is_relative_to(root_res):
        raise ValueError(f"路径越出根目录（拒绝同前缀兄弟/外部链接）: {path} -> {resolved}")
    rel = resolved.relative_to(root_res).as_posix()
    if rel in ("", ".") or rel.startswith("../"):
        raise ValueError(f"非法相对路径: {path}")
    return rel


def _regular_inside(path: Path, root: Path) -> bool:
    try:
        if _is_reparse(path):
            return False
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root.resolve(strict=True)):
            return False
        # 检查祖先目录（直到 root）无 symlink/junction。
        _reject_reparse_chain(path, root)
        return resolved.is_file()
    except (OSError, ValueError):
        return False


def input_files(root: Path | None = None) -> list[Path]:
    """枚举实际构建输入（确定性排序）；跳过链接越界与生成目录。"""
    base = (root or REPO).resolve()
    win = base / "packaging" / "windows"
    files: set[Path] = set()

    def add_tree(tree: Path, suffixes: tuple[str, ...]) -> None:
        if not tree.is_dir():
            return
        for p in tree.rglob("*"):
            if not p.is_file() or p.suffix not in suffixes:
                continue
            rel_parts = p.relative_to(base).parts if p.is_relative_to(base) else ()
            if any(part in _GENERATED_PARTS for part in rel_parts):
                continue
            if _regular_inside(p, base):
                files.add(p)

    # 核心 src（解析器/规则/断言/Studio/前端）
    add_tree(base / "src" / "eprj3_doctor", (".py", ".js", ".css", ".html", ".svg"))
    # 启动层
    add_tree(win / "launcher", (".py", ".js", ".css", ".html", ".svg"))
    # 打包脚本/资源/文档源（构建输入）
    for rel in PACKAGING_INPUTS:
        p = win / rel
        if p.is_file() and _regular_inside(p, base):
            files.add(p)
    docs_dir = win / "docs"
    if docs_dir.is_dir():
        for p in docs_dir.glob("*.txt"):
            if p.is_file() and _regular_inside(p, base):
                files.add(p)
    return sorted(files, key=lambda x: _safe_relative(x, base))


def manifest_entries(files: list[Path], root: Path | None = None) -> list[dict[str, object]]:
    """逐文件 {path,size,sha256}；路径/链接在此再次强制校验。"""
    base = (root or REPO).resolve()
    entries: list[dict[str, object]] = []
    for p in files:
        rel = _safe_relative(p, base)
        data = p.read_bytes()
        entries.append({"path": rel, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    entries.sort(key=lambda item: str(item["path"]))
    return entries


def fingerprint(files: list[Path], root: Path | None = None) -> str:
    """整体指纹：对每个相对路径（POSIX）与原始内容做域分隔 SHA256。

    算法保持与历史版本一致：rel UTF-8 + NUL + content + NUL，逐个输入更新。
    """
    base = (root or REPO).resolve()
    h = hashlib.sha256()
    for p in files:
        rel = _safe_relative(p, base)
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _toolchain_record() -> dict:
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    expected = lock["build_dependencies"]
    actual: dict[str, str] = {}
    for name in expected:
        try:
            actual[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual[name] = "missing"
    return {
        "lock_schema": lock.get("schema_version"),
        "expected": dict(expected),
        "actual": actual,
        "verified": all(actual.get(k) == v for k, v in expected.items()),
        "python_expected": lock["python"]["version"],
        "python_implementation": platform.python_implementation(),
        "architecture_bits": struct.calcsize("P") * 8,
    }


def _build_time() -> str:
    raw = os.environ.get("SOURCE_DATE_EPOCH")
    if raw is not None and raw.strip() != "":
        try:
            epoch = float(raw)
        except ValueError as exc:
            raise ValueError(f"SOURCE_DATE_EPOCH 非法: {raw!r}") from exc
        if epoch < 0:
            raise ValueError("SOURCE_DATE_EPOCH 必须为非负数")
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def build_info(build_tag: str = "dev", *, root: Path | None = None, output: Path | None = None) -> dict:
    base = (root or REPO).resolve()
    files = input_files(base)
    entries = manifest_entries(files, base)
    fp = fingerprint(files, base)
    # 再次核对 manifest 与整体指纹一一对应，防止枚举/读取间输入被替换。
    if len(entries) != len(files) or any(e["path"] != _safe_relative(p, base) for e, p in zip(entries, files)):
        raise ValueError("输入清单在读取期间发生变化，请重试干净构建")
    base_commit = git("rev-parse", "rc3^{commit}")
    base_src_tree = git("rev-parse", "rc3:src")
    head_commit = git("rev-parse", "HEAD")
    porcelain = git("status", "--porcelain", "--", "src", "packaging/windows")
    dirty_files = []
    for ln in porcelain.splitlines():
        if not ln.strip():
            continue
        m = re.match(r"^(..)\s+(.*)$", ln)
        if not m:
            continue
        status, path = m.group(1).strip(), m.group(2).strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ")[-1].strip('"')
        if any(seg in path for seg in (
            "__pycache__", ".venv", "/build/", "/dist/", "_build_info.json",
            "assets/app.ico", "assets/app.png", "static/logo.ico",
        )):
            continue
        dirty_files.append({"status": status, "path": path})
    core_ver = "unknown"
    src_dir = str(base / "src")
    sys.path.insert(0, src_dir)
    try:
        from eprj3_doctor import __version__
        core_ver = __version__
    except Exception:
        pass
    finally:
        if sys.path and sys.path[0] == src_dir:
            sys.path.pop(0)
    toolchain = _toolchain_record()
    info = {
        "product": "EPRJ3 Doctor Studio",
        "core_version": core_ver,
        "build_tag": build_tag,
        "channel": "windows-x64-portable",
        "base_commit": base_commit,
        "base_src_tree": base_src_tree,
        "head_commit": head_commit,
        "working_tree_dirty": bool(dirty_files),
        "dirty_files": dirty_files,
        "input_fingerprint": fp,
        "input_fingerprint_algorithm": "sha256(rel-posix-utf8 + NUL + content + NUL, ordered by path)",
        "input_files": len(files),
        "input_manifest": entries,
        "build_time": _build_time(),
        "python": sys.version.split()[0],
        "python_implementation": platform.python_implementation(),
        "pyinstaller": toolchain["actual"].get("pyinstaller", "missing"),
        "toolchain": toolchain,
        "traceability_note": (
            "base_* 为正式 RC3 基线；input_fingerprint/input_manifest 覆盖 src+启动层+打包输入的实际内容"
            "（含未提交变更），排除生成物、构建 staging 与运行目录。verify_build.py 可独立重算核验。"
        ),
    }
    return info


def _default_output() -> Path:
    env = os.environ.get("EPRJ3_BUILD_INFO")
    if env:
        return Path(env)
    return Path(tempfile.gettempdir()) / "eprj3-doctor-build" / "_build_info.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_tag", nargs="?", default="dev")
    parser.add_argument("--out", "--output", dest="out", default=None, help="构建信息输出文件（源码仓库外）")
    args = parser.parse_args(argv)
    out = Path(args.out) if args.out else _default_output()
    out_abs = out.expanduser().absolute()
    repo_res = REPO.resolve()
    try:
        out_res = out_abs.resolve(strict=False)
        if out_res.is_relative_to(repo_res):
            raise ValueError(f"构建信息输出不得位于源码仓库内: {out_res}")
        info = build_info(args.build_tag, output=out_res)
        out_res.parent.mkdir(parents=True, exist_ok=True)
        # 目标已存在时拒绝链接/重解析点，正常文件原子替换。
        if out_res.exists() and _is_reparse(out_res):
            raise ValueError(f"构建信息输出目标是符号链接/重解析点: {out_res}")
        tmp = out_res.with_name(f".{out_res.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, out_res)
    except (OSError, ValueError) as exc:
        print(f"[build-info] error: {exc}", file=sys.stderr)
        return 1
    print(
        f"[build-info] base={info['base_commit'][:12]} base_src_tree={info['base_src_tree'][:12]} "
        f"head={info['head_commit'][:12]}"
    )
    print(
        f"[build-info] dirty={info['working_tree_dirty']} ({len(info['dirty_files'])} files) "
        f"input_fingerprint={info['input_fingerprint'][:16]}... inputs={info['input_files']} -> {out_res}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
