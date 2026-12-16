"""官方 format-skill validate-source.js 整文件格式校验封装。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class FileValidationResult:
    """单个源码文件的校验结果。"""

    file: str
    ok: bool
    exit_code: int
    error_count: int
    warning_count: int
    info_count: int
    by_code: dict[str, int] = field(default_factory=dict)
    docs: list[dict[str, Any]] = field(default_factory=list)
    problems: list[dict[str, Any]] = field(default_factory=list)
    raw_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "file": self.file,
            "ok": self.ok,
            "exit_code": self.exit_code,
            "summary": {
                "error": self.error_count,
                "warning": self.warning_count,
                "info": self.info_count,
                "by_code": self.by_code,
            },
            "docs": self.docs,
            "problems": self.problems,
            "raw_error": self.raw_error,
        }


def _search_validator_in_dir(directory: Path) -> Path | None:
    """在目录内查找 validate-source.js。

    兼容官方仓库的多种布局：脚本位于仓库根目录，或位于
    skill_zh-cn / skill_en 子目录（官方仓库改版后的当前布局）。
    """
    direct = directory / "validate-source.js"
    if direct.is_file():
        return direct
    for sub in ("skill_zh-cn", "skill_en"):
        cand = directory / sub / "validate-source.js"
        if cand.is_file():
            return cand
    matches = sorted(directory.rglob("validate-source.js"))
    return matches[0] if matches else None


def resolve_validate_source_js(explicit_path: str | Path | None = None) -> Path:
    """定位官方 format-skill 的 validate-source.js 脚本。

    显式路径 / 环境变量既可以指向脚本文件本身，也可以指向官方仓库目录
    （自动在根目录与 skill_zh-cn / skill_en 子目录内查找）。
    """
    candidates: list[Path] = []
    if explicit_path is not None:
        candidates.append(Path(explicit_path))

    env_path = os.environ.get("EPRJ3_VALIDATE_SOURCE_JS")
    if env_path:
        candidates.append(Path(env_path))

    repo_root = Path(__file__).resolve().parents[2]
    cwd = Path.cwd()
    candidates.extend(
        [
            repo_root / "tools" / "validate-source.js",
            repo_root.parent / "_ref_format_skill",
            repo_root.parent / "easyeda-format-skill",
            cwd / "tools" / "validate-source.js",
            cwd.parent / "_ref_format_skill",
            cwd.parent / "easyeda-format-skill",
        ]
    )

    for cand in candidates:
        if cand.is_file():
            return cand.resolve()
        if cand.is_dir():
            found = _search_validator_in_dir(cand)
            if found is not None:
                return found.resolve()

    raise FileNotFoundError(
        "未找到官方 validate-source.js，请通过 --validator-script 或环境变量 EPRJ3_VALIDATE_SOURCE_JS "
        "指定脚本路径或 easyeda-format-skill 仓库目录"
    )


def validate_source_file(
    file_path: str | Path,
    *,
    validator_script: str | Path | None = None,
    lenient: bool = False,
    no_schema: bool = False,
    quiet: bool = False,
    node_bin: str = "node",
    base_dir: Path | None = None,
) -> FileValidationResult:
    """调用 node validate-source.js --json 校验单个 .esch2/.epcb2/.epan2 文件。"""
    target = Path(file_path).resolve()
    display_path = str(target.relative_to(base_dir)) if base_dir else str(target)

    if not shutil.which(node_bin):
        raise RuntimeError(f"未找到 Node.js 可执行文件: {node_bin}")

    script = resolve_validate_source_js(validator_script)
    cmd = [node_bin, str(script), str(target), "--json"]
    if lenient:
        cmd.append("--lenient")
    if no_schema:
        cmd.append("--no-schema")
    if quiet:
        cmd.append("--quiet")

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    stdout = proc.stdout.strip()
    if not stdout:
        return FileValidationResult(
            file=display_path,
            ok=False,
            exit_code=proc.returncode,
            error_count=1,
            warning_count=0,
            info_count=0,
            raw_error=proc.stderr.strip() or "validate-source.js 未输出 JSON",
        )

    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as exc:
        return FileValidationResult(
            file=display_path,
            ok=False,
            exit_code=proc.returncode,
            error_count=1,
            warning_count=0,
            info_count=0,
            raw_error=f"validate-source.js JSON 解析失败: {exc.msg}",
        )

    summary = payload.get("summary") or {}
    error_count = int(summary.get("error", 0))
    warning_count = int(summary.get("warning", 0))
    info_count = int(summary.get("info", 0))
    by_code = dict(summary.get("byCode") or {})

    return FileValidationResult(
        file=display_path,
        ok=(proc.returncode == 0 and error_count == 0),
        exit_code=proc.returncode,
        error_count=error_count,
        warning_count=warning_count,
        info_count=info_count,
        by_code=by_code,
        docs=list(payload.get("docs") or []),
        problems=list(payload.get("problems") or []),
    )


def validate_project_sources(
    project_dir: str | Path,
    *,
    validator_script: str | Path | None = None,
    lenient: bool = False,
    no_schema: bool = False,
    quiet: bool = False,
) -> dict[str, Any]:
    """批量校验 .eprj3 工程内所有 .esch2 / .epcb2 / .epan2 源码文件。"""
    root = Path(project_dir).resolve()
    files: list[Path] = []
    for sub, ext in (("sch", "*.esch2"), ("pcb", "*.epcb2"), ("panel", "*.epan2")):
        sub_dir = root / sub
        if sub_dir.exists():
            files.extend(sorted(sub_dir.rglob(ext)))

    results = [
        validate_source_file(
            f,
            validator_script=validator_script,
            lenient=lenient,
            no_schema=no_schema,
            quiet=quiet,
            base_dir=root,
        )
        for f in files
    ]

    total_errors = sum(r.error_count for r in results)
    total_warnings = sum(r.warning_count for r in results)
    total_infos = sum(r.info_count for r in results)

    return {
        "ok": all(r.ok for r in results),
        "project_dir": str(root),
        "files_checked": len(results),
        "total_errors": total_errors,
        "total_warnings": total_warnings,
        "total_infos": total_infos,
        "files": [r.to_dict() for r in results],
    }
