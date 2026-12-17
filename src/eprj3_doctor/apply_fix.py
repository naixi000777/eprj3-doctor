"""safe 修复动作执行器：直接修改 .eprj3 文本日志，强制备份或输出副本，可复现可回滚。

设计原则：
- 只执行 risk_level=safe 且参数齐全的动作；manual 一律拒绝（电气意图须人工决策）。
- 默认不碰原工程：--out-dir 输出副本，或 --in-place --backup 强制备份后就地修改。
- 坐标漂移防护：应用前校验对象当前坐标与建议 from 坐标一致（容差 0.001mm），否则跳过。
- 保持格式不变量：UTF-8（保留原 BOM 状态）、行尾、记录终止符 |；追加记录前先补齐末尾换行。
- 修改单位换算：PCB 坐标/线宽 mil = mm / 0.0254；原理图 ATTR 追加携带完整必填字段。
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from .log_parser import parse_log_text
from .project_parser import parse_eprj3_project

SUPPORTED_ACTIONS = ("move_silkscreen", "set_track_width", "assign_designator")

_EDA_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "eda" / "move-silkscreen-api.js"


class EdaClientInconclusive(RuntimeError):
    """客户端环境性失败（冷启动超时/打开失败）：非规则回归，核验记 INCONCLUSIVE。"""

_COORD_TOL_MM = 0.001
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_SAFE_DESIGNATOR_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,63}$")


def _mm_to_mil(mm: float) -> float:
    return round(mm / 0.0254, 4)


def _read_text(path: Path) -> tuple[str, bool]:
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    return raw.decode("utf-8-sig"), bom


def _write_text(path: Path, text: str, bom: bool) -> None:
    """同目录临时文件 + fsync + os.replace，避免半写入损坏工程记录。"""
    data = text.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    if _is_reparse_point(path):
        raise ValueError("目标文件已变为重解析点/符号链接，拒绝写入")
    try:
        mode: int | None = stat.S_IMODE(os.stat(path, follow_symlinks=False).st_mode)
    except OSError:
        mode = None
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(tmp_name, mode)
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _is_reparse_point(path: Path) -> bool:
    """符号链接或任意 Windows 重解析点（junction/mount point 等）。"""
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


def _safe_target_path(work_dir: Path, rel_file: Any) -> Path:
    """把 target.file 限制在 work_dir 内，拒绝绝对/../UNC/ADS/重解析点。"""
    if not isinstance(rel_file, str) or not rel_file.strip():
        raise ValueError("缺少 target.file")
    if any(ord(ch) < 32 or ch == "\x7f" for ch in rel_file):
        raise ValueError("target.file 含非法控制字符")
    win = PureWindowsPath(rel_file)
    posix = PurePosixPath(rel_file)
    if (
        rel_file.startswith(("/", "\\"))
        or win.is_absolute()
        or win.anchor
        or win.drive
        or posix.is_absolute()
    ):
        raise ValueError("target.file 必须为相对路径（拒绝绝对路径/盘符/UNC）")
    parts = rel_file.replace("\\", "/").split("/")
    for part in parts:
        if part in ("", ".", "..") or ":" in part:
            raise ValueError("target.file 含非法路径分量（拒绝 ../空分量/ADS）")
    root = work_dir.resolve(strict=True)
    current = root
    for part in parts:
        current = current / part
        if _is_reparse_point(current):
            raise ValueError("target.file 路径包含重解析点/符号链接，拒绝访问")
    try:
        candidate = current.resolve(strict=True)
    except FileNotFoundError as exc:
        raise ValueError(f"文件不存在: {rel_file}") from exc
    if not candidate.is_relative_to(root):
        raise ValueError("target.file 解析后越出工作目录")
    if not candidate.is_file():
        raise ValueError(f"文件不存在: {rel_file}")
    return candidate


def _require_id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _SAFE_ID_RE.fullmatch(value):
        raise ValueError(f"{label} 字符集非法或为空（仅允许安全 ASCII 标识符）")
    return value


def _require_designator(value: Any) -> str:
    # 位号同时作为 EDA JSON 的字符串值：先限制字符集，再由 json.dumps 编码。
    if not isinstance(value, str) or not _SAFE_DESIGNATOR_RE.fullmatch(value):
        raise ValueError("suggested_designator 字符集非法（拒绝引号/换行/控制字符/路径分隔符）")
    return value


def _finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} 必须为数值")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} 必须为有限数值")
    return result


def _active_atoms(text: str) -> list[Any]:
    return [atom for sec in parse_log_text(text) for atom in sec.atoms if not atom.deleted]


def _replace_payload(raw_line: str, data: dict[str, Any]) -> str:
    """保留记录头/行尾，仅用标准 JSON 序列化替换内层载荷。"""
    body = raw_line.rstrip("\r\n")
    ending = raw_line[len(body) :]
    suffix = ""
    if body.endswith("|"):
        body = body[:-1]
        suffix = "|"
    sep = body.find("||")
    if sep < 0:
        raise ValueError("EDA 记录缺少 || 分隔符")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return body[: sep + 2] + payload + suffix + ending


def _apply_move_silkscreen(file_path: Path, action: dict[str, Any]) -> str:
    params = action["params"]
    object_id = _require_id(params.get("object_id"), "object_id")
    text, bom = _read_text(file_path)
    lines = text.splitlines(keepends=True)
    matches = [a for a in _active_atoms(text) if a.type in ("STRING", "ATTR") and a.id == object_id]
    if not matches:
        raise ValueError(f"对象 {object_id} 不存在（可能已被修改）")
    if len(matches) != 1:
        raise ValueError(f"对象 {object_id} 记录不唯一")
    atom = matches[0]
    if not isinstance(atom.data, dict):
        raise ValueError("对象行缺少 JSON 载荷")
    cur_x_mil = _finite_number(atom.data.get("x"), "当前 x")
    cur_y_mil = _finite_number(atom.data.get("y"), "当前 y")
    cur_x_mm = cur_x_mil * 0.0254
    cur_y_mm = cur_y_mil * 0.0254
    from_x = _finite_number(params.get("from_x_mm"), "from_x_mm")
    from_y = _finite_number(params.get("from_y_mm"), "from_y_mm")
    to_x = _finite_number(params.get("to_x_mm"), "to_x_mm")
    to_y = _finite_number(params.get("to_y_mm"), "to_y_mm")
    if abs(cur_x_mm - from_x) > _COORD_TOL_MM or abs(cur_y_mm - from_y) > _COORD_TOL_MM:
        raise ValueError(f"坐标漂移：当前 ({cur_x_mm:.4f},{cur_y_mm:.4f})mm 与建议 from 不符")
    updated = dict(atom.data)
    updated["x"] = _mm_to_mil(to_x)
    updated["y"] = _mm_to_mil(to_y)
    idx = atom.winner.file_line - 1
    lines[idx] = _replace_payload(lines[idx], updated)
    _write_text(file_path, "".join(lines), bom)
    return f"x/y -> ({to_x}, {to_y})mm"


def _apply_set_track_width(file_path: Path, action: dict[str, Any]) -> str:
    params = action["params"]
    track_id = _require_id(params.get("track_id"), "track_id")
    width_mm = _finite_number(params.get("width_mm"), "width_mm")
    if width_mm <= 0:
        raise ValueError("width_mm 必须为正数")
    text, bom = _read_text(file_path)
    lines = text.splitlines(keepends=True)
    matches = [a for a in _active_atoms(text) if a.type in ("LINE", "ARC") and a.id == track_id]
    if not matches:
        raise ValueError(f"走线 {track_id} 不存在")
    if len(matches) != 1:
        raise ValueError(f"走线 {track_id} 记录不唯一")
    atom = matches[0]
    if not isinstance(atom.data, dict):
        raise ValueError("走线行缺少 JSON 载荷")
    _finite_number(atom.data.get("width"), "当前 width")
    updated = dict(atom.data)
    updated["width"] = _mm_to_mil(width_mm)
    idx = atom.winner.file_line - 1
    lines[idx] = _replace_payload(lines[idx], updated)
    _write_text(file_path, "".join(lines), bom)
    return f"width -> {width_mm}mm"


def _apply_assign_designator(file_path: Path, action: dict[str, Any]) -> str:
    params = action["params"]
    comp_id = _require_id(params.get("component_id"), "component_id")
    des = _require_designator(params.get("suggested_designator"))
    text, bom = _read_text(file_path)
    lines = text.splitlines(keepends=True)
    atoms = _active_atoms(text)
    if not any(a.type == "COMPONENT" and a.id == comp_id for a in atoms):
        raise ValueError(f"器件 {comp_id} 不存在")
    matches = [
        a
        for a in atoms
        if a.type == "ATTR"
        and isinstance(a.data, dict)
        and a.data.get("parentId") == comp_id
        and a.data.get("key") == "Designator"
    ]
    if len(matches) > 1:
        raise ValueError(f"器件 {comp_id} 存在多个 Designator ATTR，拒绝猜测")
    if matches:
        atom = matches[0]
        updated = dict(atom.data)
        updated["value"] = des
        idx = atom.winner.file_line - 1
        lines[idx] = _replace_payload(lines[idx], updated)
    else:
        # 追加完整必填字段的 SCH ATTR（ticket 取文件内最大值 +1）
        tickets = [int(t) for t in re.findall(r'"ticket":(\d+)', text)]
        ticket = max(tickets, default=0) + 1
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        payload = {
            "zIndex": 1,
            "parentId": comp_id,
            "key": "Designator",
            "value": des,
            "keyVisible": False,
            "valueVisible": True,
            "x": 0,
            "y": 0,
            "rotation": 0,
            "fillColor": "",
            "color": "",
            "fontFamily": "default",
            "fontSize": 45,
            "underline": False,
            "italic": False,
            "fontWeight": "normal",
            "align": "left",
        }
        used_ids = {a.id for sec in parse_log_text(text) for a in sec.atoms}
        base = f"doctor_des_{hashlib.sha256(comp_id.encode('utf-8')).hexdigest()[:16]}"
        new_id = base
        suffix = 2
        while new_id in used_ids:
            new_id = f"{base}_{suffix}"
            suffix += 1
        _require_id(new_id, "新 ATTR id")
        head = {"type": "ATTR", "ticket": ticket, "id": new_id}
        lines.append(
            json.dumps(head, ensure_ascii=False, separators=(",", ":"))
            + "||"
            + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            + "|\n"
        )
    _write_text(file_path, "".join(lines), bom)
    return f"Designator -> {des}"


_APPLIERS = {
    "move_silkscreen": _apply_move_silkscreen,
    "set_track_width": _apply_set_track_width,
    "assign_designator": _apply_assign_designator,
}


def _lceda_exe() -> str | None:
    return shutil.which("lceda-pro") or shutil.which("easyeda-pro")


def _apply_move_silkscreen_lceda(work_dir: Path, action: dict[str, Any], ir: dict[str, Any]) -> str:
    """正式写入后端：经嘉立创 EDA 官方对象 API 只改 x/y（非改文本），保存后读回验证。"""
    exe = _lceda_exe()
    if not exe:
        raise ValueError("lceda 后端需要本机嘉立创EDA专业版客户端（lceda-pro/easyeda-pro）")
    params = action["params"]
    silk = next((s for s in ir.get("pcb", {}).get("silkscreens", []) if s.get("id") == params["object_id"]), None)
    if silk is None:
        raise ValueError(f"丝印对象 {params['object_id']} 不存在")
    if abs(float(silk["x_mm"]) - float(params["from_x_mm"])) > _COORD_TOL_MM or abs(
        float(silk["y_mm"]) - float(params["from_y_mm"])
    ) > _COORD_TOL_MM:
        raise ValueError("坐标漂移：当前坐标与建议 from 不符")
    indexes = sorted(work_dir.glob("*.eprj3"))
    if not indexes:
        raise ValueError("工作副本缺少 .eprj3 索引")
    pcb_uuid = (ir.get("pcb", {}).get("documents") or [{}])[0].get("uuid")

    def cli(args: list[str], timeout: float) -> subprocess.CompletedProcess:
        return subprocess.run(
            [exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False
        )

    opened = cli(["open", "--path", str(indexes[0]), "--headless", "true"], 120)
    sid = None
    try:
        payload = json.loads(opened.stdout or "{}")
        if isinstance(payload, dict):
            sid = payload.get("session") or payload.get("sessionId") or payload.get("id")
            for wrapper in ("value", "data"):
                if not sid and isinstance(payload.get(wrapper), dict):
                    sid = payload[wrapper].get("session") or payload[wrapper].get("sessionId") or payload[wrapper].get("id")
    except ValueError:
        pass
    if not sid:
        raise EdaClientInconclusive(f"客户端打开失败：{(opened.stdout or opened.stderr)[:200]}")
    try:
        args = {
            "objectId": params["object_id"],
            "x": _mm_to_mil(float(params["to_x_mm"])),
            "y": _mm_to_mil(float(params["to_y_mm"])),
            "pcbUuid": pcb_uuid,
            "save": True,
        }
        res: Any = None
        for attempt in range(2):
            inv = cli(
                ["invoke", "--session", sid, "--code-file", str(_EDA_SCRIPT), "--args", json.dumps(args, ensure_ascii=False)],
                180,
            )
            res = json.loads(inv.stdout or "{}")
            if isinstance(res, dict) and "value" in res:
                res = res["value"]
            timed_out = isinstance(res, dict) and res.get("ok") is False and "TIMEOUT" in str(
                (res.get("error") or {}).get("code", "")
            )
            if timed_out and attempt == 0:
                # render 可能被占用：关闭重开一次再试
                cli(["session", "close", "--session", sid, "--destroy", "true"], 60)
                reopened = cli(["open", "--path", str(indexes[0]), "--headless", "true"], 120)
                payload2 = json.loads(reopened.stdout or "{}")
                sid = None
                if isinstance(payload2, dict):
                    sid = payload2.get("session") or payload2.get("sessionId") or payload2.get("id")
                    for wrapper in ("value", "data"):
                        if not sid and isinstance(payload2.get(wrapper), dict):
                            sid = payload2[wrapper].get("session") or payload2[wrapper].get("sessionId") or payload2[wrapper].get("id")
                if not sid:
                    raise EdaClientInconclusive(f"重试打开失败：{(reopened.stdout or reopened.stderr)[:200]}")
                continue
            break
        if isinstance(res, dict) and res.get("ok") is False and "TIMEOUT" in str((res.get("error") or {}).get("code", "")):
            raise EdaClientInconclusive(f"官方 API invoke 超时（重试后）：{str(res)[:200]}")
        if not isinstance(res, dict) or not res.get("onlyXYChanged"):
            raise ValueError(f"官方 API 读回校验失败（onlyXYChanged!=true）：{str(res)[:200]}")
    finally:
        cli(["session", "close", "--session", sid, "--destroy", "true"], 60)
    return f"官方对象 API 平移 -> ({params['to_x_mm']}, {params['to_y_mm']})mm，onlyXYChanged=true"


def apply_actions(
    project_dir: str | Path,
    actions: list[dict[str, Any]],
    *,
    out_dir: str | Path | None = None,
    in_place: bool = False,
    backup: bool = False,
    dry_run: bool = False,
    backend: str = "auto",
) -> dict[str, Any]:
    """执行 safe 动作；返回 {applied, skipped, work_dir, backup_dir, manifest_path}。

    - out_dir：复制工程到该目录后在副本上应用（原工程零接触）；
    - in_place+backup：先整树备份到 <工程名>.backup-<UTC时间戳> 再就地应用；
    - dry_run：只校验可行性，不写任何文件。
    - backend：auto=有客户端用 lceda 否则 text；lceda=官方对象 API（仅 move_silkscreen 已验证）；
      text=直接文本补丁（实验后端）。
    """
    src = Path(project_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"工程目录不存在: {src}")
    if backend not in ("auto", "lceda", "text"):
        raise ValueError(f"未知 backend: {backend}")
    if backend == "auto":
        backend = "lceda" if _lceda_exe() else "text"
    if backend == "lceda" and not _lceda_exe():
        raise ValueError("lceda 后端需要本机嘉立创EDA专业版客户端")
    if out_dir is None and not in_place:
        raise ValueError("必须指定 --out-dir 或 --in-place（配合 --backup）")
    if in_place and not backup and not dry_run:
        raise ValueError("--in-place 必须配合 --backup（强制备份可回滚）")

    # 受信动作只来自内置确定性规则/建议引擎，调用者提交的 risk_level/params/target
    # 全部视为不可信输入：按 action_id 重算并与原始源工程比对，必须逐字段一致。
    from .fix_contract import suggest_fixes
    from .rules import run_rules

    intaken_ir = parse_eprj3_project(src).to_dict()
    trusted_actions = {
        action["action_id"]: action
        for action in suggest_fixes(run_rules(intaken_ir), intaken_ir)
        if isinstance(action, dict) and isinstance(action.get("action_id"), str)
    }

    work_dir = src
    backup_dir: Path | None = None
    if not dry_run:
        if out_dir is not None:
            work_dir = Path(out_dir).resolve()
            if work_dir.exists():
                raise ValueError(f"输出目录已存在: {work_dir}")
            shutil.copytree(src, work_dir)
        elif in_place:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            backup_dir = src.parent / f"{src.name}.backup-{stamp}"
            shutil.copytree(src, backup_dir)

    applied: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for action in actions:
        if not isinstance(action, dict):
            skipped.append({"action_id": None, "reason": "动作必须是 JSON 对象，须人工决策"})
            continue
        aid = action.get("action_id")
        if not isinstance(aid, str):
            skipped.append({"action_id": None, "reason": "缺少可信 action_id，须人工决策"})
            continue
        target = action.get("target")
        submitted_file = target.get("file") if isinstance(target, dict) else None
        try:
            file_path = _safe_target_path(work_dir, submitted_file)
        except ValueError as exc:
            skipped.append({"action_id": aid, "reason": f"target.file 被拒绝: {exc}"})
            continue
        trusted = trusted_actions.get(aid)
        if trusted is None:
            skipped.append({"action_id": aid, "reason": "非内置 suggest_fixes 生成的可信动作，拒绝执行"})
            continue
        if trusted.get("risk_level") != "safe":
            skipped.append({"action_id": aid, "reason": "manual 或不支持的动作，须人工决策"})
            continue
        if action != trusted:
            skipped.append(
                {
                    "action_id": aid,
                    "reason": "动作与内置可信建议不一致（疑似参数漂移或伪造），拒绝执行",
                }
            )
            continue
        kind = trusted["action"]
        rel_file = trusted["target"]["file"]
        if kind not in SUPPORTED_ACTIONS:
            skipped.append({"action_id": aid, "reason": "manual 或不支持的动作，须人工决策"})
            continue
        if backend == "lceda" and kind != "move_silkscreen":
            skipped.append({"action_id": aid, "reason": "lceda 官方后端仅验证 move_silkscreen；其余动作用 --backend text"})
            continue
        if dry_run:
            applied.append({"action_id": aid, "action": kind, "file": rel_file, "detail": "dry-run 校验通过"})
            continue
        try:
            if backend == "lceda":
                detail = _apply_move_silkscreen_lceda(work_dir, trusted, intaken_ir)
            else:
                detail = _APPLIERS[kind](file_path, trusted)
        except ValueError as exc:
            skipped.append({"action_id": aid, "reason": str(exc)})
            continue
        applied.append({"action_id": aid, "action": kind, "file": rel_file, "detail": detail, "backend": backend})

    manifest = {
        "schema_version": "eprj3-doctor.apply-manifest/v1",
        "backend": backend,
        "source_project": str(src),
        "work_dir": str(work_dir),
        "backup_dir": str(backup_dir) if backup_dir else None,
        "applied": applied,
        "skipped": skipped,
        "actions_input": actions,
    }
    manifest_path: Path | None = None
    if not dry_run:
        manifest_path = (backup_dir or work_dir.parent) / f"{work_dir.name}.apply-manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "applied": applied,
        "skipped": skipped,
        "work_dir": str(work_dir),
        "backup_dir": str(backup_dir) if backup_dir else None,
        "manifest_path": str(manifest_path) if manifest_path else None,
    }
