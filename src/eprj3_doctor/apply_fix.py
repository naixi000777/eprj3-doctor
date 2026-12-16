"""safe 修复动作执行器：直接修改 .eprj3 文本日志，强制备份或输出副本，可复现可回滚。

设计原则：
- 只执行 risk_level=safe 且参数齐全的动作；manual 一律拒绝（电气意图须人工决策）。
- 默认不碰原工程：--out-dir 输出副本，或 --in-place --backup 强制备份后就地修改。
- 坐标漂移防护：应用前校验对象当前坐标与建议 from 坐标一致（容差 0.001mm），否则跳过。
- 保持格式不变量：UTF-8（保留原 BOM 状态）、行尾、记录终止符 |；追加记录前先补齐末尾换行。
- 修改单位换算：PCB 坐标/线宽 mil = mm / 0.0254；原理图 ATTR 追加携带完整必填字段。
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .project_parser import parse_eprj3_project

SUPPORTED_ACTIONS = ("move_silkscreen", "set_track_width", "assign_designator")

_EDA_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "eda" / "move-silkscreen-api.js"


class EdaClientInconclusive(RuntimeError):
    """客户端环境性失败（冷启动超时/打开失败）：非规则回归，核验记 INCONCLUSIVE。"""

_XY_RE = re.compile(r'"x":(-?\d+(?:\.\d+)?),"y":(-?\d+(?:\.\d+)?)')
_WIDTH_RE = re.compile(r'"width":(-?\d+(?:\.\d+)?)')
_VALUE_RE = re.compile(r'"value":(null|"(?:[^"\\]|\\.)*")')
_COORD_TOL_MM = 0.001


def _mm_to_mil(mm: float) -> float:
    return round(mm / 0.0254, 4)


def _read_text(path: Path) -> tuple[str, bool]:
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    return raw.decode("utf-8-sig"), bom


def _write_text(path: Path, text: str, bom: bool) -> None:
    data = text.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)


def _find_line(lines: list[str], object_id: str) -> int | None:
    needle = f'"id":"{object_id}"'
    for idx, line in enumerate(lines):
        if needle in line:
            return idx
    return None


def _apply_move_silkscreen(file_path: Path, action: dict[str, Any]) -> str:
    params = action["params"]
    text, bom = _read_text(file_path)
    lines = text.splitlines(keepends=True)
    idx = _find_line(lines, str(params["object_id"]))
    if idx is None:
        raise ValueError(f"对象 {params['object_id']} 不存在（可能已被修改）")
    m = _XY_RE.search(lines[idx])
    if m is None:
        raise ValueError("对象行缺少 x/y 字段")
    cur_x_mm = float(m.group(1)) * 0.0254
    cur_y_mm = float(m.group(2)) * 0.0254
    if abs(cur_x_mm - float(params["from_x_mm"])) > _COORD_TOL_MM or abs(
        cur_y_mm - float(params["from_y_mm"])
    ) > _COORD_TOL_MM:
        raise ValueError(f"坐标漂移：当前 ({cur_x_mm:.4f},{cur_y_mm:.4f})mm 与建议 from 不符")
    new_xy = f'"x":{_mm_to_mil(float(params["to_x_mm"]))},"y":{_mm_to_mil(float(params["to_y_mm"]))}'
    lines[idx] = lines[idx][: m.start()] + new_xy + lines[idx][m.end() :]
    _write_text(file_path, "".join(lines), bom)
    return f"x/y -> ({params['to_x_mm']}, {params['to_y_mm']})mm"


def _apply_set_track_width(file_path: Path, action: dict[str, Any]) -> str:
    params = action["params"]
    text, bom = _read_text(file_path)
    lines = text.splitlines(keepends=True)
    idx = _find_line(lines, str(params["track_id"]))
    if idx is None:
        raise ValueError(f"走线 {params['track_id']} 不存在")
    m = _WIDTH_RE.search(lines[idx])
    if m is None:
        raise ValueError("走线行缺少 width 字段")
    width_mil = _mm_to_mil(float(params["width_mm"]))
    lines[idx] = lines[idx][: m.start()] + f'"width":{width_mil}' + lines[idx][m.end() :]
    _write_text(file_path, "".join(lines), bom)
    return f"width -> {params['width_mm']}mm"


def _apply_assign_designator(file_path: Path, action: dict[str, Any]) -> str:
    params = action["params"]
    comp_id = str(params["component_id"])
    des = str(params["suggested_designator"])
    text, bom = _read_text(file_path)
    lines = text.splitlines(keepends=True)
    target_idx: int | None = None
    for idx, line in enumerate(lines):
        if f'"parentId":"{comp_id}"' in line and '"key":"Designator"' in line:
            target_idx = idx
            break
    if target_idx is not None:
        m = _VALUE_RE.search(lines[target_idx])
        if m is None:
            raise ValueError("Designator ATTR 缺少 value 字段")
        lines[target_idx] = (
            lines[target_idx][: m.start()] + f'"value":"{des}"' + lines[target_idx][m.end() :]
        )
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
        head = {"type": "ATTR", "ticket": ticket, "id": f"doctor_des_{comp_id[:12]}"}
        lines.append(json.dumps(head, ensure_ascii=False) + "||" + json.dumps(payload, ensure_ascii=False) + "|\n")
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
    ir = parse_eprj3_project(work_dir).to_dict() if backend == "lceda" and not dry_run else None
    for action in actions:
        aid = action.get("action_id")
        kind = action.get("action")
        if action.get("risk_level") != "safe" or kind not in SUPPORTED_ACTIONS:
            skipped.append({"action_id": aid, "reason": "manual 或不支持的动作，须人工决策"})
            continue
        if backend == "lceda" and kind != "move_silkscreen":
            skipped.append({"action_id": aid, "reason": "lceda 官方后端仅验证 move_silkscreen；其余动作用 --backend text"})
            continue
        rel_file = (action.get("target") or {}).get("file")
        if not rel_file:
            skipped.append({"action_id": aid, "reason": "缺少 target.file"})
            continue
        file_path = work_dir / rel_file
        if not file_path.is_file():
            skipped.append({"action_id": aid, "reason": f"文件不存在: {rel_file}"})
            continue
        if dry_run:
            applied.append({"action_id": aid, "action": kind, "file": rel_file, "detail": "dry-run 校验通过"})
            continue
        try:
            if backend == "lceda":
                detail = _apply_move_silkscreen_lceda(work_dir, action, ir)
            else:
                detail = _APPLIERS[kind](file_path, action)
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
