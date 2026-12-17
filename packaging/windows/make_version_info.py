# -*- coding: utf-8 -*-
"""Generate deterministic Windows PE version-resource sources into a build staging dir.

Both shipped EXEs share ProductName/CompanyName/ProductVersion, while their
FileDescription/InternalName/OriginalFilename identify the GUI host or CLI.
When BuildTag is the release-equivalent form (``x.y.z``, ``vx.y.z`` or
``release-x.y.z``) ProductVersion is the clean core version; other explicit
tags are recorded as SemVer build metadata (``<core>+<tag>``).
Requires PyInstaller's versioninfo classes (available in the pinned build venv).
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

WIN = Path(__file__).resolve().parent
REPO = WIN.parents[1]
INIT = REPO / "src" / "eprj3_doctor" / "__init__.py"
TAG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
COMPANY = "eprj3-doctor contributors"
PRODUCT = "EPRJ3 Doctor Studio"


def core_version() -> tuple[str, tuple[int, int, int, int]]:
    match = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', INIT.read_text(encoding="utf-8"), re.M)
    if not match:
        raise SystemExit(f"cannot read __version__ from {INIT}")
    raw = match.group(1).strip()
    nums = [int(x) for x in re.findall(r"\d+", raw)[:4]]
    if not nums:
        raise SystemExit(f"core version is not numeric: {raw!r}")
    nums += [0] * (4 - len(nums))
    return raw, (nums[0], nums[1], nums[2], nums[3])


def product_version_string(version: str, tag: str) -> str:
    """Keep a release build's ProductVersion clean; tag non-release builds."""
    if tag in (version, f"v{version}", f"release-{version}"):
        return version
    return f"{version}+{tag}"


def build_info(tag: str, *, version: str, nums: tuple[int, int, int, int], cli: bool) -> VSVersionInfo:
    # PyInstaller 只属于固定打包工具链；纯版本字符串/路径逻辑可在核心 CI 中无依赖测试。
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo,
        StringFileInfo,
        StringStruct,
        StringTable,
        VarFileInfo,
        VarStruct,
        VSVersionInfo,
    )

    tag = tag.strip()
    if not TAG_RE.fullmatch(tag):
        raise SystemExit("BuildTag contains unsupported characters for a version resource")
    description = "EPRJ3 Doctor CLI" if cli else "EPRJ3 Doctor Studio"
    internal = "eprj3-doctor" if cli else "EPRJ3 Doctor Studio"
    original = f"{internal}.exe"
    product_version = product_version_string(version, tag)
    file_version = ".".join(str(n) for n in nums)
    strings = [
        StringStruct("CompanyName", COMPANY),
        StringStruct("FileDescription", description),
        StringStruct("FileVersion", file_version),
        StringStruct("InternalName", internal),
        StringStruct("LegalCopyright", "Copyright (c) 2026 eprj3-doctor contributors"),
        StringStruct("OriginalFilename", original),
        StringStruct("ProductName", PRODUCT),
        StringStruct("ProductVersion", product_version),
    ]
    return VSVersionInfo(
        ffi=FixedFileInfo(
            filevers=nums,
            prodvers=nums,
            mask=0x3F,
            flags=0x0,
            OS=0x40004,
            fileType=0x1,
            subtype=0x0,
            date=(0, 0),
        ),
        kids=[
            StringFileInfo([StringTable("040904B0", strings)]),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-tag", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--version", default=None, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    version, nums = core_version()
    if args.version is not None:
        version = args.version.strip()
    tag = args.build_tag.strip()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, cli in (("version_gui.txt", False), ("version_cli.txt", True)):
        info = build_info(tag, version=version, nums=nums, cli=cli)
        target = out_dir / name
        target.write_text(str(info) + "\n", encoding="utf-8")
        print(
            f"[version-resource] {target.name}: "
            f"ProductVersion={product_version_string(version, tag)} FileVersion={nums}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
