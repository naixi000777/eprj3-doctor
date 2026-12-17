#!/usr/bin/env python3
"""RC3 一键演示入口：从仓库内署名 MIT fixture 生成完整可复现演示（无需 EDA/模型 API/外部工程/开发机路径）。

默认样例输入：tests/fixtures/typec-breath-led（MIT, Jeason Liu / agent-eda-flow）。
输出到仓库外的新建唯一演示工作目录（或显式 --out 指定的全新/本项目生成目录）。
不覆盖/删除用户已有工程：非本项目 marker 的目录即使 --force 也拒绝；覆盖本项目已生成目录
须同时提供 --force 与 --confirm-scope <解析后的输出目录>。

生成：
- before / after-moved（J1 +X 平移，默认 1.2mm）/ after-deleted（删 R4）
- baseline.json（before 语义基线）
- design-tests.json（position_unchanged J1 容差 0.05mm + no_new_findings error，绑定基线）
- provenance.json（溯源）

用法：
  python scripts/rc3_demo_prepare.py                       # 一键生成到仓库外唯一目录
  python scripts/rc3_demo_prepare.py --out ../review-demo  # 指定独立输出目录
  python scripts/rc3_demo_prepare.py --studio              # 生成后自动启动 Studio（before vs after-moved）
  python scripts/rc3_demo_prepare.py --move-mm 2.0         # 自定义偏移
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPO / "tests" / "fixtures" / "typec-breath-led"
DEFAULT_OUT_ROOT = Path(tempfile.gettempdir()) / "eprj3-doctor-demos"
MIL_TO_MM = 0.0254
OUTPUT_MARKER = ".eprj3-doctor-demo-output.json"
MARKER_SCHEMA = "eprj3-doctor.generated-demo-output/v1"
MARKER_TOKEN = "EPRJ3_DOCTOR_GENERATED_DEMO_OUTPUT"


class OutputSafetyError(ValueError):
    """演示输出目录不安全：受保护路径、重解析点或缺少本项目 marker。"""


def _is_link_or_reparse(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _reject_reparse_chain(path: Path, label: str = "输出路径") -> None:
    if _is_link_or_reparse(path):
        raise OutputSafetyError(f"{label}是符号链接/重解析点，拒绝操作: {path}")
    for parent in path.parents:
        if _is_link_or_reparse(parent):
            raise OutputSafetyError(f"{label}包含符号链接/重解析点父目录，拒绝操作: {parent}")


def _validate_output_target(out: str | os.PathLike[str], *, repo: Path, source: Path | None) -> Path:
    raw = Path(os.path.abspath(os.path.expanduser(os.fspath(out))))
    _reject_reparse_chain(raw)
    target = raw.resolve(strict=False)
    if target.parent == target:
        raise OutputSafetyError(f"拒绝对盘根/文件系统根执行演示输出清理: {target}")
    protected = [repo.resolve()]
    if source is not None:
        protected.append(source.resolve())
    protected.append(Path.cwd().resolve())
    for root in protected:
        if target == root or root.is_relative_to(target):
            raise OutputSafetyError(f"拒绝仓库/源/工作目录及其祖先作为演示输出: {target}")
    # 不向仓库或样例源内部写演示输出（避免污染源码/递归复制），显式输出也一样。
    for root in (repo.resolve(), source.resolve() if source is not None else None):
        if root is not None and target.is_relative_to(root):
            raise OutputSafetyError(f"演示输出不得位于仓库或样例源目录内: {target}")
    return target


def _marker_payload(generator: str) -> dict[str, str]:
    return {
        "schema_version": MARKER_SCHEMA,
        "marker": MARKER_TOKEN,
        "generator": generator,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "notice": "Generated demo output. Overwrite only with --force --confirm-scope <exact path>.",
    }


def _read_generated_marker(target: Path) -> dict | None:
    marker = target / OUTPUT_MARKER
    if _is_link_or_reparse(marker) or not marker.is_file():
        return None
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if (
        isinstance(data, dict)
        and data.get("schema_version") == MARKER_SCHEMA
        and data.get("marker") == MARKER_TOKEN
    ):
        return data
    return None


def _ensure_no_reparse_tree(root: Path) -> None:
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        for name in [*dirnames, *filenames]:
            entry = Path(dirpath) / name
            if _is_link_or_reparse(entry):
                raise OutputSafetyError(f"待清理目录内含符号链接/重解析点，拒绝递归清理: {entry}")


def prepare_output_dir(
    out: str | os.PathLike[str] | None,
    *,
    repo: Path,
    source: Path | None = None,
    force: bool = False,
    confirm_scope: str | None = None,
    generator: str,
    default_root: Path = DEFAULT_OUT_ROOT,
) -> Path:
    """分配安全输出目录。

    - out 为空：在系统临时区的本项目目录下 mkdtemp 新建唯一目录；
    - out 为全新/空目录：直接使用并写入项目 marker；
    - out 非空：只有带本项目专用 marker 且 --force + --confirm-scope 精确匹配才清理重建；
    - 盘根、仓库/源/工作目录及祖先、符号链接/重解析点、未确认覆盖一律拒绝。
    """
    if out is None:
        if force or confirm_scope:
            raise OutputSafetyError("--force/--confirm-scope 仅用于覆盖显式 --out 指定的已生成目录")
        base_raw = Path(os.path.abspath(os.path.expanduser(os.fspath(default_root))))
        _reject_reparse_chain(base_raw, "默认输出根")
        base_raw.mkdir(parents=True, exist_ok=True)
        created = Path(tempfile.mkdtemp(prefix=f"{generator}-", dir=str(base_raw)))
        target = _validate_output_target(created, repo=repo, source=source)
        (target / OUTPUT_MARKER).write_text(
            json.dumps(_marker_payload(generator), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return target

    target = _validate_output_target(out, repo=repo, source=source)
    if force:
        if not confirm_scope:
            raise OutputSafetyError(
                "--force 必须同时提供 --confirm-scope <与 --out 一致的解析后绝对路径> 作二次确认"
            )
        confirm_raw = Path(os.path.abspath(os.path.expanduser(confirm_scope)))
        _reject_reparse_chain(confirm_raw, "确认路径")
        confirm_target = confirm_raw.resolve(strict=False)
        if os.path.normcase(str(confirm_target)) != os.path.normcase(str(target)):
            raise OutputSafetyError(f"--confirm-scope 与 --out 不一致: {confirm_target} != {target}")
    elif confirm_scope:
        raise OutputSafetyError("--confirm-scope 只与 --force 一起使用")

    if target.exists():
        if not target.is_dir():
            raise OutputSafetyError(f"输出路径已存在但不是目录: {target}")
        entries = list(target.iterdir())
        if entries:
            marker = _read_generated_marker(target)
            if marker is None:
                raise OutputSafetyError(
                    f"输出目录非空且不是本项目生成的演示目录（缺少有效 marker），拒绝清理: {target}"
                )
            if not force:
                raise OutputSafetyError(
                    f"输出目录已存在且为本项目生成目录；如确需重建请用 --force --confirm-scope {target}"
                )
            _ensure_no_reparse_tree(target)
            shutil.rmtree(target)
            target.mkdir(parents=False, exist_ok=False)
        # 已存在的真正空目录无需删除，直接作为安全新输出使用。
    else:
        # 再次确认新路径的最近存在祖先无链接；mkdir 只创建本次新目录。
        _reject_reparse_chain(target)
        target.mkdir(parents=True, exist_ok=False)
    (target / OUTPUT_MARKER).write_text(
        json.dumps(_marker_payload(generator), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return target


def _resolve_ids(source: Path) -> tuple[str, str]:
    from eprj3_doctor.project_parser import parse_eprj3_project
    ir = parse_eprj3_project(source).to_dict()
    comps = {c.get("designator"): c["id"] for c in ir["pcb"]["components"]}
    if "J1" not in comps or "R4" not in comps:
        raise SystemExit("样例工程缺少 J1 或 R4 器件")
    return comps["J1"], comps["R4"]


def _copy_tree(src: Path, dst: Path) -> None:
    shutil.copytree(src, dst)


def _move_component(epcb: Path, comp_id: str, dx_mm: float) -> dict:
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    info = {}
    for i, line in enumerate(lines):
        if '"type":"COMPONENT"' not in line or f'"id":"{comp_id}"' not in line:
            continue
        head, _, rest = line.partition("||")
        data_str, sep, tail = rest.rpartition("|")
        data = json.loads(data_str)
        old_x = data.get("x", 0)
        data["x"] = round(old_x + dx_mm / MIL_TO_MM, 6)
        lines[i] = head + "||" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + sep + tail
        info = {"line": i + 1, "old_x_mm": round(old_x * MIL_TO_MM, 6),
                "new_x_mm": round(data["x"] * MIL_TO_MM, 6), "displacement_mm": dx_mm}
        break
    epcb.write_text("".join(lines), encoding="utf-8")
    return info


def _delete_component(epcb: Path, comp_id: str) -> dict:
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    kept, removed = [], 0
    for line in lines:
        if '"type":"COMPONENT"' in line and f'"id":"{comp_id}"' in line:
            removed += 1
            continue
        kept.append(line)
    epcb.write_text("".join(kept), encoding="utf-8")
    return {"removed_records": removed}


def main() -> int:
    ap = argparse.ArgumentParser(description="RC3 一键演示入口（自包含，无需外部工程）")
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="样例工程（默认仓库内 MIT fixture）")
    ap.add_argument("--out", type=Path, default=None, help="独立演示工作目录（缺省在系统临时区新建唯一目录）")
    ap.add_argument("--move-mm", type=float, default=1.2)
    ap.add_argument("--force", action="store_true", help="覆盖本项目 marker 标记的已生成目录（须同时 --confirm-scope）")
    ap.add_argument("--confirm-scope", default=None, help="二次确认：必须等于 --out 解析后的精确路径")
    ap.add_argument("--studio", action="store_true", help="生成后自动启动 Studio（before vs after-moved）")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    source = args.source.resolve()
    if not source.is_dir():
        raise SystemExit(f"样例源不存在: {args.source}")
    try:
        out = prepare_output_dir(
            args.out,
            repo=REPO,
            source=source,
            force=args.force,
            confirm_scope=args.confirm_scope,
            generator="rc3-demo",
        )
    except OutputSafetyError as exc:
        raise SystemExit(str(exc)) from None
    j1_id, r4_id = _resolve_ids(source)
    before, moved, deleted = out / "before", out / "after-moved", out / "after-deleted"
    _copy_tree(source, before)
    _copy_tree(source, moved)
    _copy_tree(source, deleted)
    move_info = _move_component(moved / "pcb" / "PCB1.epcb2", j1_id, args.move_mm)
    del_info = _delete_component(deleted / "pcb" / "PCB1.epcb2", r4_id)

    # 自动生成 baseline.json + design-tests.json（一键，无需手动命令链）
    from eprj3_doctor.baseline import create_baseline
    bl = create_baseline(before)
    (out / "baseline.json").write_text(json.dumps(bl, ensure_ascii=False, indent=2), encoding="utf-8")
    spec = {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "J1 连接器位置保持不变", "assert": "position_unchanged",
         "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "无新增错误级问题", "assert": "no_new_findings", "severity": ["error"]},
    ], "baseline": {"file": "baseline.json", "sha256": bl["semantic_sha256"]}}
    (out / "design-tests.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    provenance = {
        "source": str(source),
        "source_url": "https://github.com/easyeda/agent-eda-flow",
        "license": "MIT (Jeason Liu / linxi27667)",
        "note": "默认从仓库内署名 MIT fixture 派生；副本位于仓库外独立工作目录，原始 fixture 只读",
        "experimental": "after-moved/after-deleted 为受控脚本构造的错误案例（实验性质）",
        "variants": {
            "before": str(before),
            "after-moved": {"path": str(moved), "J1": move_info, "move_mm": args.move_mm},
            "after-deleted": {"path": str(deleted), "R4": del_info},
        },
        "generated": ["baseline.json", "design-tests.json"],
        "next_commands": {
            "test_pass": f"eprj3-doctor test {before} --spec {out / 'design-tests.json'} --baseline {out / 'baseline.json'}",
            "test_fail": f"eprj3-doctor test {moved} --spec {out / 'design-tests.json'} --baseline {out / 'baseline.json'}",
            "studio": f"eprj3-doctor studio {before} --compare {moved} --spec {out / 'design-tests.json'} --baseline {out / 'baseline.json'}",
        },
    }
    (out / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(provenance, ensure_ascii=False, indent=2))
    if args.studio:
        cli = shutil.which("eprj3-doctor") or str(REPO / ".venv" / "Scripts" / "eprj3-doctor.exe")
        print(f"\n启动 Studio: http://127.0.0.1:{args.port}")
        subprocess.run([cli, "studio", str(before), "--compare", str(moved),
                        "--spec", str(out / "design-tests.json"), "--baseline", str(out / "baseline.json"),
                        "--port", str(args.port)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
