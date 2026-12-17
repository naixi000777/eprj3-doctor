#!/usr/bin/env python3
"""校验 wheel 内嵌 METADATA 的结构与稳定长描述。

只依赖 Python 标准库（zipfile / email），兼容 Python 3.10+。输入可以是一个或
多个 ``.whl`` 文件，也可以是直接包含 wheel 的目录。期望的 Name / Version 默认
从仓库 ``pyproject.toml`` 的 ``[project]`` 静态字段读取，也可用参数显式覆盖。

任何异常都会返回非零退出码：

* wheel 缺失、损坏，或没有唯一的顶层 ``*.dist-info/METADATA``；
* Name / Version / Summary / Requires-Python / License / Description-Content-Type
  缺失或与期望不符；
* ``Description`` 缺失、为空，或包含冻结的发布状态措辞。

用法::

    python scripts/verify_pypi_metadata.py dist-wheel
    python scripts/verify_pypi_metadata.py dist/eprj3_doctor-0.2.2-py3-none-any.whl
"""

from __future__ import annotations

import argparse
import email.policy
import re
import sys
import zipfile
from email.parser import BytesParser
from email.message import Message
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PYPROJECT = REPO_ROOT / "pyproject.toml"

# 冻结的发布状态措辞：wheel 长描述是稳定产品文档，不记录某个时刻的发布进度。
BANNED_PHRASES = (
    "尚未发布",
    "尚未打tag",
    "HEAD 仍为",
    "待上传",
    "唯一已发布仍是",
)

REQUIRED_HEADERS = (
    "Metadata-Version",
    "Name",
    "Version",
    "Summary",
    "Requires-Python",
    "Description-Content-Type",
)


def _read_static_project_value(pyproject: Path, key: str) -> str:
    """从 [project] 读取静态字符串；不依赖 Python 3.11 才有的 tomllib。"""
    try:
        text = Path(pyproject).read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"读取 {pyproject} 失败: {exc}") from exc
    project_lines: list[str] = []
    in_project = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_project = stripped == "[project]"
            continue
        if in_project:
            project_lines.append(line)
    section = "\n".join(project_lines)
    pattern = rf"""(?m)^[ \t]*{re.escape(key)}[ \t]*=[ \t]*(["'])(.*?)\1[ \t]*(?:#.*)?$"""
    match = re.search(pattern, section)
    if not match:
        raise ValueError(f"{pyproject} 的 [project].{key} 不是静态字符串")
    return match.group(2)


def _collect_wheels(raw_inputs: list[str]) -> list[Path]:
    wheels: list[Path] = []
    for raw in raw_inputs:
        path = Path(raw)
        if path.is_dir():
            found = sorted(p for p in path.iterdir() if p.is_file() and p.suffix.lower() == ".whl")
            if not found:
                raise ValueError(f"目录中没有 wheel: {path}")
            wheels.extend(found)
        elif path.is_file() and path.suffix.lower() == ".whl":
            wheels.append(path)
        elif path.exists():
            raise ValueError(f"不是 wheel 文件或目录: {path}")
        else:
            raise ValueError(f"输入路径不存在: {path}")
    if not wheels:
        raise ValueError("没有可校验的 wheel")
    return wheels


def _header(message: Message, name: str) -> str:
    value = message.get(name)
    return "" if value is None else str(value).strip()


def _description_text(message: Message) -> tuple[str, str | None]:
    """返回解码后的 Description 正文；失败时返回原因。"""
    if message.is_multipart():
        return "", "METADATA 不应当是 multipart 消息"
    try:
        payload = message.get_payload(decode=True)
    except Exception as exc:  # pragma: no cover - 防御异常 CTE
        return "", f"Description 传输编码解码失败: {exc}"
    if payload is None:
        payload = message.get_payload()
    if isinstance(payload, bytes):
        charset = message.get_content_charset() or "utf-8"
        try:
            return payload.decode(charset), None
        except (LookupError, UnicodeDecodeError) as exc:
            return "", f"Description 字符集解码失败: {exc}"
    if isinstance(payload, str):
        return payload, None
    return "", "Description 正文类型不可识别"


def _contains_banned(text: str) -> list[str]:
    """同时检查原文与去除空白后的文本，防止换行/折行拆开禁用措辞。"""
    compact = re.sub(r"\s+", "", text)
    found: list[str] = []
    for phrase in BANNED_PHRASES:
        compact_phrase = re.sub(r"\s+", "", phrase)
        if phrase in text or compact_phrase in compact:
            found.append(phrase)
    return found


def inspect_wheel(
    wheel: Path,
    *,
    expected_name: str,
    expected_version: str,
) -> tuple[list[str], dict[str, str]]:
    """校验单个 wheel，返回 (错误列表, 摘要信息)。"""
    errors: list[str] = []
    info: dict[str, str] = {"path": str(wheel)}
    try:
        archive = zipfile.ZipFile(wheel)
    except (OSError, zipfile.BadZipFile) as exc:
        return [f"wheel 打不开或 ZIP 损坏: {exc}"], info

    with archive:
        metadata_names = []
        for name in archive.namelist():
            parts = name.split("/")
            if len(parts) == 2 and parts[0].endswith(".dist-info") and parts[1] == "METADATA":
                metadata_names.append(name)
        if len(metadata_names) != 1:
            return [
                f"应恰有一个顶层 *.dist-info/METADATA，实际找到 {len(metadata_names)} 个: {metadata_names}"
            ], info
        try:
            raw = archive.read(metadata_names[0])
        except Exception as exc:
            return [f"读取 {metadata_names[0]} 失败: {exc}"], info

    try:
        message = BytesParser(policy=email.policy.default).parsebytes(raw)
    except Exception as exc:
        return [f"METADATA 解析失败: {exc}"], info
    if message.defects:
        errors.append(f"METADATA 头存在解析缺陷: {message.defects}")

    for name in REQUIRED_HEADERS:
        if not _header(message, name):
            errors.append(f"缺少必需 METADATA 头: {name}")

    metadata_version = _header(message, "Metadata-Version")
    name = _header(message, "Name")
    version = _header(message, "Version")
    summary = _header(message, "Summary")
    requires_python = _header(message, "Requires-Python")
    content_type = _header(message, "Description-Content-Type")
    license_value = _header(message, "License") or _header(message, "License-Expression")
    if not license_value:
        errors.append("缺少许可证元数据: License 或 License-Expression")
    elif "mit" not in license_value.lower():
        errors.append(f"许可证元数据不是 MIT: {license_value!r}")

    canonical = lambda value: re.sub(r"[-_.]+", "-", value).lower()  # noqa: E731
    if name and canonical(name) != canonical(expected_name):
        errors.append(f"Name 不符: 期望 {expected_name!r}，实际 {name!r}")
    if version and version != expected_version:
        errors.append(f"Version 不符: 期望 {expected_version!r}，实际 {version!r}")
    if content_type and not content_type.lower().startswith("text/markdown"):
        errors.append(f"Description-Content-Type 应为 text/markdown，实际 {content_type!r}")
    if requires_python and "3.10" not in requires_python:
        errors.append(f"Requires-Python 未声明 Python 3.10 下限: {requires_python!r}")

    description, description_error = _description_text(message)
    if description_error:
        errors.append(description_error)
    elif not description.strip():
        errors.append("Description 正文为空")

    header_text = "\n".join(f"{key}: {value}" for key, value in message.items())
    for label, text in (("METADATA 头", header_text), ("Description", description)):
        for phrase in _contains_banned(text):
            errors.append(f"{label} 含禁用发布状态措辞: {phrase!r}")

    info.update(
        {
            "metadata": metadata_names[0],
            "metadata_version": metadata_version,
            "name": name,
            "version": version,
            "summary": summary,
            "requires_python": requires_python,
            "license": license_value,
            "description_chars": str(len(description)),
        }
    )
    return errors, info


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 wheel 的 METADATA 与稳定长描述")
    parser.add_argument("wheels", nargs="+", help="wheel 文件，或直接包含 wheel 的目录")
    parser.add_argument("--expected-name", default=None, help="期望的项目名（默认取 pyproject.toml）")
    parser.add_argument("--expected-version", default=None, help="期望的版本（默认取 pyproject.toml）")
    parser.add_argument("--pyproject", type=Path, default=DEFAULT_PYPROJECT,
                        help="用于读取期望静态 Name/Version 的 pyproject.toml")
    args = parser.parse_args(argv)

    try:
        wheels = _collect_wheels(args.wheels)
        expected_name = args.expected_name or _read_static_project_value(args.pyproject, "name")
        expected_version = args.expected_version or _read_static_project_value(args.pyproject, "version")
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    failed = False
    for wheel in wheels:
        errors, info = inspect_wheel(
            wheel, expected_name=expected_name, expected_version=expected_version
        )
        if errors:
            failed = True
            print(f"[FAIL] {wheel}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(
                "[PASS] {path}: Name={name} Version={version} "
                "Requires-Python={requires_python} License={license} "
                "Description={description_chars} chars".format(**info)
            )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
