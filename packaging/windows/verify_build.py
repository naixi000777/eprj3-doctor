# -*- coding: utf-8 -*-
"""独立核验 Windows 发行构建的输入清单、工具链与包内 SHA256（只读）。

Examples:
    python packaging/windows/verify_build.py --package-dir <unpacked-package> --source-root <repo>
    python packaging/windows/verify_build.py --build-info <_build_info.json> --source-root <repo>
    python packaging/windows/verify_build.py --package-dir <pkg> --zip <pkg.zip>

Exit 0 = all requested checks pass; 1 = mismatch/corruption; 2 = usage/I/O error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

WIN = Path(__file__).resolve().parent
if str(WIN) not in sys.path:
    sys.path.insert(0, str(WIN))
import make_build_info as mbi  # noqa: E402

SUMS_LINE = re.compile(r"^([0-9a-f]{64})  (.+)$")


def _safe_member(root: Path, rel: str) -> Path:
    posix = PurePosixPath(rel)
    if not rel or rel.startswith(("/", "\\")) or posix.is_absolute() or ".." in posix.parts or ":" in rel:
        raise ValueError(f"包清单路径非法: {rel!r}")
    candidate = root.joinpath(*posix.parts)
    return candidate


def verify_source(info: dict, source_root: Path) -> list[str]:
    errors: list[str] = []
    manifest = info.get("input_manifest")
    if not isinstance(manifest, list) or not manifest:
        return ["build info 缺少非空 input_manifest，无法独立核验输入"]
    try:
        files = mbi.input_files(source_root)
        actual = mbi.manifest_entries(files, source_root)
        actual_fp = mbi.fingerprint(files, source_root)
    except (OSError, ValueError) as exc:
        return [f"无法重算源码输入清单: {exc}"]
    want_by_path: dict[str, dict] = {}
    for item in manifest:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            errors.append("input_manifest 条目结构非法")
            continue
        path = item["path"]
        try:
            _safe_member(source_root.resolve(), path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if path in want_by_path:
            errors.append(f"input_manifest 路径重复: {path}")
        want_by_path[path] = item
    actual_by_path = {str(item["path"]): item for item in actual}
    for path in sorted(set(want_by_path) - set(actual_by_path)):
        errors.append(f"输入缺失: {path}")
    for path in sorted(set(actual_by_path) - set(want_by_path)):
        errors.append(f"出现未登记输入: {path}")
    for path in sorted(set(want_by_path) & set(actual_by_path)):
        want, got = want_by_path[path], actual_by_path[path]
        if want.get("sha256") != got["sha256"] or want.get("size") != got["size"]:
            errors.append(f"输入内容已变化: {path}")
    if info.get("input_files") != len(actual):
        errors.append(f"input_files 计数不符: 声明 {info.get('input_files')} != 实际 {len(actual)}")
    if info.get("input_fingerprint") != actual_fp:
        errors.append("input_fingerprint 与当前源码重算结果不一致")
    # 从逐文件 SHA256 独立重算整体指纹，不依赖 mbi.fingerprint 的结果。
    h = hashlib.sha256()
    for item in sorted(actual, key=lambda x: str(x["path"])):
        raw = _safe_member(source_root.resolve(), str(item["path"])).read_bytes()
        if hashlib.sha256(raw).hexdigest() != item["sha256"] or len(raw) != item["size"]:
            errors.append(f"manifest 条目哈希不一致: {item['path']}")
        h.update(str(item["path"]).encode("utf-8"))
        h.update(b"\0")
        h.update(raw)
        h.update(b"\0")
    if h.hexdigest() != info.get("input_fingerprint"):
        errors.append("input_fingerprint 与 input_manifest 重算结果不一致")
    lock = json.loads((WIN / "toolchain-lock.json").read_text(encoding="utf-8"))
    expected = {mbi_norm(k): v for k, v in lock["build_dependencies"].items()}
    tc = info.get("toolchain")
    if not isinstance(tc, dict):
        errors.append("build info 缺少 toolchain 锁定信息")
    else:
        got_expected = {mbi_norm(k): v for k, v in (tc.get("expected") or {}).items()}
        got_actual = {mbi_norm(k): v for k, v in (tc.get("actual") or {}).items()}
        if got_expected != expected:
            errors.append("toolchain.expected 与当前 toolchain-lock.json 不一致")
        if got_actual != expected:
            errors.append(f"构建实际工具版本未锁定匹配: {got_actual!r}")
        if tc.get("verified") is not True:
            errors.append("build info 标记工具链未通过校验")
        if info.get("python") != lock["python"]["version"]:
            errors.append(f"构建 Python {info.get('python')!r} 与锁定版本不一致")
        if info.get("pyinstaller") != expected["pyinstaller"]:
            errors.append(f"构建 PyInstaller {info.get('pyinstaller')!r} 与锁定版本不一致")
    return errors


def mbi_norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", str(name)).lower()


def verify_package(pkg_dir: Path) -> list[str]:
    errors: list[str] = []
    root = pkg_dir.resolve(strict=True)
    sums = root / "SHA256SUMS.txt"
    if not sums.is_file():
        return [f"缺少包校验清单: {sums}"]
    listed: dict[str, str] = {}
    for lineno, line in enumerate(sums.read_text(encoding="utf-8-sig").splitlines(), start=1):
        if not line.strip():
            continue
        match = SUMS_LINE.fullmatch(line)
        if not match:
            errors.append(f"SHA256SUMS 第 {lineno} 行格式非法")
            continue
        digest, rel = match.groups()
        try:
            target = _safe_member(root, rel).resolve(strict=True)
        except (ValueError, OSError) as exc:
            errors.append(f"SHA256SUMS 非法/缺失条目 {rel!r}: {exc}")
            continue
        if not target.is_relative_to(root) or mbi._is_reparse(root.joinpath(*PurePosixPath(rel).parts)):
            errors.append(f"SHA256SUMS 条目越界或为链接: {rel}")
            continue
        if rel in listed:
            errors.append(f"SHA256SUMS 重复条目: {rel}")
        listed[rel] = digest
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != digest:
            errors.append(f"包内文件哈希不符: {rel}")
    actual_files = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS.txt" and p.resolve().is_relative_to(root)
    }
    for missing in sorted(set(listed) - actual_files):
        errors.append(f"SHA256SUMS 登记的额外文件不存在: {missing}")
    for unlisted in sorted(actual_files - set(listed)):
        errors.append(f"包内存在未登记文件: {unlisted}")
    info_path = root / "_internal" / "_build_info.json"
    if not info_path.is_file():
        errors.append("包内缺少 _build_info.json（_internal/_build_info.json）")
    else:
        try:
            info = json.loads(info_path.read_text(encoding="utf-8-sig"))
            if not isinstance(info.get("input_manifest"), list) or not info.get("input_manifest"):
                errors.append("包内 _build_info.json 缺少 input_manifest")
        except (OSError, ValueError) as exc:
            errors.append(f"包内 _build_info.json 无法解析: {exc}")
    return errors


def verify_zip(zip_path: Path, pkg_dir: Path) -> list[str]:
    errors: list[str] = []
    zp = zip_path.resolve(strict=True)
    root = pkg_dir.resolve(strict=True)
    if zp.parent != root.parent:
        errors.append("ZIP 与 package 不在同一输出目录，无法按同包名核验")
    try:
        with zipfile.ZipFile(zp) as zf:
            for zi in zf.infolist():
                if zi.is_dir():
                    continue
                name = zi.filename
                parts = PurePosixPath(name).parts
                if not parts or len(parts) < 2 or ".." in parts or name.startswith("/") or ":" in name:
                    errors.append(f"ZIP 条目路径非法: {name!r}")
                    continue
                rel_inside = PurePosixPath(*parts[1:])
                target = _safe_member(root, rel_inside.as_posix())
                if parts[0] != root.name:
                    errors.append(f"ZIP 顶层目录与包名不一致: {name}")
                    continue
                if not target.is_file() or target.resolve().is_relative_to(root) is False:
                    errors.append(f"ZIP 条目不在当前包中: {name}")
                    continue
                if hashlib.sha256(zf.read(zi)).hexdigest() != hashlib.sha256(target.read_bytes()).hexdigest():
                    errors.append(f"ZIP 条目内容与包目录不一致: {name}")
    except (OSError, zipfile.BadZipFile) as exc:
        errors.append(f"ZIP 无法读取: {exc}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=mbi.REPO, help="源码仓库根（核验输入清单）")
    parser.add_argument("--build-info", type=Path, default=None, help="_build_info.json 路径（缺省取包内文件）")
    parser.add_argument("--package-dir", type=Path, default=None, help="解压后的发行包目录（核验 SHA256SUMS）")
    parser.add_argument("--zip", dest="zip_path", type=Path, default=None, help="发行 ZIP（与 package 同目录核验内容）")
    args = parser.parse_args(argv)
    if args.build_info is None and args.package_dir is None:
        parser.error("需提供 --build-info 和/或 --package-dir")
    errors: list[str] = []
    try:
        pkg_dir = args.package_dir.resolve(strict=True) if args.package_dir else None
        info_path = args.build_info
        if info_path is None and pkg_dir is not None:
            info_path = pkg_dir / "_internal" / "_build_info.json"
        if info_path is not None:
            info = json.loads(info_path.resolve(strict=True).read_text(encoding="utf-8-sig"))
            if not isinstance(info, dict):
                raise ValueError("_build_info.json 顶层不是对象")
            errors.extend(verify_source(info, args.source_root))
            print(f"[verify] source inputs checked: {info.get('input_files')} files fingerprint={info.get('input_fingerprint')}")
        if pkg_dir is not None:
            errors.extend(verify_package(pkg_dir))
            print(f"[verify] package SHA256SUMS checked: {pkg_dir}")
        if args.zip_path is not None:
            if pkg_dir is None:
                parser.error("--zip 需要同时提供 --package-dir")
            errors.extend(verify_zip(args.zip_path, pkg_dir))
            print(f"[verify] zip content checked: {args.zip_path}")
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"[verify] error: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("[verify] FAILED:", file=sys.stderr)
        for item in errors:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print("[verify] OK: build manifest, toolchain, package and requested archive are consistent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
