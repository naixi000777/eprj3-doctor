"""RC3 声明式硬件设计测试框架：规格校验 + 确定性断言引擎 + 聚合门禁。

核心理念：把硬件设计要求写成可版本管理的声明式测试，由确定性算法对真实工程 IR
执行验收。模型输出不参与 PASS/FAIL 判定；本模块不调用任何 AI，不执行任意用户代码
（无 eval/exec），声明式断言只能映射到内置受支持操作。

状态语义：
- PASS         具备充分证据且满足约束
- FAIL         已确认违反约束
- INCONCLUSIVE 缺失数据 / 身份不确定 / 覆盖不足（不得当作通过）
- ERROR        工具或测试规格执行错误
- SKIP         显式跳过的可选测试（必须注明原因）

聚合优先级：FAIL > ERROR > INCONCLUSIVE > PASS；INCONCLUSIVE/ERROR 绝不掩盖 FAIL。
退出码：0=PASS，1=FAIL（strict 下 INCONCLUSIVE/ERROR 亦为 1），2=规格/用法错误，
3=无 FAIL 但存在 INCONCLUSIVE/ERROR（CI 门禁可单独拦截）。
"""

from __future__ import annotations

import math
import re
import json
from collections import Counter
from pathlib import Path
from typing import Any

from .baseline import (build_semantic_snapshot, semantic_sha256, full_semantic_sha256,
                         verify_baseline_integrity)
from .coverage import build_coverage
from .fix_contract import finding_fid, finding_match_key, baseline_fid_match_keys
from .rules import run_rules
from .rules_config import load_rules_config

SPEC_SCHEMA = "1.0"


def resolve_spec_resources(spec: dict[str, Any], base_dir: str | Path | None) -> dict[str, Any]:
    """统一资源解析契约（CLI/MCP/Studio/HTML 共享）：规格内相对资源路径以 base_dir 解析。

    解析 tests[].material_snapshot 与 baseline.file 的相对路径为绝对路径（可迁移）。
    base_dir 通常为规格文件所在目录；MCP 内联规格须显式提供 resource_root。
    不修改原始 spec（返回副本）。绝对路径保持不变。
    """
    if not base_dir:
        return spec
    base = Path(base_dir).resolve()
    out = json.loads(json.dumps(spec))  # 深拷贝
    bl = out.get("baseline")
    if isinstance(bl, dict) and bl.get("file") and not Path(bl["file"]).is_absolute():
        bl["file"] = str((base / bl["file"]).resolve())
    tests = out.get("tests")
    for t in tests if isinstance(tests, list) else []:
        if not isinstance(t, dict):
            continue
        ms = t.get("material_snapshot")
        if isinstance(ms, str) and ms and not Path(ms).is_absolute():
            t["material_snapshot"] = str((base / ms).resolve())
    return out


def _reject_json_constant(token: str) -> None:
    """JSON 标准不包含 NaN/Infinity；规格中一律拒绝，避免非有限值进入判定。"""
    raise ValueError(f"规格 JSON 不允许非有限常量 {token}（请改用有限数值或字符串）")


def loads_spec_json(text: str) -> Any:
    """严格解析规格 JSON：拒绝裸 NaN/Infinity/-Infinity，坏格式抛出干净的 ValueError。"""
    try:
        return json.loads(text, parse_constant=_reject_json_constant)
    except json.JSONDecodeError as exc:
        raise ValueError(f"规格不是合法 JSON: {exc.msg}（第 {exc.lineno} 行第 {exc.colno} 列）") from exc


def load_spec_file(path: str | Path) -> Any:
    """从 UTF-8 文件加载规格；所有 CLI/MCP/Studio 规格入口应复用本函数。"""
    return loads_spec_json(Path(path).read_text(encoding="utf-8"))


# 受支持断言 → 必需目标/参数说明（用于规格校验与文档）。
SUPPORTED_ASSERTIONS: dict[str, dict[str, Any]] = {
    "component_exists": {"target": True},
    "component_count": {"target": False},
    "component_value_equals": {"target": True},
    "sch_pcb_value_consistent": {"target": True},
    "procurement_identity_consistent": {"target": True},
    "procurement_spec_matches_design": {"target": True},
    "pin_net_consistency": {"target": True},
    "component_unchanged": {"target": True},
    "footprint_unchanged": {"target": True},
    "position_unchanged": {"target": True},
    "board_outline_unchanged": {"target": False},
    "preserve_pad_net": {"target": True},
    "no_unexpected_deletions": {"target": False},
    "no_new_findings": {"target": False},
    # M4 硬件专业约束
    "pad_distance_max": {"target": False},
    "track_width_min": {"target": False},
    "via_count_change": {"target": False},
    "net_track_length_max": {"target": False},
}

# 需要基线（before 语义）才能判定的断言。
_NEEDS_BASELINE = {
    "component_unchanged", "footprint_unchanged", "position_unchanged",
    "board_outline_unchanged", "no_unexpected_deletions", "no_new_findings",
    "via_count_change",
}

GEOM_TOL_MM = 0.001
ANGLE_TOL_DEG = 0.001


# ---------------------------------------------------------------------------
# 规格校验
# ---------------------------------------------------------------------------

_COMMON_FIELDS = {"id", "name", "assert", "skip", "skip_reason"}
_SEVERITIES = ("error", "warning", "info")
_VALUE_SCOPES = ("pcb", "schematic", "both")
_CONTEXT_CATEGORIES = ("resistance", "capacitance", "inductance")
_DELETION_SCOPES = ("components", "pads", "tracks", "all")
_IDENTITY_MODES = ("object_id", "semantic")
_COMPONENT_FIELDS = (
    "model", "footprint", "value", "position", "angle", "layer",
    "manufacturer_part", "supplier_part",
)
_ASSERTION_OPTIONS: dict[str, set[str]] = {
    "component_exists": set(),
    "component_count": {"count", "min", "max"},
    "component_value_equals": {"expected_value", "scope", "field", "context_category", "rel_tol"},
    "sch_pcb_value_consistent": set(),
    "procurement_identity_consistent": set(),
    "procurement_spec_matches_design": {"material_snapshot", "expected_snapshot_sha256", "rel_tol"},
    "pin_net_consistency": set(),
    "component_unchanged": {"fields"},
    "footprint_unchanged": set(),
    "position_unchanged": {"tolerance_mm", "check_angle", "angle_tolerance_deg", "check_layer"},
    "board_outline_unchanged": {"tolerance_mm"},
    "preserve_pad_net": {"expected_net"},
    "no_unexpected_deletions": {"allow_deletions", "identity_mode", "scope"},
    "no_new_findings": {"severity", "rule_ids"},
    "pad_distance_max": {"from", "to", "max_mm"},
    "track_width_min": {"net", "min_mm"},
    "via_count_change": {"max_increase"},
    "net_track_length_max": {"net", "max_mm"},
}
# (允许的 target 键, 必填的 target 键, target 是否必需)；None 表示该断言不接受 target。
_TARGET_SPECS: dict[str, tuple[set[str], set[str], bool] | None] = {
    "component_exists": ({"designator", "board"}, {"designator"}, True),
    "component_count": ({"prefix", "board"}, set(), False),
    "component_value_equals": ({"designator", "board"}, {"designator"}, True),
    "sch_pcb_value_consistent": ({"designator", "board"}, {"designator"}, True),
    "procurement_identity_consistent": ({"designator", "board"}, {"designator"}, True),
    "procurement_spec_matches_design": ({"designator", "board"}, {"designator"}, True),
    "pin_net_consistency": ({"designator", "board"}, {"designator"}, True),
    "component_unchanged": ({"designator", "board"}, {"designator"}, True),
    "footprint_unchanged": ({"designator", "board"}, {"designator"}, True),
    "position_unchanged": ({"designator", "board"}, {"designator"}, True),
    "board_outline_unchanged": ({"board"}, set(), False),
    "preserve_pad_net": ({"designator", "pad", "board"}, {"designator", "pad"}, True),
    "no_unexpected_deletions": None,
    "no_new_findings": None,
    "pad_distance_max": None,
    "track_width_min": ({"net"}, set(), False),
    "via_count_change": None,
    "net_track_length_max": ({"net"}, set(), False),
}


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except (OverflowError, TypeError, ValueError):
        return False


def _nonnegative_finite(value: Any) -> bool:
    return _finite_number(value) and value >= 0


def _nonnegative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _relative_tolerance(value: Any) -> bool:
    return _finite_number(value) and 0 <= value <= 1


def _pad_id(value: Any) -> bool:
    return _nonempty_str(value) or _nonnegative_int(value)


def _normalize_string_filter(value: Any, *, allowed: tuple[str, ...] | None = None,
                             reject_surrounding_ws: bool = False) -> list[str] | None:
    """把 string|string[] 归一为 list；空、错型、非法枚举一律返回 None（不得按字符拆 set）。"""
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, list):
        values = value
    else:
        return None
    if not values:
        return None
    out: list[str] = []
    for item in values:
        if not _nonempty_str(item):
            return None
        if reject_surrounding_ws and item != item.strip():
            return None
        if allowed is not None and item not in allowed:
            return None
        out.append(item)
    return out


def _validate_target(prefix: str, target: Any, allowed: set[str], required: set[str],
                     errors: list[str]) -> None:
    if not isinstance(target, dict):
        errors.append(f"{prefix}.target 必须是对象")
        return
    for key in target:
        if key not in allowed:
            errors.append(f"{prefix}.target.{key} 未知字段（允许: {sorted(allowed)}）")
    for key in sorted(required):
        value = target.get(key)
        ok = _pad_id(value) if key == "pad" else _nonempty_str(value)
        if not ok:
            errors.append(f"{prefix}.target.{key} 必须指定{'' if key == 'pad' else '非空字符串'}")
    for key, value in target.items():
        if key not in allowed or key in required:
            continue
        ok = _pad_id(value) if key == "pad" else _nonempty_str(value)
        if not ok:
            errors.append(f"{prefix}.target.{key} 类型非法（需要非空字符串{'' if key != 'pad' else '或非负整数'}）")


def validate_spec(spec: Any) -> tuple[bool, list[str]]:
    """校验测试规格格式与语义约束，返回 (ok, errors)。不执行任何断言。"""
    errors: list[str] = []
    if not isinstance(spec, dict):
        return False, ["规格必须是 JSON 对象"]
    for key in spec:
        if key not in {"schema_version", "project", "strict", "baseline", "tests"}:
            errors.append(f"未知顶层字段: {key}")
    if spec.get("schema_version") != SPEC_SCHEMA:
        errors.append(f"schema_version 必须为 '{SPEC_SCHEMA}'")
    project = spec.get("project")
    if project is not None and not isinstance(project, str):
        errors.append("project 必须是字符串或 null")
    if "strict" in spec and not isinstance(spec["strict"], bool):
        errors.append("strict 必须是布尔值")
    tests = spec.get("tests")
    if not isinstance(tests, list):
        errors.append("tests 必须是数组")
        return False, errors
    if not tests:
        errors.append("空测试集不得返回虚假成功（tests 为空）")
    baseline = spec.get("baseline")
    if baseline is not None:
        if not isinstance(baseline, dict):
            errors.append("baseline 必须是对象 {file, sha256}")
        else:
            for key in baseline:
                if key not in {"file", "sha256", "full_sha256"}:
                    errors.append(f"baseline.{key} 未知字段")
            if not isinstance(baseline.get("file"), str) or not baseline.get("file"):
                errors.append("baseline.file 必须是非空字符串")
            sha = baseline.get("sha256")
            if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
                errors.append("baseline.sha256 必须是 64 位十六进制语义哈希")
            full_sha = baseline.get("full_sha256")
            if full_sha is not None and (not isinstance(full_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", full_sha)):
                errors.append("baseline.full_sha256 必须是 64 位十六进制完整语义哈希")
    seen_ids: set[str] = set()
    for i, t in enumerate(tests):
        prefix = f"tests[{i}]"
        if not isinstance(t, dict):
            errors.append(f"{prefix} 必须是对象")
            continue
        tid = t.get("id")
        if not isinstance(tid, str) or not tid.strip():
            errors.append(f"{prefix}.id 必须是非空字符串")
        elif tid in seen_ids:
            errors.append(f"{prefix}.id 重复: {tid}")
        else:
            seen_ids.add(tid)
        if "name" in t and not _nonempty_str(t["name"]):
            errors.append(f"{prefix}.name 必须是非空字符串")
        if "skip" in t and not isinstance(t["skip"], bool):
            errors.append(f"{prefix}.skip 必须是布尔值 true/false")
        if "skip_reason" in t and not _nonempty_str(t["skip_reason"]):
            errors.append(f"{prefix}.skip_reason 必须是非空字符串")
        if t.get("skip") is True and not _nonempty_str(t.get("skip_reason")):
            errors.append(f"{prefix}.skip=true 时必须提供非空 skip_reason")
        assertion = t.get("assert")
        if assertion not in SUPPORTED_ASSERTIONS:
            errors.append(f"{prefix}.assert 不受支持: {assertion!r}（受支持: {sorted(SUPPORTED_ASSERTIONS)}）")
            continue
        target_spec = _TARGET_SPECS.get(assertion)
        allowed_fields = _COMMON_FIELDS | _ASSERTION_OPTIONS[assertion]
        if target_spec is not None:
            allowed_fields = allowed_fields | {"target"}
        for key in t:
            if key not in allowed_fields:
                errors.append(f"{prefix}.{key} 未知字段（{assertion} 不允许）")
        if target_spec is None:
            if "target" in t:
                errors.append(f"{prefix}.target 未知字段（{assertion} 不接受 target）")
        else:
            allowed_target, required_target, target_required = target_spec
            if "target" in t or target_required:
                if "target" not in t:
                    errors.append(f"{prefix}.target 必须指定（{assertion}）")
                else:
                    _validate_target(prefix, t.get("target"), allowed_target, required_target, errors)

        if assertion == "component_count":
            if not any(k in t for k in ("count", "min", "max")):
                errors.append(f"{prefix} 需要 count/min/max 至少一个")
            for key in ("count", "min", "max"):
                if key in t and not _nonnegative_int(t[key]):
                    errors.append(f"{prefix}.{key} 必须是非负整数")
            if "count" in t and any(k in t for k in ("min", "max")):
                errors.append(f"{prefix}.count 与 min/max 互斥，不能同时指定")
            if all(_nonnegative_int(t.get(k)) for k in ("min", "max")) and t["min"] > t["max"]:
                errors.append(f"{prefix}.min 不得大于 max")
        if assertion == "component_value_equals":
            if "expected_value" not in t:
                errors.append(f"{prefix}.expected_value 必须指定")
            else:
                expected_value = t["expected_value"]
                if not (_nonempty_str(expected_value) or _finite_number(expected_value)):
                    errors.append(f"{prefix}.expected_value 必须是非空字符串或有限数值")
            if "scope" in t and t["scope"] not in _VALUE_SCOPES:
                errors.append(f"{prefix}.scope 必须是 pcb/schematic/both")
            if "field" in t and not _nonempty_str(t["field"]):
                errors.append(f"{prefix}.field 必须是非空字符串")
            if "context_category" in t and t["context_category"] not in _CONTEXT_CATEGORIES:
                errors.append(f"{prefix}.context_category 必须是 resistance/capacitance/inductance")
            if "rel_tol" in t and not _relative_tolerance(t["rel_tol"]):
                errors.append(f"{prefix}.rel_tol 必须是 [0,1] 内有限数值")
        if assertion == "procurement_spec_matches_design":
            if "material_snapshot" in t and not _nonempty_str(t["material_snapshot"]):
                errors.append(f"{prefix}.material_snapshot 必须是非空字符串")
            if "expected_snapshot_sha256" in t:
                sha = t.get("expected_snapshot_sha256")
                if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
                    errors.append(f"{prefix}.expected_snapshot_sha256 必须是 64 位小写十六进制字符串")
            if "rel_tol" in t and not _relative_tolerance(t["rel_tol"]):
                errors.append(f"{prefix}.rel_tol 必须是 [0,1] 内有限数值")
        if assertion == "component_unchanged":
            fields = t.get("fields")
            if "fields" in t:
                if not isinstance(fields, list) or not fields:
                    errors.append(f"{prefix}.fields 必须是非空字符串数组")
                else:
                    for field in fields:
                        if not isinstance(field, str) or field not in _COMPONENT_FIELDS:
                            errors.append(f"{prefix}.fields 含非法字段 {field!r}（允许: {list(_COMPONENT_FIELDS)}）")
                    if all(isinstance(field, str) for field in fields) and len(set(fields)) != len(fields):
                        errors.append(f"{prefix}.fields 不得重复")
        if assertion == "position_unchanged":
            for key in ("tolerance_mm", "angle_tolerance_deg"):
                if key in t and not _nonnegative_finite(t[key]):
                    errors.append(f"{prefix}.{key} 必须是非负有限数值")
            for key in ("check_angle", "check_layer"):
                if key in t and not isinstance(t[key], bool):
                    errors.append(f"{prefix}.{key} 必须是布尔值")
        if assertion == "board_outline_unchanged":
            if "tolerance_mm" in t and not _nonnegative_finite(t["tolerance_mm"]):
                errors.append(f"{prefix}.tolerance_mm 必须是非负有限数值")
        if assertion == "preserve_pad_net":
            if "expected_net" in t and not _nonempty_str(t["expected_net"]):
                errors.append(f"{prefix}.expected_net 必须是非空字符串")
        if assertion == "no_unexpected_deletions":
            if "scope" in t and t["scope"] not in _DELETION_SCOPES:
                errors.append(f"{prefix}.scope 必须是 components/pads/tracks/all")
            if "identity_mode" in t and t["identity_mode"] not in _IDENTITY_MODES:
                errors.append(f"{prefix}.identity_mode 必须是 object_id/semantic")
            if "allow_deletions" in t:
                allow = t["allow_deletions"]
                if not isinstance(allow, list):
                    errors.append(f"{prefix}.allow_deletions 必须是对象数组")
                else:
                    for idx, item in enumerate(allow):
                        ap = f"{prefix}.allow_deletions[{idx}]"
                        if not isinstance(item, dict):
                            errors.append(f"{ap} 必须是对象")
                            continue
                        for key in item:
                            if key not in {"designator", "object_id"}:
                                errors.append(f"{ap}.{key} 未知字段（允许: designator/object_id）")
                        if not any(_nonempty_str(item.get(k)) for k in ("designator", "object_id")):
                            errors.append(f"{ap} 至少需要非空 designator 或 object_id")
                        for key in ("designator", "object_id"):
                            if key in item and not _nonempty_str(item[key]):
                                errors.append(f"{ap}.{key} 必须是非空字符串")
        if assertion == "no_new_findings":
            if "severity" in t and _normalize_string_filter(t["severity"], allowed=_SEVERITIES) is None:
                errors.append(f"{prefix}.severity 必须是 {list(_SEVERITIES)} 中的字符串或非空字符串数组")
            if "rule_ids" in t and _normalize_string_filter(t["rule_ids"], reject_surrounding_ws=True) is None:
                errors.append(f"{prefix}.rule_ids 必须是非空字符串或非空字符串数组")
        if assertion == "pad_distance_max":
            for side in ("from", "to"):
                ep = t.get(side)
                if not isinstance(ep, dict):
                    errors.append(f"{prefix}.{side} 必须是对象，含 designator 与 pad")
                    continue
                for key in ep:
                    if key not in {"designator", "pad", "board"}:
                        errors.append(f"{prefix}.{side}.{key} 未知字段（允许: designator/pad/board）")
                if not _nonempty_str(ep.get("designator")):
                    errors.append(f"{prefix}.{side}.designator 必须是非空字符串")
                if not _pad_id(ep.get("pad")):
                    errors.append(f"{prefix}.{side}.pad 必须是非空字符串或非负整数")
                if "board" in ep and not _nonempty_str(ep["board"]):
                    errors.append(f"{prefix}.{side}.board 必须是非空字符串")
            if "max_mm" not in t or not _nonnegative_finite(t.get("max_mm")):
                errors.append(f"{prefix}.max_mm 必须是非负有限数值")
        if assertion in ("track_width_min", "net_track_length_max"):
            target = t.get("target")
            has_top_net = "net" in t
            has_target_net = isinstance(target, dict) and "net" in target
            if has_top_net and has_target_net:
                errors.append(f"{prefix}.net 与 target.net 互斥，只能指定一次")
            if "net" in t and not _nonempty_str(t["net"]):
                errors.append(f"{prefix}.net 必须是非空字符串")
            if not has_top_net and not has_target_net:
                errors.append(f"{prefix}.net 必须指定网络名")
            bound_key = "min_mm" if assertion == "track_width_min" else "max_mm"
            if bound_key not in t or not _nonnegative_finite(t.get(bound_key)):
                errors.append(f"{prefix}.{bound_key} 必须是非负有限数值")
        if assertion == "via_count_change":
            if "max_increase" not in t:
                errors.append(f"{prefix}.max_increase 必须指定非负整数上限")
            elif not _nonnegative_int(t["max_increase"]):
                errors.append(f"{prefix}.max_increase 必须是非负整数")
    return (not errors), errors


# ---------------------------------------------------------------------------
# 器件值归一化（4.7k / 4700 / 4K7 / 10uF / 100nF）
# ---------------------------------------------------------------------------

def parse_component_value(raw: Any) -> tuple[float | None, str, str | None]:
    """兼容旧调用：把器件值归一化为 (数值, 量纲, 失败原因)。

    权威解析统一委托给 :func:`electrical_value.parse_electrical`，避免 CLI、Studio
    与兼容调用各自维护一套倍率/单位规则。无法可靠解释时返回 None，不猜测。
    仅旧接口需要 float 与字符串形式；新比较逻辑直接使用 Decimal 量纲比较。
    """
    from .electrical_value import parse_electrical

    parsed = parse_electrical(raw)
    value = parsed["value"]
    return (float(value) if value is not None else None), parsed["dimension"], parsed["error"]


# ---------------------------------------------------------------------------
# 目标解析与结果构造
# ---------------------------------------------------------------------------

def _board_uuid_for(boards: list[dict[str, Any]], board: str | None) -> str | None:
    """P0-4：板指定符 → 板 UUID；未知板返回 None（不再回退把指定符当 uuid）。"""
    from .component_review import _resolve_board_uuid
    return _resolve_board_uuid(boards, board)


def _resolve_component(
    components: list[dict[str, Any]], target: dict[str, Any], boards: list[dict[str, Any]]
) -> tuple[dict[str, Any] | None, str | None, list[dict[str, Any]]]:
    designator = target.get("designator")
    board = target.get("board")
    cands = [c for c in components if c.get("designator") == designator]
    if board:
        buuid = _board_uuid_for(boards, board)
        if buuid is None:
            return None, "board_not_found", []   # 明确指定的板不存在 → 不回退全局
        # 板 uuid 可能跨保存漂移，PCB 文档名稳定：按板 uuid 或 PCB 文档名匹配（均板级限定，非全局）。
        filtered = [c for c in cands if c.get("board_uuid") == buuid or c.get("pcb") == board]
        if not filtered and len(boards) == 1:
            # 单板工程原理图板关联丢失：唯一板按位号安全推断（多板禁止跨板盲配）。
            filtered = [c for c in cands if not c.get("board_uuid")]
        if not filtered:
            return None, "not_found", []          # 板存在但该板无此位号 → 不回退全局
        cands = filtered
    if len(cands) == 1:
        return cands[0], None, cands
    if not cands:
        return None, "not_found", []
    return None, "ambiguous", cands


def _location(comp: dict[str, Any] | None) -> dict[str, Any]:
    if not comp:
        return {}
    return {
        "file": comp.get("file"),
        "line": comp.get("line"),
        "x_mm": comp.get("x_mm"),
        "y_mm": comp.get("y_mm"),
        "board_uuid": comp.get("board_uuid"),
        "pcb": comp.get("pcb"),
        "object_id": comp.get("id"),
    }


def _result(
    test: dict[str, Any], status: str, *, reason: str,
    expected: Any = None, actual: Any = None, before: Any = None, after: Any = None,
    location: dict | None = None, evidence: list | None = None, suggestion: str | None = None,
    target_label: str | None = None,
) -> dict[str, Any]:
    target = test.get("target") or {}
    return {
        "id": test.get("id"),
        "name": test.get("name"),
        "status": status,
        "assertion": test.get("assert"),
        "target": target_label or target.get("designator") or target.get("board") or "*",
        "expected": expected,
        "actual": actual,
        "reason": reason,
        "before": before,
        "after": after,
        "location": location or {},
        "evidence": evidence or [],
        "suggestion": suggestion,
    }


def _norm_angle(a: Any) -> float:
    try:
        return float(a or 0) % 360.0
    except (TypeError, ValueError):
        return 0.0


def _angle_diff(a: Any, b: Any) -> float:
    d = abs(_norm_angle(a) - _norm_angle(b))
    return min(d, 360.0 - d)


# ---------------------------------------------------------------------------
# 断言实现
# ---------------------------------------------------------------------------

def _assert_component_exists(test, ctx) -> dict:
    comp, err, cands = _resolve_component(ctx["after_components"], test.get("target", {}), ctx["boards"])
    if comp:
        return _result(test, "PASS", reason="component_present",
                       actual={"designator": comp.get("designator")}, location=_location(comp))
    if err == "ambiguous":
        return _result(test, "INCONCLUSIVE", reason="ambiguous_designator",
                       actual={"candidates": [c.get("id") for c in cands]},
                       suggestion="在 target.board 指定板级作用域以消除歧义")
    if err == "board_not_found":
        return _result(test, "INCONCLUSIVE", reason="board_not_found",
                       actual={"board": test.get("target", {}).get("board")},
                       suggestion="指定的板不存在或无法关联，核实板名/PCB名/UUID")
    return _result(test, "FAIL", reason="component_missing",
                   expected={"designator": test.get("target", {}).get("designator")},
                   suggestion="确认器件未被删除或位号正确")


def _assert_component_count(test, ctx) -> dict:
    target = test.get("target") or {}
    comps = ctx["after_components"]
    board = target.get("board")
    if board:
        buuid = _board_uuid_for(ctx["boards"], board)
        if buuid is None:
            return _result(test, "INCONCLUSIVE", reason="board_not_found",
                           actual={"board": board}, suggestion="指定的板不存在或无法关联")
        comps = [c for c in comps if c.get("board_uuid") == buuid]
    prefix = target.get("prefix")
    if prefix:
        comps = [c for c in comps if str(c.get("designator") or "").startswith(prefix)]
    n = len(comps)
    expected = {k: test[k] for k in ("count", "min", "max") if k in test}
    ok = True
    if "count" in test and n != test["count"]:
        ok = False
    if "min" in test and n < test["min"]:
        ok = False
    if "max" in test and n > test["max"]:
        ok = False
    status = "PASS" if ok else "FAIL"
    return _result(test, status, reason="count_satisfied" if ok else "count_out_of_range",
                   expected=expected, actual={"count": n},
                   suggestion="调整器件数量或约束范围")


def _assert_component_value_equals(test, ctx) -> dict:
    """标称值断言。scope: pcb（默认，兼容旧语义）/ schematic / both（整个工程一致改值）。"""
    from .component_review import _effective_value, _find_comp
    from .electrical_value import compare_electrical, parse_electrical
    target = test.get("target", {})
    scope = test.get("scope", "pcb")
    field = test.get("field", "value")
    if scope not in _VALUE_SCOPES:
        return _result(test, "INCONCLUSIVE", reason="invalid_scope",
                       actual={"scope": repr(scope)}, suggestion="scope 必须是 pcb/schematic/both")
    if not _nonempty_str(field):
        return _result(test, "INCONCLUSIVE", reason="invalid_field",
                       actual={"field": repr(field)}, suggestion="field 必须是非空字符串")
    if "context_category" in test and test["context_category"] not in _CONTEXT_CATEGORIES:
        return _result(test, "INCONCLUSIVE", reason="invalid_context_category",
                       actual={"context_category": repr(test.get("context_category"))})
    if "rel_tol" in test and not _relative_tolerance(test["rel_tol"]):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold",
                       actual={"field": "rel_tol", "value": repr(test.get("rel_tol"))},
                       suggestion="rel_tol 必须是 [0,1] 内有限数值")
    exp_parsed = parse_electrical(test.get("expected_value"), test.get("context_category"))
    expected = {"value": test.get("expected_value"),
                "normalized": str(exp_parsed["value"]) if exp_parsed["value"] is not None else None,
                "dimension": exp_parsed["dimension"], "scope": scope}
    if exp_parsed["error"]:
        return _result(test, "INCONCLUSIVE", reason="expected_value_uninterpretable", expected=expected,
                       suggestion="期望值无法可靠归一化")
    sides = []
    if scope in ("pcb", "both"):
        sides.append(("pcb", ctx["after_components"]))
    if scope in ("schematic", "both"):
        sides.append(("schematic", ctx["after_sch_components"]))
    results = {}
    loc = {}
    for side, comps in sides:
        comp, err = _find_comp(comps, target.get("designator"), target.get("board"), ctx["boards"])
        if err == "ambiguous":
            return _result(test, "INCONCLUSIVE", reason="ambiguous_designator", expected=expected,
                           suggestion="指定 board 消除同名位号歧义")
        if err == "board_not_found":
            return _result(test, "INCONCLUSIVE", reason="board_not_found", expected=expected,
                           actual={"board": target.get("board")}, suggestion="指定的板不存在或无法关联")
        if comp is None:
            results[side] = {"status": "missing", "raw": None}
            continue
        if side == "pcb" and field != "value":
            raw = comp.get(field) if field in ("manufacturer_part", "supplier_part") else (comp.get("attrs") or {}).get(field)
        else:
            raw, _src = _effective_value(comp, ctx["devices"])
        loc = _location(comp) or loc
        cmp = compare_electrical(test.get("expected_value"), raw,
                                 context_category=test.get("context_category"), rel_tol=test.get("rel_tol"))
        av = cmp["actual"]["value"]
        base = {"raw": raw, "normalized": str(av) if av is not None else None,
                "dimension": cmp["actual"]["dimension"], "reason": cmp["reason"]}
        if cmp["status"] == "equal":
            results[side] = {"status": "pass", **base}
        elif cmp["status"] in ("not_equal", "dimension_mismatch"):
            results[side] = {"status": "fail", **base}
        else:  # inconclusive / invalid
            results[side] = {"status": "unverified", **base}
    actual = {"per_side": results}
    statuses = [r["status"] for r in results.values()]
    if not statuses or all(s == "missing" for s in statuses):
        return _result(test, "FAIL", reason="component_missing", expected=expected, actual=actual,
                       suggestion="确认器件存在于指定 scope")
    if any(s == "fail" for s in statuses):
        dim_fail = any(r.get("reason") in ("dimension_mismatch",) or "vs_" in str(r.get("reason")) for r in results.values())
        return _result(test, "FAIL", reason="dimension_mismatch" if dim_fail else "value_mismatch",
                       expected=expected, actual=actual, location=loc,
                       suggestion="恢复器件标称值（scope=%s 需全部一致）" % scope)
    if any(s in ("unverified", "missing") for s in statuses):
        return _result(test, "INCONCLUSIVE", reason="value_uninterpretable_or_missing", expected=expected,
                       actual=actual, location=loc, suggestion="部分侧值缺失/无法归一，需人工确认")
    return _result(test, "PASS", reason="value_equal", expected=expected, actual=actual, location=loc)


def _assert_sch_pcb_value_consistent(test, ctx) -> dict:
    """M4：原理图与 PCB 实际有效属性值跨文档一致性（实例值优先于器件库）。"""
    from .component_review import review_component, attach_bom
    target = test.get("target", {})
    ir = attach_bom(ctx["after_ir"], ctx.get("bom", []))
    rev = review_component(ir, target.get("designator"), target.get("board"))
    if not rev.get("found"):
        if rev.get("reason") == "ambiguous_designator":
            return _result(test, "INCONCLUSIVE", reason="ambiguous_designator", suggestion="指定 board")
        return _result(test, "FAIL", reason="component_missing", expected={"sch_pcb_consistent": True})
    vc = rev["consistency"]["value"]
    expected = {"sch_pcb_value_consistent": True}
    actual = {"value_status": vc["status"], "sch": rev["schematic"]["value"], "pcb": rev["pcb"]["value"],
              "procurement_risk": rev["procurement_risk"]}
    loc = {"file": rev["pcb"].get("file"), "line": rev["pcb"].get("line"),
           "x_mm": (ctx["after_ir"].get("pcb", {}).get("components") or [{}])[0].get("x_mm")}
    st = vc["status"]
    if st == "consistent":
        return _result(test, "PASS", reason="sch_pcb_value_consistent", expected=expected, actual=actual,
                       evidence=[{"kind": "cross_document_value", "schematic": rev["schematic"]["value"],
                                  "pcb": rev["pcb"]["value"], "bom": (rev.get("bom") or {}).get("value")}])
    if st == "confirmed_inconsistent":
        return _result(test, "FAIL", reason="sch_pcb_value_inconsistent", expected=expected, actual=actual,
                       evidence=[{"kind": "cross_document_value", "schematic": rev["schematic"]["value"],
                                  "pcb": rev["pcb"]["value"]}],
                       suggestion="同步原理图与 PCB 标称值（单侧改值未传播）")
    return _result(test, "INCONCLUSIVE", reason="sch_pcb_value_unverified", expected=expected, actual=actual,
                   suggestion="值缺失/无法归一/身份歧义，需人工确认")


def _assert_procurement_identity_consistent(test, ctx) -> dict:
    """M4：采购身份跨文档一致性（供应商编号 + 制造商型号 sch==pcb）。

    一致≠物料电气参数已核实：值改变但采购身份未变时另由 review_component.procurement_risk 标记待核实。
    不猜测 C 号/料号电气参数；无可靠物料规格来源时采购电气判定保持 unverified。
    """
    from .component_review import review_component, attach_bom
    target = test.get("target", {})
    rev = review_component(attach_bom(ctx["after_ir"], ctx.get("bom", [])), target.get("designator"), target.get("board"))
    if not rev.get("found"):
        if rev.get("reason") == "ambiguous_designator":
            return _result(test, "INCONCLUSIVE", reason="ambiguous_designator", suggestion="指定 board")
        return _result(test, "FAIL", reason="component_missing")
    sp = rev["consistency"]["supplier_part"]
    mp = rev["consistency"]["manufacturer_part"]
    residue = rev.get("binding_residue") or []
    expected = {"supplier_part_consistent": True, "manufacturer_part_consistent": True,
                "device_binding_consistent": True}
    actual = {"supplier_part": sp, "manufacturer_part": mp, "procurement_risk": rev["procurement_risk"],
              "binding_residue": residue, "effective_identity": rev.get("effective_identity"),
              "binding_identity": rev.get("binding_identity")}
    if sp["status"] == "confirmed_inconsistent" or mp["status"] == "confirmed_inconsistent":
        return _result(test, "FAIL", reason="procurement_identity_inconsistent", expected=expected, actual=actual,
                       evidence=[{"kind": "procurement_identity", **c} for c in rev.get("identity_conflicts", [])],
                       suggestion="同步原理图与 PCB 的供应商编号/制造商型号（实例采购身份跨文档不一致）")
    # Project REAL TD-007：实例采购身份跨文档一致，但固定采购身份器件的库绑定仍残留旧件
    # （T03/T06 首轮：官方 BOM 已新件、PARTTYPE/器件库仍旧）→ 真实绑定残留，不得 PASS。
    if residue:
        return _result(test, "FAIL", reason="device_binding_residue", expected=expected, actual=actual,
                       evidence=[{"kind": "device_binding_residue", **c} for c in residue],
                       suggestion="器件库绑定仍为旧采购身份（官方网表 PARTTYPE 残留），需重链接器件库或同步绑定")
    if sp["status"] == "missing" or mp["status"] == "missing":
        return _result(test, "INCONCLUSIVE", reason="procurement_identity_missing", expected=expected, actual=actual,
                       suggestion="采购身份缺失，需补充核实")
    return _result(test, "PASS", reason="procurement_identity_consistent", expected=expected, actual=actual,
                   evidence=[{"kind": "procurement_identity", "supplier_part": sp.get("sch"),
                              "manufacturer_part": mp.get("sch"), "procurement_risk": rev["procurement_risk"]}])


def _assert_procurement_spec_matches_design(test, ctx) -> dict:
    """M4：权威物料规格与设计标称值一致性（基于本地可信物料快照，哈希校验）。

    区分：供应商编号↔制造商型号真实对应；权威物料参数与设计标称值一致。
    无充分可信来源 → INCONCLUSIVE；权威证据表明不一致 → FAIL。不猜测料号电气规格，不自动替换物料。
    首版可靠支持贴片电阻（快照 category=resistor）。
    判定统一委托 material_snapshot.evaluate_material_spec（与 Studio/MCP/HTML 同语义）。
    """
    from .material_snapshot import load_snapshot, lookup_part, evaluate_material_spec
    from .component_review import _effective_value, _find_comp
    from .material_identity import effective_attr
    target = test.get("target", {})
    desig = target.get("designator")
    snap_path = test.get("material_snapshot")
    expected = {"supplier_manufacturer_correspond": True, "material_value_matches_design": True}
    if "rel_tol" in test and not _relative_tolerance(test["rel_tol"]):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold", expected=expected,
                       actual={"field": "rel_tol", "value": repr(test.get("rel_tol"))},
                       suggestion="rel_tol 必须是 [0,1] 内有限数值")
    if not snap_path:
        return _result(test, "INCONCLUSIVE", reason="no_material_snapshot", expected=expected,
                       suggestion="提供本地可信物料快照（material_snapshot 路径）")
    try:
        snap = load_snapshot(
            snap_path,
            expected_sha256=test.get("expected_snapshot_sha256"),
            allowed_roots=ctx.get("allowed_material_roots"),
        )
    except (ValueError, OSError) as exc:
        return _result(test, "ERROR", reason="material_snapshot_integrity", expected=expected,
                       actual={"error": str(exc)}, suggestion="物料快照哈希不符或不可读，验收阻断")
    board = target.get("board")
    pcb_comp, pcb_err = _find_comp(ctx["after_components"], desig, board, ctx["boards"])
    sch_comp, sch_err = _find_comp(ctx["after_sch_components"], desig, board, ctx["boards"])
    # P0-4：明确指定的板不存在/无法可靠关联 → 不得回退全局对象，明确未决。
    if board and "board_not_found" in (pcb_err, sch_err):
        return _result(test, "INCONCLUSIVE", reason="board_not_found", expected=expected,
                       actual={"board": board}, suggestion="指定的板不存在或无法关联，核实板名/UUID")
    if pcb_err == "ambiguous" or sch_err == "ambiguous":
        return _result(test, "INCONCLUSIVE", reason="ambiguous_designator", expected=expected,
                       suggestion="指定 board 消除同名位号歧义")
    # P0-2：PCB 对象存在时只用 PCB 侧有效身份——显式清空（官方 BOM 为空）不得用原理图字段补值；
    # 仅当无 PCB 对象时才用原理图侧。TD-003：与身份断言共用统一多来源解析（独立 ATTR > 内嵌 > 器件库）。
    if pcb_comp is not None:
        supplier = effective_attr(pcb_comp, ctx["devices"], "supplier_part")
        manufacturer = effective_attr(pcb_comp, ctx["devices"], "manufacturer_part")
        design_raw, _src = _effective_value(pcb_comp, ctx["devices"])
        identity_side = "pcb"
    elif sch_comp is not None:
        supplier = effective_attr(sch_comp, ctx["devices"], "supplier_part")
        manufacturer = effective_attr(sch_comp, ctx["devices"], "manufacturer_part")
        design_raw, _src = _effective_value(sch_comp, ctx["devices"])
        identity_side = "schematic"
    else:
        return _result(test, "FAIL", reason="component_missing", expected=expected)
    part = lookup_part(snap, supplier)
    spec_result = evaluate_material_spec(supplier, manufacturer, design_raw, part,
                                         rel_tol=test.get("rel_tol"))
    evidence = spec_result.get("evidence") or []
    actual = {k: v for k, v in spec_result.items() if k != "evidence"}
    actual.update({"identity_side": identity_side, "trusted_part": part,
                   "snapshot_sha256": snap.get("_verified_sha256")})
    overall = spec_result.get("overall")
    reason = spec_result.get("reason") or "value_uninterpretable"
    if overall == "fail":
        suggestion = "核对可信物料快照与设计采购身份/标称值（不得凭供应商编号直接通过）"
        if reason == "supplier_manufacturer_mismatch":
            suggestion = (f"供应商 {supplier} 可信对应 {spec_result.get('trusted_manufacturer_part')}，"
                          f"与工程 {manufacturer} 不符")
        elif reason == "material_value_mismatch":
            suggestion = f"权威物料 {supplier} 为 {spec_result.get('trusted_value')}，与设计 {design_raw} 不符"
        elif reason == "material_dimension_mismatch":
            suggestion = (f"权威物料 {supplier} 为 {spec_result.get('trusted_value')}"
                          f"（{spec_result.get('material_dimension')}），设计 {design_raw} 量纲不符")
        return _result(test, "FAIL", reason=reason, expected=expected, actual=actual,
                       evidence=evidence, suggestion=suggestion)
    if overall == "pass":
        return _result(test, "PASS", reason=reason, expected=expected, actual=actual, evidence=evidence)
    suggestions = {
        "no_trusted_source_for_supplier": f"快照无 {supplier} 的权威记录，保持待核实",
        "manufacturer_part_missing": "缺少设计侧制造商型号，无法核实对应关系",
        "trusted_manufacturer_part_missing": "可信物料快照缺少制造商型号（MPN），无法核实采购身份",
        "value_uninterpretable": "物料值或设计值无法可靠归一/量纲未证实",
    }
    return _result(test, "INCONCLUSIVE", reason=reason, expected=expected, actual=actual,
                   evidence=evidence,
                   suggestion=suggestions.get(reason, "证据不足，保持待核实"))


def _assert_pin_net_consistent(test, ctx) -> dict:
    """M4-3：原理图引脚网络与 PCB 焊盘网络逐引脚一致性（引脚级拓扑可靠子集）。

    引脚网络互换/接反 → FAIL；多页/隐藏引脚/无网络源等复杂场景 → INCONCLUSIVE。
    不把网络名相同简单视为完整拓扑等价。
    """
    from .pin_topology import sch_pcb_pin_net_consistency
    target = test.get("target", {})
    res = sch_pcb_pin_net_consistency(ctx["after_ir"], target.get("designator"), target.get("board"))
    expected = {"sch_pcb_pin_net_consistent": True}
    actual = {"overall": res["overall"], "mismatch_count": res["mismatch_count"],
              "inconclusive_count": res["inconclusive_count"],
              "coverage_status": res.get("coverage_status"),
              "detail_reason": res.get("reason"),
              "mismatches": (res.get("confirmed_mismatches")
                             or [p for p in res["pins"] if p["status"] == "mismatch"])[:20]}
    confirmed = res.get("confirmed_mismatches") or [p for p in res["pins"] if p["status"] == "mismatch"]
    if res["overall"] == "mismatch":
        return _result(test, "FAIL", reason="pin_net_mismatch", expected=expected, actual=actual,
                       evidence=[{"kind": "pin_net_swap", **p} for p in confirmed][:20],
                       suggestion="纠正引脚网络互换/接反（原理图与 PCB 连接不一致）")
    if res["overall"] == "inconclusive":
        return _result(test, "INCONCLUSIVE", reason="pin_net_unverified", expected=expected, actual=actual,
                       suggestion="多页/隐藏引脚/无网络源/身份歧义，需官方网表交叉验证")
    return _result(test, "PASS", reason="pin_net_consistent", expected=expected, actual=actual,
                   evidence=[{"kind": "pin_net", "pins": res["pins"]}])


def _before_component(ctx, designator, board):
    comp, err, cands = _resolve_component(ctx["before_components"], {"designator": designator, "board": board}, ctx["boards"])
    return comp, err, cands


def _assert_component_unchanged(test, ctx) -> dict:
    if ctx["before_snapshot"] is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_required",
                       suggestion="绑定基线后再执行 component_unchanged")
    target = test.get("target", {})
    after, err, cands = _resolve_component(ctx["after_components"], target, ctx["boards"])
    if err == "ambiguous":
        return _result(test, "INCONCLUSIVE", reason="ambiguous_designator",
                       actual={"candidates": [c.get("id") for c in cands]})
    if err == "board_not_found":
        return _result(test, "INCONCLUSIVE", reason="board_not_found",
                       actual={"board": target.get("board")}, suggestion="指定的板不存在或无法关联")
    before, berr, _ = _before_component(ctx, target.get("designator"), target.get("board"))
    if before is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_target_missing",
                       suggestion="基线中不存在该器件，无法比较")
    if after is None:
        return _result(test, "FAIL", reason="component_deleted", before=before,
                       location=_location(before), suggestion="恢复被删除的器件")
    fields = test.get("fields") or ["model", "footprint", "value", "position", "angle", "layer"]
    field_map = {
        "model": ("name", "device_uuid", "manufacturer_part"),
        "footprint": ("footprint_uuid", "footprint_title"),
        "value": ("value",),
        "position": ("x_mm", "y_mm"),
        "angle": ("angle",),
        "layer": ("layer_id",),
        "manufacturer_part": ("manufacturer_part",),
        "supplier_part": ("supplier_part",),
    }
    # P0-3/R3/v0.2.2：采购身份字段按「有效身份」比较。新增身份投影字段（effective_identity）不受 legacy 哈希覆盖，
    # 只有存储基线通过独立外部 full 锚绑定，或无基线兼容路径的 runtime before 通过独立外部 full 锚绑定，
    # 才能用于锁定；否则明确未决（防合法基线替换，也防调用方传 before_ir 即自动可信）。
    from .material_identity import resolve_component_identity, _present
    procurement_keys = {"value", "manufacturer_part", "supplier_part"}
    after_eff = resolve_component_identity(after, ctx["devices"])["effective_identity"]
    requested_proc = [k for f in fields for k in field_map.get(f, (f,)) if k in procurement_keys]
    before_eff = None
    if requested_proc:
        if before.get("effective_identity") is not None:
            # 新基线投影含有效身份：须受外部信任锚保护，否则不得据此判 PASS（防替换/删摘要/重算绕过）。
            if not ctx.get("baseline_new_identity_trusted", False):
                return _result(test, "INCONCLUSIVE", reason="baseline_full_anchor_required",
                               expected={"fields": fields},
                               actual={"procurement_fields": sorted(set(requested_proc)),
                                       "note": "基线含新增有效采购身份，但规格未独立绑定 full_semantic_sha256，无法抗替换"},
                               suggestion="规格须绑定基线 full_sha256（或 CLI --expect-full-sha256 / CI 独立持有），或用 before_ir 回归")
            before_eff = before["effective_identity"]
        else:
            # 旧基线无有效身份投影：含独立采购值或内嵌 attrs 时可可靠重建（独立值受 legacy 哈希外部绑定）；
            # 纯器件级/内嵌且旧投影未保留 → 证据不足，明确迁移未决（不得用旧哈希背书新增身份）。
            has_indep = any(_present(before.get(k)) for k in procurement_keys)
            has_embedded = isinstance(before.get("embedded_attrs"), dict)
            if has_indep or has_embedded:
                # 直接单元调用旧 helper 的最小上下文没有 v0.2.2 信任标记，沿用旧重建语义；
                # run_design_tests 生成的上下文始终显式携带该标记，未受 full 锚保护时不得锁定。
                if ("baseline_new_identity_trusted" in ctx
                        and not ctx.get("baseline_new_identity_trusted", False)):
                    return _result(test, "INCONCLUSIVE", reason="baseline_full_anchor_required",
                                   expected={"fields": fields},
                                   actual={"procurement_fields": sorted(set(requested_proc)),
                                           "note": "旧基线采购锁定缺少可验证的独立 full 锚，无法抗替换"},
                                   suggestion="规格须绑定独立 full_semantic_sha256，并重建含有效身份的新版基线")
                before_eff = resolve_component_identity(before, ctx["devices"])["effective_identity"]
            else:
                return _result(test, "INCONCLUSIVE", reason="baseline_migration_required",
                               expected={"fields": fields},
                               actual={"procurement_fields": sorted(set(requested_proc)),
                                       "note": "旧基线语义投影未含有效采购身份且无独立/内嵌证据，无法核实采购锁定"},
                               suggestion="旧基线证据不足：用新版 create_baseline 重建基线后再锁定采购身份")
    diffs = []
    for f in fields:
        for key in field_map.get(f, (f,)):
            if key in procurement_keys:
                bv, av = (before_eff or {}).get(key), after_eff.get(key)
            else:
                bv, av = before.get(key), after.get(key)
            if key in ("x_mm", "y_mm"):
                changed = abs(float(av or 0) - float(bv or 0)) > GEOM_TOL_MM
            elif key == "angle":
                changed = _angle_diff(bv, av) > ANGLE_TOL_DEG
            else:
                changed = bv != av
            if changed:
                diffs.append({"field": key, "before": bv, "after": av})
    if diffs:
        return _result(test, "FAIL", reason="component_changed", expected={"fields": fields},
                       actual={"diffs": diffs}, before=before, after=after,
                       location=_location(after), suggestion="恢复器件选定属性至基线")
    return _result(test, "PASS", reason="component_unchanged", expected={"fields": fields},
                   location=_location(after))


def _assert_footprint_unchanged(test, ctx) -> dict:
    if ctx["before_snapshot"] is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_required")
    target = test.get("target", {})
    after, err, cands = _resolve_component(ctx["after_components"], target, ctx["boards"])
    if err == "ambiguous":
        return _result(test, "INCONCLUSIVE", reason="ambiguous_designator")
    before, _, _ = _before_component(ctx, target.get("designator"), target.get("board"))
    if before is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_target_missing")
    if after is None:
        return _result(test, "FAIL", reason="component_deleted", location=_location(before))
    keys = ("footprint_uuid", "footprint_title")
    diffs = [{"field": k, "before": before.get(k), "after": after.get(k)} for k in keys if before.get(k) != after.get(k)]
    # 焊盘编号集合一致性（封装关联）
    b_pads = sorted(str(p.get("num")) for p in ctx["before_pads"] if p.get("component_id") == before.get("id"))
    a_pads = sorted(str(p.get("num")) for p in ctx["after_pads"] if p.get("component_id") == after.get("id"))
    if b_pads != a_pads:
        diffs.append({"field": "pad_nums", "before": b_pads, "after": a_pads})
    if diffs:
        return _result(test, "FAIL", reason="footprint_changed", actual={"diffs": diffs},
                       before=before, after=after, location=_location(after),
                       suggestion="恢复原封装及焊盘关联")
    return _result(test, "PASS", reason="footprint_unchanged",
                   actual={"footprint_uuid": after.get("footprint_uuid"), "pad_count": len(a_pads)},
                   location=_location(after))


def _assert_position_unchanged(test, ctx) -> dict:
    if ctx["before_snapshot"] is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_required",
                       suggestion="绑定基线后再执行 position_unchanged")
    target = test.get("target", {})
    raw_tol = test.get("tolerance_mm", 0.05)
    raw_angle_tol = test.get("angle_tolerance_deg", ANGLE_TOL_DEG)
    if not _nonnegative_finite(raw_tol):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold",
                       actual={"field": "tolerance_mm", "value": repr(raw_tol)},
                       suggestion="tolerance_mm 必须是非负有限数值")
    if not _nonnegative_finite(raw_angle_tol):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold",
                       actual={"field": "angle_tolerance_deg", "value": repr(raw_angle_tol)},
                       suggestion="angle_tolerance_deg 必须是非负有限数值")
    tol = float(raw_tol)
    angle_tol = float(raw_angle_tol)
    after, err, cands = _resolve_component(ctx["after_components"], target, ctx["boards"])
    if err == "ambiguous":
        return _result(test, "INCONCLUSIVE", reason="ambiguous_designator",
                       actual={"candidates": [c.get("id") for c in cands]},
                       suggestion="在 target.board 指定板级作用域")
    before, _, _ = _before_component(ctx, target.get("designator"), target.get("board"))
    if before is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_target_missing")
    if after is None:
        return _result(test, "FAIL", reason="component_deleted",
                       expected={"max_displacement_mm": tol}, location=_location(before),
                       suggestion="恢复被删除的连接器/器件")
    bx, by = float(before.get("x_mm") or 0), float(before.get("y_mm") or 0)
    ax, ay = float(after.get("x_mm") or 0), float(after.get("y_mm") or 0)
    if not all(math.isfinite(v) for v in (bx, by, ax, ay)):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       actual={"before": [bx, by], "after": [ax, ay]},
                       suggestion="器件坐标含非有限值，无法判定位移")
    dx, dy = ax - bx, ay - by
    disp = math.hypot(dx, dy)
    if not math.isfinite(disp):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry")
    expected = {"max_displacement_mm": tol, "x_mm": bx, "y_mm": by}
    actual = {"displacement_mm": round(disp, 6), "dx_mm": round(dx, 6), "dy_mm": round(dy, 6),
              "x_mm": ax, "y_mm": ay}
    evidence = [{"kind": "displacement_vector", "from": [bx, by], "to": [ax, ay], "mm": round(disp, 6)}]
    violations = []
    if disp > tol:
        violations.append("position_out_of_tolerance")
    if test.get("check_angle"):
        before_angle = _norm_angle(before.get("angle"))
        after_angle = _norm_angle(after.get("angle"))
        if not (math.isfinite(before_angle) and math.isfinite(after_angle)):
            return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                           actual={"before_angle": before_angle, "after_angle": after_angle},
                           suggestion="器件角度含非有限值，无法判定角度变化")
        if _angle_diff(before_angle, after_angle) > angle_tol:
            violations.append("angle_changed")
    if test.get("check_layer") and before.get("layer_id") != after.get("layer_id"):
        violations.append("layer_changed")
    if violations:
        return _result(test, "FAIL", reason=violations[0], expected=expected, actual=actual,
                       before={"x_mm": bx, "y_mm": by, "angle": before.get("angle"), "layer_id": before.get("layer_id")},
                       after={"x_mm": ax, "y_mm": ay, "angle": after.get("angle"), "layer_id": after.get("layer_id")},
                       location=_location(after), evidence=evidence,
                       suggestion="恢复连接器原始位置（位移 %.3fmm 超过容差 %.3fmm）" % (disp, tol))
    return _result(test, "PASS", reason="position_within_tolerance", expected=expected, actual=actual,
                   location=_location(after), evidence=evidence)


def _assert_board_outline_unchanged(test, ctx) -> dict:
    if ctx["before_snapshot"] is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_required")
    raw_tol = test.get("tolerance_mm", GEOM_TOL_MM)
    if not _nonnegative_finite(raw_tol):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold",
                       actual={"field": "tolerance_mm", "value": repr(raw_tol)},
                       suggestion="tolerance_mm 必须是非负有限数值")
    tol = float(raw_tol)
    b_outs = ctx["before_snapshot"].get("outlines", [])
    a_outs = ctx["after_ir"].get("pcb", {}).get("board_outlines", [])
    # 曲线/未知轮廓显式披露
    for o in a_outs + b_outs:
        geoms = [o.get("geometry")] + [f.get("geometry") for f in o.get("fragments", [])]
        for g in geoms:
            if g and g.get("kind") in ("curve", "unknown"):
                return _result(test, "INCONCLUSIVE", reason="outline_curve_or_unknown",
                               actual={"kind": g.get("kind")},
                               suggestion="曲线/未知轮廓当前不支持精确等价判定")
    def _geom_set(outs):
        result = []
        for o in outs:
            frags = o.get("fragments") or [{"geometry": o.get("geometry")}]
            for f in frags:
                g = f.get("geometry") or {}
                pts = tuple(tuple(round(v, 4) for v in p) for p in g.get("points_mm", []))
                result.append((g.get("kind"), g.get("closed"), pts))
        return sorted(result)
    b_set, a_set = _geom_set(b_outs), _geom_set(a_outs)
    if any(not math.isfinite(coord) for _, _, pts in b_set + a_set for pt in pts for coord in pt):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       suggestion="板框坐标含非有限值，无法判定几何")
    if b_set == a_set:
        return _result(test, "PASS", reason="outline_geometry_equal",
                       actual={"outline_count": len(a_outs)})
    # 逐顶点容差比较（顶点数一致时）
    if len(b_set) == len(a_set):
        all_ok = True
        for (bk, bc, bp), (ak, ac, ap) in zip(b_set, a_set):
            if bk != ak or bc != ac or len(bp) != len(ap):
                all_ok = False
                break
            if any(math.hypot(p[0] - q[0], p[1] - q[1]) > tol for p, q in zip(bp, ap)):
                all_ok = False
                break
        if all_ok:
            return _result(test, "PASS", reason="outline_within_tolerance", actual={"tolerance_mm": tol})
    return _result(test, "FAIL", reason="outline_geometry_changed",
                   before={"outlines": len(b_outs)}, after={"outlines": len(a_outs)},
                   suggestion="恢复板框几何")


def _assert_preserve_pad_net(test, ctx) -> dict:
    target = test.get("target", {})
    designator, pad_num = target.get("designator"), str(target.get("pad"))
    after, err, cands = _resolve_component(ctx["after_components"], target, ctx["boards"])
    if err == "ambiguous":
        return _result(test, "INCONCLUSIVE", reason="ambiguous_designator")
    if after is None:
        return _result(test, "FAIL", reason="component_missing", expected={"net": test.get("expected_net")})
    a_pads = [p for p in ctx["after_pads"] if p.get("component_id") == after.get("id") and str(p.get("num")) == pad_num]
    if not a_pads:
        return _result(test, "INCONCLUSIVE", reason="pad_not_found",
                       actual={"designator": designator, "pad": pad_num}, location=_location(after))
    a_net = a_pads[0].get("net_name")
    expected_net = test.get("expected_net")
    if expected_net is None:
        if ctx["before_snapshot"] is None:
            return _result(test, "INCONCLUSIVE", reason="baseline_required",
                           suggestion="提供 expected_net 或绑定基线")
        before, _, _ = _before_component(ctx, designator, target.get("board"))
        if before is None:
            return _result(test, "INCONCLUSIVE", reason="baseline_target_missing")
        b_pads = [p for p in ctx["before_pads"] if p.get("component_id") == before.get("id") and str(p.get("num")) == pad_num]
        expected_net = b_pads[0].get("net_name") if b_pads else None
        if expected_net is None:
            return _result(test, "INCONCLUSIVE", reason="baseline_pad_net_unknown",
                           suggestion="基线中该焊盘无网络，无法判定")
    if a_net is None:
        return _result(test, "FAIL", reason="pad_net_lost", expected={"net": expected_net},
                       actual={"net": None}, location=_location(after), suggestion="恢复焊盘网络连接")
    if a_net == expected_net:
        return _result(test, "PASS", reason="pad_net_preserved", expected={"net": expected_net},
                       actual={"net": a_net}, location=_location(after))
    # 网络重命名区分：若连通分区不变可能为纯改名 → INCONCLUSIVE
    return _result(test, "FAIL", reason="pad_net_changed", expected={"net": expected_net},
                   actual={"net": a_net}, location=_location(after),
                   suggestion="恢复焊盘原网络（若为 intentional 改名请更新 expected_net）")


def _pad_nums_by_comp(pads: list[dict]) -> dict[str, set]:
    out: dict[str, set] = {}
    for p in pads:
        cid = p.get("component_id")
        if cid is None:
            continue
        out.setdefault(cid, set()).add(str(p.get("num")))
    return out


def _component_identity_key(c: dict) -> tuple:
    """P0-4：物理对象身份 = (PCB 文档作用域, 图元 id)。绝不使用全局裸图元 id 作为跨板唯一身份
    （不同 PCB 文档可共用同一图元 id，如 multiboard-scope 的 R6=0135d3aac1cad663）。
    作用域优先 PCB 文档名（跨保存稳定且旧基线投影亦含），回退 PCB uuid / 板 uuid。"""
    scope = c.get("pcb") or c.get("pcb_uuid") or c.get("board_uuid")
    return (scope, c.get("id"))


def _single_board(before: list[dict], after: list[dict]) -> bool:
    bb = {c.get("board_uuid") for c in before if c.get("board_uuid")}
    ab = {c.get("board_uuid") for c in after if c.get("board_uuid")}
    return len(bb) <= 1 and len(ab) <= 1


def _semantic_component_deletions(before, after, bpads, apads, allow_desig, allow_ids):
    """TD-002 工程语义匹配：区分合法重建/换件、客户端重编号、真实删除、同名不同件与歧义。

    存在性身份证据 = 同板 UUID + 同位号 + 同封装 + 同焊盘编号集合（物理封装与引脚布局）。
    器件绑定/标称值/焊盘网络/采购身份的变化属「合法修改」，由 component_unchanged /
    component_value_equals / preserve_pad_net / procurement 等独立断言判定，不在删除判定中吞掉。
    唯一匹配→保留（含 id 重编号/换件）；无匹配→真实删除；同位号但封装/引脚不同→同名不同件删除；
    多候选→歧义（不得通过）；按 id 排序 + 消费集保证顺序无关与数量守恒（删二建一可检出）。
    """
    before_pn = _pad_nums_by_comp(bpads)
    after_pn = _pad_nums_by_comp(apads)
    # P0-4：身份按 (文档/板, id) 限定，禁止全局裸 id 跨板借件。
    after_keys = {_component_identity_key(ca) for ca in after}
    single_board = _single_board(before, after)
    consumed: set = set()
    deleted: list[dict] = []
    ambiguous: list[dict] = []
    rebuilt: list[dict] = []
    for cb in sorted(before, key=lambda c: str(c.get("id"))):
        desig, bid, board = cb.get("designator"), cb.get("id"), cb.get("board_uuid")
        if desig in allow_desig or bid in allow_ids:
            continue
        bkey = _component_identity_key(cb)
        #  tier 1：原始对象身份（文档/板 + id）仍存在 → 直接保留。单板允许板 UUID 漂移（按 id）。
        if (bid in {ca.get("id") for ca in after} if single_board else bkey in after_keys):
            consumed.add(bkey)
            continue
        cands = [ca for ca in after if ca.get("designator") == desig
                 and _component_identity_key(ca) not in consumed
                 and (single_board or (cb.get("pcb") and ca.get("pcb") == cb.get("pcb"))
                      or ca.get("board_uuid") == board)]

        def _ident_match(ca):
            # 封装身份：两侧均有 footprint_uuid 时以 uuid 为准（权威）；仅当 uuid 缺失才回退 title。
            if cb.get("footprint_uuid") and ca.get("footprint_uuid"):
                fp_ok = cb.get("footprint_uuid") == ca.get("footprint_uuid")
            elif cb.get("footprint_title") and ca.get("footprint_title"):
                fp_ok = cb.get("footprint_title") == ca.get("footprint_title")
            else:
                fp_ok = False
            bpn, apn = before_pn.get(bid), after_pn.get(ca.get("id"))
            pn_ok = (bpn == apn) if bpn else True   # 无焊盘信息时仅凭封装（有焊盘则须引脚布局一致）
            return fp_ok and pn_ok

        matched = [ca for ca in cands if _ident_match(ca)]
        if len(matched) == 1:
            consumed.add(_component_identity_key(matched[0]))
            if matched[0].get("id") != bid:
                rebuilt.append({"designator": desig, "before_id": bid, "after_id": matched[0].get("id"),
                                "board_uuid": board})
            continue
        if len(matched) > 1:
            ambiguous.append({"designator": desig, "object_id": bid, "board_uuid": board,
                              "candidates": [m.get("id") for m in matched]})
            continue
        reason = "identity_changed" if cands else "missing"
        deleted.append({"category": "components", "object_id": bid, "designator": desig,
                        "reason": reason, "location": _location(cb),
                        "candidates": [ca.get("id") for ca in cands]})
    return deleted, ambiguous, rebuilt


def _assert_no_unexpected_deletions(test, ctx) -> dict:
    if ctx["before_snapshot"] is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_required")
    allow = test.get("allow_deletions") or []
    allow_desig = {a.get("designator") for a in allow if isinstance(a, dict) and a.get("designator")}
    allow_ids = {a.get("object_id") for a in allow if isinstance(a, dict) and a.get("object_id")}
    scope = test.get("scope", "components")
    # TD-002：identity_mode=object_id（默认，保持既有物理图元 id 恒定语义）| semantic（工程语义匹配）。
    identity_mode = test.get("identity_mode", "object_id")
    deleted = []
    ambiguous = []
    rebuilt = []
    if scope in ("components", "all"):
        if identity_mode == "semantic":
            deleted, ambiguous, rebuilt = _semantic_component_deletions(
                ctx["before_components"], ctx["after_components"],
                ctx["before_pads"], ctx["after_pads"], allow_desig, allow_ids)
        else:
            # P0-4：默认 object_id 模式保持物理 id 恒定语义，但身份按 (文档/板, id) 限定，
            # 杜绝跨板共用图元 id 互相借件；单板允许板 UUID 漂移（按 id）。
            after_comps = ctx["after_components"]
            single_board = _single_board(ctx["before_components"], after_comps)
            a_keys = {_component_identity_key(c) for c in after_comps}
            a_ids = {c.get("id") for c in after_comps}
            for c in ctx["before_components"]:
                present = (c.get("id") in a_ids) if single_board else (_component_identity_key(c) in a_keys)
                if not present:
                    if c.get("designator") in allow_desig or c.get("id") in allow_ids:
                        continue
                    deleted.append({"category": "components", "object_id": c.get("id"),
                                    "designator": c.get("designator"), "board_uuid": c.get("board_uuid"),
                                    "location": _location(c)})
    if scope in ("pads", "all"):
        # P0-4：焊盘身份按 (所属器件板, 焊盘 id) 限定，避免跨板共用图元 id 借件。
        a_comp_board = {c.get("id"): c.get("board_uuid") for c in ctx["after_components"]}
        b_comp_board = {c.get("id"): c.get("board_uuid") for c in ctx["before_components"]}
        a_pad_keys = {(a_comp_board.get(p.get("component_id")), p.get("id")) for p in ctx["after_pads"]}
        for p in ctx["before_pads"]:
            k = (b_comp_board.get(p.get("component_id")), p.get("id"))
            if k not in a_pad_keys and p.get("id") not in allow_ids:
                deleted.append({"category": "pads", "object_id": p.get("id"),
                                "designator": p.get("component_designator"), "board_uuid": k[0]})
    if scope in ("tracks", "all"):
        # 走线身份按 (PCB 文档名, 走线 id) 限定，避免跨板共用图元 id 借件。
        a_trk_keys = {(t.get("pcb"), t.get("id")) for t in ctx["after_ir"].get("pcb", {}).get("tracks", [])}
        for t in ctx["before_snapshot"].get("tracks", []):
            k = (t.get("pcb"), t.get("id"))
            if k not in a_trk_keys and t.get("id") not in allow_ids:
                deleted.append({"category": "tracks", "object_id": t.get("id"), "net_name": t.get("net_name")})
    if deleted:
        loc = next((d["location"] for d in deleted if d.get("location")), {})
        return _result(test, "FAIL", reason="unexpected_deletions",
                       expected={"allowed": sorted(allow_desig | allow_ids), "identity_mode": identity_mode},
                       actual={"deleted": deleted, "ambiguous": ambiguous, "rebuilt": rebuilt,
                               "identity_mode": identity_mode}, location=loc,
                       suggestion="恢复被删除对象，或在 allow_deletions 显式授权")
    if ambiguous:
        return _result(test, "INCONCLUSIVE", reason="ambiguous_component_identity",
                       expected={"identity_mode": identity_mode},
                       actual={"ambiguous": ambiguous, "rebuilt": rebuilt, "identity_mode": identity_mode},
                       suggestion="存在多个同位号同封装候选，无法唯一确定对象身份；指定板级作用域或消除重复位号")
    return _result(test, "PASS", reason="no_unexpected_deletions",
                   actual={"checked_scope": scope, "identity_mode": identity_mode, "rebuilt": rebuilt})


def _assert_no_new_findings(test, ctx) -> dict:
    if ctx["before_snapshot"] is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_required")
    if "severity" in test:
        severity_values = _normalize_string_filter(test.get("severity"), allowed=_SEVERITIES)
        if severity_values is None:
            return _result(test, "INCONCLUSIVE", reason="invalid_filter",
                           actual={"field": "severity", "value": repr(test.get("severity"))},
                           suggestion="severity 必须是 error/warning/info 字符串或非空数组")
    else:
        severity_values = ["error", "warning"]
    explicit_rule_filter = "rule_ids" in test
    if explicit_rule_filter:
        rule_values = _normalize_string_filter(test.get("rule_ids"), reject_surrounding_ws=True)
        if rule_values is None:
            return _result(test, "INCONCLUSIVE", reason="invalid_filter",
                           actual={"field": "rule_ids", "value": repr(test.get("rule_ids"))},
                           suggestion="rule_ids 必须是非空字符串或非空字符串数组")
    else:
        rule_values = []
    severities = set(severity_values)
    rule_ids = set(rule_values)
    # no_new_findings 比较的「修改前」始终是冻结的存储基线（无存储基线的旧 regression
    # 兼容路径才使用已校验的运行时 before）。显式配置只影响 after 的运行时规则结果。
    baseline_snapshot = ctx.get("baseline_snapshot")
    if not isinstance(baseline_snapshot, dict):
        baseline_snapshot = ctx["before_snapshot"]
    b_cfg = (baseline_snapshot.get("config") or {}).get("config_sha256")
    a_cfg = (ctx["coverage"].get("effective_config") or {}).get("sha256")
    config_changed = b_cfg is not None and a_cfg is not None and b_cfg != a_cfg
    baseline_findings = baseline_snapshot.get("findings", [])
    b_fids = {f.get("fid") for f in baseline_findings if isinstance(f, dict)}
    # TD-001：客户端保存归一文件名大小写（MCU.esch2→mcu.esch2）会把同一既有问题误判新增。
    # 匹配仅归一 fid 的文件路径段大小写；fid 本身与基线哈希不变。若基线存在仅大小写不同的
    # 两个 fid（Linux 大小写敏感盘上可能为独立文档）→ 回退精确匹配，绝不合并独立文档。
    b_match_keys, case_ambiguous = baseline_fid_match_keys([x for x in b_fids if isinstance(x, str)])
    after_findings = ctx["after_report"].get("findings", [])
    new = []
    considered_after = []
    for f in after_findings:
        if not isinstance(f, dict):
            continue
        if f.get("severity") not in severities:
            continue
        if rule_ids and f.get("rule_id") not in rule_ids:
            continue
        considered_after.append(f)
        key = finding_fid(f) if case_ambiguous else finding_match_key(f)
        baseline_keys = b_fids if case_ambiguous else b_match_keys
        if key not in baseline_keys:
            new.append({"fid": finding_fid(f), "rule_id": f.get("rule_id"),
                        "severity": f.get("severity"), "designator": f.get("designator"),
                        "message": f.get("message")})
    if new:
        return _result(test, "FAIL", reason="new_findings", expected={"no_new_in_severity": sorted(severities)},
                       actual={"new": new, "config_changed": config_changed,
                               "file_case_ambiguous": case_ambiguous,
                               "matching": "exact" if case_ambiguous else "file_case_normalized"},
                       suggestion="消除新增问题")
    # 显式 rule_ids 声明全部依赖；未显式声明时，依赖本次检查范围内实际提供/产生 finding 的规则。
    if explicit_rule_filter:
        relied = set(rule_ids)
    else:
        relied = {
            f.get("rule_id") for f in baseline_findings + considered_after
            if isinstance(f, dict) and f.get("severity") in severities and _nonempty_str(f.get("rule_id"))
        }
    # coverage.rules 以配置键为 dict key、rule_id 在 entry 内；两者均可作为规格引用标识。
    a_rules = ctx["coverage"].get("rules", {})
    status_by_rule: dict[str, str] = {}
    if isinstance(a_rules, dict):
        for config_key, entry in a_rules.items():
            if not isinstance(entry, dict):
                continue
            raw_status = entry.get("status")
            status = raw_status if isinstance(raw_status, str) else "unknown"
            rid = entry.get("rule_id")
            if _nonempty_str(rid):
                status_by_rule[rid] = status
            if _nonempty_str(config_key) and config_key not in status_by_rule:
                status_by_rule[config_key] = status
    unresolved: dict[str, str] = {}
    for rid in sorted(relied):
        status = status_by_rule.get(rid, "unknown")
        if status != "executed":
            unresolved[rid] = status if status in ("disabled", "na", "unknown") else "unknown"
    # 配置变化优先于「依赖规则被关闭」：关闭规则本身就是配置变化，先披露真实原因
    # config_changed。若基线与当前有效配置相同（例如同一显式 cfg 下回归），仍须报
    # relied_rule_disabled/na/unknown，禁止把缺证据当作无新增。
    if config_changed:
        return _result(test, "INCONCLUSIVE", reason="config_changed",
                       actual={"before_sha256": b_cfg, "after_sha256": a_cfg,
                               "config_changed": True,
                               "relied_rules": sorted(relied),
                               "unresolved_rules": unresolved},
                       suggestion="配置不一致，需说明影响后重新验收")
    if unresolved:
        return _result(test, "INCONCLUSIVE", reason="relied_rule_disabled",
                       actual={"relied_rules": sorted(relied),
                               "unresolved_rules": unresolved,
                               "disabled_rules": sorted(unresolved),
                               "config_changed": False},
                       suggestion="重新启用或补齐依赖规则（disabled/na/unknown 均不得作为无新增证据）后重新验收")
    return _result(test, "PASS", reason="no_new_findings",
                   actual={"new_count": 0, "config_changed": False,
                           "file_case_ambiguous": case_ambiguous,
                           "relied_rules": sorted(relied),
                           "matching": "exact" if case_ambiguous else "file_case_normalized"})


def _resolve_pad(pads, components, endpoint, boards):
    """按 designator+pad 解析焊盘。返回 (pad, err)。"""
    desig = endpoint.get("designator")
    num = str(endpoint.get("pad"))
    comp, err, _ = _resolve_component(components, {"designator": desig, "board": endpoint.get("board")}, boards)
    if err == "ambiguous":
        return None, "ambiguous_designator"
    if comp is None:
        return None, "component_missing"
    matches = [p for p in pads if p.get("component_id") == comp.get("id") and str(p.get("num")) == num]
    if not matches:
        return None, "pad_not_found"
    return matches[0], None


def _assert_pad_distance_max(test, ctx) -> dict:
    """M4：指定焊盘中心直线距离上限（去耦电容到供电引脚等）。区分中心距与铜边间距。"""
    raw_max = test.get("max_mm")
    if not _nonnegative_finite(raw_max):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold",
                       actual={"field": "max_mm", "value": repr(raw_max)},
                       suggestion="max_mm 必须是非负有限数值")
    max_mm = float(raw_max)
    a, ea = _resolve_pad(ctx["after_pads"], ctx["after_components"], test.get("from", {}), ctx["boards"])
    b, eb = _resolve_pad(ctx["after_pads"], ctx["after_components"], test.get("to", {}), ctx["boards"])
    if ea == "ambiguous_designator" or eb == "ambiguous_designator":
        return _result(test, "INCONCLUSIVE", reason="ambiguous_designator", suggestion="指定 board 消除歧义")
    if a is None or b is None:
        return _result(test, "INCONCLUSIVE", reason="pad_not_found",
                       actual={"from_error": ea, "to_error": eb}, suggestion="确认焊盘编号与器件存在")
    try:
        ax, ay = float(a["center_x_mm"]), float(a["center_y_mm"])
        bx, by = float(b["center_x_mm"]), float(b["center_y_mm"])
        aw, bw = float(a.get("width_mm") or 0), float(b.get("width_mm") or 0)
    except (KeyError, TypeError, ValueError):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       suggestion="焊盘坐标/宽度缺失或非数值")
    if not all(math.isfinite(v) for v in (ax, ay, bx, by, aw, bw)):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       actual={"from": [ax, ay], "to": [bx, by], "width_mm": [aw, bw]},
                       suggestion="焊盘坐标/宽度含非有限值，无法判定距离")
    dist = math.hypot(ax - bx, ay - by)
    edge = dist - (aw + bw) / 2
    if not math.isfinite(dist) or not math.isfinite(edge):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry")
    expected = {"max_center_distance_mm": max_mm}
    actual = {"center_distance_mm": round(dist, 6), "approx_copper_edge_mm": round(edge, 6),
              "from": [ax, ay], "to": [bx, by]}
    loc = {"x_mm": (ax + bx) / 2, "y_mm": (ay + by) / 2, "object_id": a.get("id")}
    evidence = [{"kind": "pad_distance", "from": [ax, ay], "to": [bx, by], "mm": round(dist, 6),
                 "semantics": "center_to_center"}]
    if dist > max_mm:
        return _result(test, "FAIL", reason="pad_distance_exceeded", expected=expected, actual=actual,
                       location=loc, evidence=evidence,
                       suggestion="缩短焊盘间距（中心距 %.3fmm 超过 %.3fmm）" % (dist, max_mm))
    return _result(test, "PASS", reason="pad_distance_within_limit", expected=expected, actual=actual,
                   location=loc, evidence=evidence)


def _net_name(test):
    return test.get("net") or (test.get("target") or {}).get("net")


def _assert_track_width_min(test, ctx) -> dict:
    """M4：指定关键网络最小线宽（已识别 LINE/ARC）。无走线 → INCONCLUSIVE。"""
    net = _net_name(test)
    raw_min = test.get("min_mm")
    if not _nonnegative_finite(raw_min):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold",
                       actual={"field": "min_mm", "value": repr(raw_min)},
                       suggestion="min_mm 必须是非负有限数值")
    min_mm = float(raw_min)
    tracks = [t for t in ctx["after_ir"].get("pcb", {}).get("tracks", [])
              if t.get("net_name") == net and t.get("type") in ("LINE", "ARC")]
    if not tracks:
        return _result(test, "INCONCLUSIVE", reason="net_tracks_not_found",
                       actual={"net": net}, suggestion="该网络无已识别走线，无法判定线宽")
    try:
        widths = [float(t.get("width_mm") or 0) for t in tracks]
    except (TypeError, ValueError):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       suggestion="走线宽度不是数值，无法判定线宽")
    if not all(math.isfinite(width) for width in widths):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       suggestion="走线宽度含非有限值，无法判定线宽")
    violations = [{"id": t.get("id"), "width_mm": t.get("width_mm"), "layer_id": t.get("layer_id")}
                  for t, width in zip(tracks, widths) if width < min_mm]
    expected = {"min_width_mm": min_mm, "net": net}
    actual = {"min_width_mm": round(min(widths), 6), "track_count": len(tracks), "violations": violations[:20]}
    if violations:
        return _result(test, "FAIL", reason="track_width_below_min", expected=expected, actual=actual,
                       suggestion="加宽网络 %s 走线至 ≥%.3fmm" % (net, min_mm))
    return _result(test, "PASS", reason="track_width_satisfied", expected=expected, actual=actual)


def _assert_net_track_length_max(test, ctx) -> dict:
    """M4：已支持网络的实际走线长度统计（LINE 段长度和）上限。"""
    net = _net_name(test)
    raw_max = test.get("max_mm")
    if not _nonnegative_finite(raw_max):
        return _result(test, "INCONCLUSIVE", reason="invalid_threshold",
                       actual={"field": "max_mm", "value": repr(raw_max)},
                       suggestion="max_mm 必须是非负有限数值")
    max_mm = float(raw_max)
    tracks = [t for t in ctx["after_ir"].get("pcb", {}).get("tracks", [])
              if t.get("net_name") == net and t.get("type") == "LINE"]
    if not tracks:
        return _result(test, "INCONCLUSIVE", reason="net_tracks_not_found", actual={"net": net})
    try:
        lengths = [math.hypot(float(t["end_x_mm"]) - float(t["start_x_mm"]),
                              float(t["end_y_mm"]) - float(t["start_y_mm"])) for t in tracks]
    except (KeyError, TypeError, ValueError):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       suggestion="走线端点坐标缺失或非数值")
    if not all(math.isfinite(length) for length in lengths):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry",
                       suggestion="走线端点坐标含非有限值，无法判定长度")
    total = sum(lengths)
    if not math.isfinite(total):
        return _result(test, "INCONCLUSIVE", reason="non_finite_geometry")
    expected = {"max_length_mm": max_mm, "net": net}
    actual = {"total_length_mm": round(total, 6), "segment_count": len(tracks), "semantics": "line_segments_sum"}
    if total > max_mm:
        return _result(test, "FAIL", reason="net_track_length_exceeded", expected=expected, actual=actual,
                       suggestion="缩短网络 %s 走线" % net)
    return _result(test, "PASS", reason="net_track_length_within_limit", expected=expected, actual=actual)


def _assert_via_count_change(test, ctx) -> dict:
    """M4：改版前后过孔数量变化约束（需基线/before）。"""
    max_inc = test.get("max_increase")
    if not _nonnegative_int(max_inc):
        return _result(test, "INCONCLUSIVE", reason="invalid_max_increase",
                       actual={"field": "max_increase", "value": repr(max_inc)},
                       suggestion="必须显式提供非负整数 max_increase 作为有效上限")
    if ctx["before_snapshot"] is None:
        return _result(test, "INCONCLUSIVE", reason="baseline_required")
    b_vias = sum(1 for t in ctx["before_snapshot"].get("tracks", []) if t.get("type") == "VIA")
    a_vias = sum(1 for t in ctx["after_ir"].get("pcb", {}).get("tracks", []) if t.get("type") == "VIA")
    delta = a_vias - b_vias
    expected = {"before_via_count": b_vias, "max_increase": max_inc}
    actual = {"after_via_count": a_vias, "delta": delta}
    if delta > max_inc:
        return _result(test, "FAIL", reason="via_increase_exceeded", expected=expected, actual=actual,
                       suggestion="过孔增量 %d 超过允许 %d" % (delta, max_inc))
    return _result(test, "PASS", reason="via_count_within_limit", expected=expected, actual=actual)


_ASSERTION_FN = {
    "component_exists": _assert_component_exists,
    "component_count": _assert_component_count,
    "component_value_equals": _assert_component_value_equals,
    "sch_pcb_value_consistent": _assert_sch_pcb_value_consistent,
    "procurement_identity_consistent": _assert_procurement_identity_consistent,
    "procurement_spec_matches_design": _assert_procurement_spec_matches_design,
    "pin_net_consistency": _assert_pin_net_consistent,
    "component_unchanged": _assert_component_unchanged,
    "footprint_unchanged": _assert_footprint_unchanged,
    "position_unchanged": _assert_position_unchanged,
    "board_outline_unchanged": _assert_board_outline_unchanged,
    "preserve_pad_net": _assert_preserve_pad_net,
    "no_unexpected_deletions": _assert_no_unexpected_deletions,
    "no_new_findings": _assert_no_new_findings,
    "pad_distance_max": _assert_pad_distance_max,
    "track_width_min": _assert_track_width_min,
    "via_count_change": _assert_via_count_change,
    "net_track_length_max": _assert_net_track_length_max,
}


# ---------------------------------------------------------------------------
# 执行引擎与聚合
# ---------------------------------------------------------------------------

def _load_config_for_ir(
    ir: dict[str, Any], *, profile: str | None, config_path: str | Path | None
) -> dict[str, Any]:
    """按工程自身根目录解析有效配置，保证同一工程在 baseline/check/test 中一致。

    ``load_rules_config(project_dir=...)`` 会读取工程根目录的
    ``.eprj3doctor.json``；IR 中的 ``project.root_dir`` 是该工程的解析根目录。
    缺该字段的合成 IR 退化为 DEFAULT/profile/显式配置，保持既有调用兼容。
    """
    project = ir.get("project")
    project_dir = project.get("root_dir") if isinstance(project, dict) else None
    return load_rules_config(config_path, profile=profile, project_dir=project_dir)


def _build_context(
    after_ir: dict[str, Any], *, baseline: dict | None, before_ir: dict | None,
    cfg: dict | None, profile: str | None, config_path: str | None,
    allowed_material_roots: list[str | Path] | None = None,
) -> dict[str, Any]:
    # cfg 是显式覆盖：调用方给出时 before/after 共用，避免任何一侧偷偷回退默认值。
    # 未给出时各自按工程根目录解析：CLI test/regression 能读到项目级配置，且两个工程的
    # 配置确实不同时，no_new_findings 仍会以 config_changed(INCONCLUSIVE) 如实阻断。
    after_cfg = cfg if cfg is not None else _load_config_for_ir(
        after_ir, profile=profile, config_path=config_path
    )
    after_report = run_rules(after_ir, after_cfg)
    coverage = build_coverage(after_ir, after_cfg, after_report, profile=profile, config_path=config_path)
    runtime_before_snapshot = None
    if before_ir is not None:
        b_cfg = cfg if cfg is not None else _load_config_for_ir(
            before_ir, profile=profile, config_path=config_path
        )
        b_report = run_rules(before_ir, b_cfg)
        b_cov = build_coverage(before_ir, b_cfg, b_report, profile=profile, config_path=config_path)
        runtime_before_snapshot = build_semantic_snapshot(before_ir, b_cfg, b_report, b_cov)
    if baseline is not None:
        # v0.2.2 N-01：有存储基线时，断言真值只能是冻结的存储快照。
        # 运行时重算的 before 仅供诊断，绝不能用当前配置把它「认证」成新真值。
        stored = baseline.get("snapshot") if isinstance(baseline, dict) else None
        before_snapshot = stored if isinstance(stored, dict) else None
    else:
        # 仅无存储基线的旧 regression/API 兼容路径允许运行时 before 作真值；
        # 若调用方声明了外部摘要绑定，_check_baseline_trust 会实际校验该快照。
        before_snapshot = runtime_before_snapshot
    # P0-4：板登记统一含 PCB 文档 uuid / PCB 文档名 / 板 uuid，供准确解析板指定符。
    boards = [
        {"uuid": d.get("uuid"), "title": d.get("title"), "board_uuid": d.get("board_uuid")}
        for d in after_ir.get("pcb", {}).get("documents", [])
    ] or (before_snapshot or {}).get("boards") or []
    return {
        "after_ir": after_ir,
        "after_components": after_ir.get("pcb", {}).get("components", []),
        "after_pads": after_ir.get("pcb", {}).get("pads", []),
        "after_sch_components": after_ir.get("schematics", {}).get("components", []),
        "devices": after_ir.get("devices", {}),
        "bom": after_report.get("bom", []),
        "after_report": after_report,
        "coverage": coverage,
        "before_snapshot": before_snapshot,
        # 仅作诊断：运行时 before 的真值身份从不进入任何断言比较。
        "runtime_before_snapshot": runtime_before_snapshot,
        # 基线存储的冻结快照（未经当前显式配置重算）；仅供规则结果比较使用。
        "baseline_snapshot": (
            baseline.get("snapshot")
            if isinstance(baseline, dict) and isinstance(baseline.get("snapshot"), dict)
            else None
        ),
        "before_components": (before_snapshot or {}).get("components", []),
        "before_pads": (before_snapshot or {}).get("pads", []),
        "boards": boards,
        "cfg": after_cfg,
        "allowed_material_roots": allowed_material_roots,
    }


def run_design_tests(
    spec: dict[str, Any],
    after_ir: dict[str, Any],
    *,
    baseline: dict | None = None,
    before_ir: dict | None = None,
    cfg: dict | None = None,
    profile: str | None = None,
    config_path: str | None = None,
    baseline_path: str | Path | None = None,
    expected_baseline_sha256: str | None = None,
    expected_baseline_full_sha256: str | None = None,
    allowed_material_roots: list[str | Path] | None = None,
) -> dict[str, Any]:
    """执行声明式设计测试，返回结构化结果（含聚合状态与退出码）。"""
    ok, errors = validate_spec(spec)
    if not ok:
        return {
            "schema_version": "eprj3-doctor.design-test-result/v1",
            "overall_status": "ERROR",
            "exit_code": 2,
            "spec_errors": errors,
            "results": [],
            "counts": {"total": 0, "pass": 0, "fail": 0, "inconclusive": 0, "error": 0, "skip": 0},
        }
    ctx = _build_context(after_ir, baseline=baseline, before_ir=before_ir, cfg=cfg,
                         profile=profile, config_path=config_path,
                         allowed_material_roots=allowed_material_roots)
    # 基线完整性 + 绑定信任校验（评审 P0-1 / v0.2.2 N-01）：完整性/绑定错误必须阻断验收，
    # 返回 ERROR + 非零退出码，strict=false 也不得判 PASS。绝不修改/重生成基线。
    # 存储基线始终按自身快照与外部摘要校验；runtime before 仅在无存储基线的兼容路径
    # 担任真值，并在此处按调用方外部摘要实际校验。配置变化不能成为跳过校验的理由。
    binding = spec.get("baseline") or {}
    bound_sha = (expected_baseline_sha256 if expected_baseline_sha256 is not None
                 else binding.get("sha256"))
    bound_full_sha = (expected_baseline_full_sha256 if expected_baseline_full_sha256 is not None
                      else binding.get("full_sha256"))
    trust_errors, trust_info = _check_baseline_trust(
        baseline, ctx["runtime_before_snapshot"], bound_sha,
        before_ir_provided=before_ir is not None, expected_full_sha256=bound_full_sha,
    )
    # R3 P0 / v0.2.2 N-01：新增身份只在以下两种情形成立：
    # 1) 存储基线通过 verify_baseline_integrity 的独立外部 full 锚绑定；
    # 2) 无存储基线的兼容路径，调用方给出 full 锚且 runtime before 实际哈希匹配。
    # 其它情形（包括仅传 before_ir、仅 legacy 绑定或只改配置）采购锁定只能未决。
    runtime_full_bound = (
        baseline is None
        and before_ir is not None
        and isinstance(ctx["runtime_before_snapshot"], dict)
        and bound_full_sha is not None
        and trust_info.get("new_identity_externally_bound", False) is True
    )
    ctx["baseline_new_identity_trusted"] = bool(
        (baseline is not None and trust_info.get("new_identity_externally_bound", False) is True)
        or runtime_full_bound
    )
    ctx["baseline_has_new_identity"] = trust_info.get("has_new_identity_fields", False)
    if trust_errors:
        blocked = [
            _result(t, "ERROR", reason="baseline_integrity_blocked",
                    actual={"trust_errors": trust_errors},
                    suggestion="基线完整性/绑定校验失败，验收已阻断；请核对基线内容与绑定摘要（CI 可用 --expect-sha256 独立锚定）")
            for t in spec["tests"]
        ]
        return {
            "schema_version": "eprj3-doctor.design-test-result/v1",
            "overall_status": "ERROR",
            "exit_code": 2,
            "strict": bool(spec.get("strict")),
            "baseline_integrity": trust_info,
            "baseline_trust_errors": trust_errors,
            "baseline_warnings": trust_errors,
            "counts": {"total": len(blocked), "pass": 0, "fail": 0, "inconclusive": 0,
                       "error": len(blocked), "skip": 0},
            "coverage_status": ctx["coverage"].get("coverage_status"),
            "after_summary": ctx["after_report"].get("summary"),
            "results": blocked,
        }
    results: list[dict[str, Any]] = []
    for test in spec["tests"]:
        if test.get("skip"):
            results.append(_result(test, "SKIP", reason=str(test.get("skip_reason") or "explicitly_skipped")))
            continue
        assertion = test.get("assert")
        fn = _ASSERTION_FN.get(assertion)
        if fn is None:
            results.append(_result(test, "ERROR", reason="unsupported_assertion"))
            continue
        if assertion in _NEEDS_BASELINE and ctx["before_snapshot"] is None:
            results.append(_result(test, "INCONCLUSIVE", reason="baseline_required",
                                   suggestion="绑定基线（--baseline）或在 regression 模式提供 before 工程"))
            continue
        try:
            results.append(fn(test, ctx))
        except Exception as exc:  # 单条断言异常不影响其他独立断言
            results.append(_result(test, "ERROR", reason="assertion_exception",
                                   actual={"error": f"{type(exc).__name__}: {exc}"}))
    return _aggregate(results, strict=bool(spec.get("strict")),
                      baseline_warnings=[],
                      coverage=ctx["coverage"], after_report=ctx["after_report"])


def _check_baseline_trust(
    baseline: dict | None, runtime_before_snapshot: dict | None, bound_sha: str | None,
    *, before_ir_provided: bool, expected_full_sha256: str | None = None,
) -> tuple[list[str], dict[str, Any]]:
    """集中式基线信任校验：完整性（内容哈希 vs 登记值）+ 绑定（vs 外部预期摘要）。

    - 有存储基线：只校验并信任 `baseline["snapshot"]`（verify_baseline_integrity 同时核对
      内部登记摘要和调用方外部 legacy/full 绑定）。runtime before 仅作配置/结构诊断，
      绝不因配置变化改写真值，也不再拿它重算的结果替代存储快照。
    - 无存储基线（旧 regression/API 兼容）：runtime before 可作断言的 before 真值；
      调用方若声明 bound legacy/full，必须对该 runtime 快照实际重算哈希并比对，
      失败沿用旧错误名 `before_snapshot_binding_mismatch` /
      `before_snapshot_full_binding_mismatch`。
    - 任一绑定摘要存在，却没有可验证快照（无 baseline 且无 runtime before）→ 阻断。
    """
    errors: list[str] = []
    info: dict[str, Any] = {}
    if baseline is not None:
        integ = verify_baseline_integrity(baseline, expected_sha256=bound_sha,
                                          expected_full_sha256=expected_full_sha256)
        info["baseline_integrity"] = integ
        info["has_new_identity_fields"] = integ.get("has_new_identity_fields", False)
        info["new_identity_externally_bound"] = integ.get("new_identity_externally_bound", False)
        errors.extend(integ["errors"])
        stored = baseline.get("snapshot") if isinstance(baseline, dict) else None
        if isinstance(stored, dict) and isinstance(runtime_before_snapshot, dict):
            stored_cfg = (stored.get("config") or {}).get("config_sha256")
            runtime_cfg = (runtime_before_snapshot.get("config") or {}).get("config_sha256")
            if stored_cfg is not None and runtime_cfg is not None and stored_cfg != runtime_cfg:
                info["runtime_before_config_changed"] = True
                info["stored_config_sha256"] = stored_cfg
                info["runtime_before_config_sha256"] = runtime_cfg
                info["runtime_before_sha256"] = semantic_sha256(runtime_before_snapshot)
                info["runtime_before_full_sha256"] = full_semantic_sha256(runtime_before_snapshot)
        return errors, info

    runtime_verifiable = before_ir_provided and isinstance(runtime_before_snapshot, dict)
    if runtime_verifiable:
        if bound_sha is not None:
            actual = semantic_sha256(runtime_before_snapshot)
            info["before_snapshot_sha256"] = actual
            if actual != bound_sha:
                errors.append("before_snapshot_binding_mismatch")
        if expected_full_sha256 is not None:
            actual_full = full_semantic_sha256(runtime_before_snapshot)
            info["before_snapshot_full_sha256"] = actual_full
            if actual_full != expected_full_sha256:
                errors.append("before_snapshot_full_binding_mismatch")
            info["new_identity_externally_bound"] = (actual_full == expected_full_sha256)
        info["has_new_identity_fields"] = any(
            "effective_identity" in c or "pcb_uuid" in c
            for c in runtime_before_snapshot.get("components", []) if isinstance(c, dict)
        )
    elif bound_sha is not None or expected_full_sha256 is not None:
        errors.append("binding_without_verifiable_snapshot")
    return errors, info


def _aggregate(results, *, strict, baseline_warnings, coverage, after_report) -> dict[str, Any]:
    counts = Counter(r["status"] for r in results)
    total = len(results)
    executed = counts["PASS"] + counts["FAIL"] + counts["ERROR"] + counts["INCONCLUSIVE"]
    if counts["FAIL"]:
        overall, exit_code = "FAIL", 1
    elif counts["ERROR"]:
        overall, exit_code = "ERROR", (1 if strict else 3)
    elif counts["INCONCLUSIVE"]:
        overall, exit_code = "INCONCLUSIVE", (1 if strict else 3)
    elif executed == 0:
        # 全 SKIP：没有有效执行，仍是 INCONCLUSIVE；strict 下与其它 INCONCLUSIVE 一致退出 1。
        overall, exit_code = "INCONCLUSIVE", (1 if strict else 3)
    else:
        overall, exit_code = "PASS", 0
    return {
        "schema_version": "eprj3-doctor.design-test-result/v1",
        "overall_status": overall,
        "exit_code": exit_code,
        "strict": strict,
        "baseline_warnings": baseline_warnings,
        "counts": {
            "total": total, "pass": counts["PASS"], "fail": counts["FAIL"],
            "inconclusive": counts["INCONCLUSIVE"], "error": counts["ERROR"], "skip": counts["SKIP"],
        },
        "coverage_status": coverage.get("coverage_status"),
        "after_summary": after_report.get("summary"),
        "results": results,
    }


# ---------------------------------------------------------------------------
# 候选测试生成（一键模板 / Studio 可视化创建）
# ---------------------------------------------------------------------------

def generate_candidate_tests(
    ir: dict[str, Any], *, designators: list[str] | None = None,
    locks: list[str] | None = None, baseline_sha: str | None = None, baseline_file: str = "baseline.json",
    baseline_full_sha: str | None = None,
) -> dict[str, Any]:
    """从真实工程生成基础回归测试模板。locks 可选 position/footprint/value/no_delete。"""
    locks = locks or ["position", "no_delete"]
    comps = ir.get("pcb", {}).get("components", [])
    if designators:
        comps = [c for c in comps if c.get("designator") in designators]
    tests: list[dict[str, Any]] = []
    n = 0
    for c in comps:
        desig = c.get("designator")
        if not desig:
            continue
        if "position" in locks:
            n += 1
            tests.append({"id": f"T{n:03d}", "name": f"{desig} 位置保持不变", "assert": "position_unchanged",
                          "target": {"designator": desig}, "tolerance_mm": 0.05})
        if "footprint" in locks:
            n += 1
            tests.append({"id": f"T{n:03d}", "name": f"{desig} 封装保持不变", "assert": "footprint_unchanged",
                          "target": {"designator": desig}})
        if "value" in locks and c.get("value"):
            n += 1
            tests.append({"id": f"T{n:03d}", "name": f"{desig} 标称值保持不变", "assert": "component_value_equals",
                          "target": {"designator": desig}, "expected_value": c.get("value")})
    if "no_delete" in locks:
        n += 1
        tests.append({"id": f"T{n:03d}", "name": "不允许非预期删除器件", "assert": "no_unexpected_deletions"})
    n += 1
    tests.append({"id": f"T{n:03d}", "name": "禁止新增错误", "assert": "no_new_findings", "severity": ["error"]})
    spec: dict[str, Any] = {"schema_version": SPEC_SCHEMA, "project": ir.get("project", {}).get("name"), "tests": tests}
    if baseline_sha:
        spec["baseline"] = {"file": baseline_file, "sha256": baseline_sha}
        # R3 P0：自动生成的规格须携带新增身份的独立外部绑定（full_semantic_sha256），抗合法基线替换。
        if baseline_full_sha:
            spec["baseline"]["full_sha256"] = baseline_full_sha
    return spec
