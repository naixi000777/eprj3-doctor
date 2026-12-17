"""RC3 M4：可信物料快照（本地、版本管理、哈希校验）。

不构建大规模器件数据库，不强制联网，不破坏离线核心。用户/CI 提供本地可信物料快照
（来源 URL、查询时间、厂商、型号、封装、阻值/容值、容差等），工具据此做确定性采购规格判定。
快照内容哈希校验：防止修改规格后静默改变验收结果。无充分可信来源 → INCONCLUSIVE；
已有权威证据表明不一致 → FAIL。不猜测 C 号/料号电气规格，不自动替换生产物料。
"""

from __future__ import annotations

import hashlib
import json
import os
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

SNAPSHOT_SCHEMA = "eprj3-doctor.material-snapshot/v1"
SNAPSHOT_MAX_BYTES = 16 * 1024 * 1024
_CATEGORY_DIMENSION = {
    "resistor": "resistance", "resistance": "resistance",
    "capacitor": "capacitance", "capacitance": "capacitance",
    "inductor": "inductance", "inductance": "inductance",
}
_PHYSICAL_DIMENSIONS = frozenset({"resistance", "capacitance", "inductance"})


def _canonical(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def snapshot_sha256(parts: dict, sources: list) -> str:
    return hashlib.sha256(_canonical({"parts": parts, "sources": sources}).encode("utf-8")).hexdigest()


def build_snapshot(parts: dict[str, dict], sources: list[dict]) -> dict[str, Any]:
    """构造带内容哈希的可信物料快照。parts 以供应商编号（LCSC C 号）为键。"""
    return {
        "schema_version": SNAPSHOT_SCHEMA,
        "sources": sources,
        "parts": parts,
        "snapshot_sha256": snapshot_sha256(parts, sources),
    }


def _reject_constant(token: str) -> None:
    raise ValueError(f"物料快照不允许非有限 JSON 常量: {token}")


def _check_local_path(raw: str | Path) -> str:
    """在 resolve 之前拒绝 UNC、设备路径、空字节与非法类型。"""
    try:
        text = os.fspath(raw)
    except TypeError as exc:
        raise ValueError("物料快照路径必须是字符串或 Path") from exc
    if not isinstance(text, str) or not text.strip():
        raise ValueError("物料快照路径不能为空")
    if "\x00" in text:
        raise ValueError("物料快照路径含非法空字节")
    normalized = text.replace("\\", "/")
    # Windows UNC / 设备命名空间（\\server、//server、\\?\、\\.\、\??\）。
    if normalized.startswith("//") or normalized.startswith("/??/") or normalized.startswith("////"):
        raise ValueError("物料快照路径不允许 UNC 或设备路径")
    return text


def resolve_snapshot_path(path: str | Path, *, allowed_roots: Iterable[str | Path] | None = None) -> Path:
    """解析快照真实路径并按调用方允许根约束；符号链接按解析后的目标判定。"""
    raw = _check_local_path(path)
    target = Path(raw).resolve()
    if allowed_roots is not None:
        roots: list[Path] = []
        for root in allowed_roots:
            roots.append(Path(_check_local_path(root)).resolve())
        if not roots or not any(target.is_relative_to(root) for root in roots):
            raise ValueError("物料快照路径越界：不在允许的资源根目录内")
    return target


def load_snapshot(
    path: str | Path,
    *,
    expected_sha256: str | None = None,
    allowed_roots: Iterable[str | Path] | None = None,
    max_bytes: int = SNAPSHOT_MAX_BYTES,
) -> dict[str, Any]:
    """安全加载并校验快照哈希。

    路径先拒绝 UNC/设备路径，resolve 后按 allowed_roots（若提供）用
    Path.is_relative_to 判定；只读普通文件且有硬大小上限。顶层必须为对象，
    parts 为 ``{字符串: 对象}``、sources 为对象数组，拒绝 NaN/Infinity。
    expected_sha256 由调用方/CI 独立保管时强制比对（防篡改）。
    """
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
        raise ValueError("物料快照大小上限必须是正整数")
    target = resolve_snapshot_path(path, allowed_roots=allowed_roots)
    if not target.exists() or not target.is_file():
        raise ValueError("物料快照不存在或不是普通文件")
    with target.open("rb") as fh:
        raw = fh.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"物料快照超过大小上限 {max_bytes} 字节")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("物料快照必须是 UTF-8 JSON") from exc
    try:
        data = json.loads(text, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise ValueError(f"物料快照不是合法 JSON: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError("物料快照顶层必须是 JSON 对象")
    if data.get("schema_version") != SNAPSHOT_SCHEMA:
        raise ValueError(f"物料快照 schema 不支持: {data.get('schema_version')}")
    parts, sources = data.get("parts"), data.get("sources")
    if not isinstance(parts, dict) or not all(
        isinstance(key, str) and isinstance(value, dict) for key, value in parts.items()
    ):
        raise ValueError("物料快照 parts 必须是 {供应商编号: 对象} 映射")
    if not isinstance(sources, list) or not all(isinstance(item, dict) for item in sources):
        raise ValueError("物料快照 sources 必须是对象数组")
    recomputed = snapshot_sha256(parts, sources)
    if recomputed != data.get("snapshot_sha256"):
        raise ValueError("物料快照内容哈希不符（内容被改动）")
    if expected_sha256 is not None and recomputed != expected_sha256:
        raise ValueError("物料快照与调用方独立锚定的哈希不符")
    data["_verified_sha256"] = recomputed
    return data


def lookup_part(snapshot: dict[str, Any], supplier_part: str | None) -> dict | None:
    if not supplier_part:
        return None
    return (snapshot.get("parts") or {}).get(supplier_part)


def evaluate_material_spec(supplier: str | None, manufacturer: str | None,
                           design_value: Any, part: dict | None, *,
                           rel_tol: Decimal | float | str | None = None) -> dict[str, Any]:
    """权威物料规格判定（供 Studio/MCP/HTML 复用，与断言同语义）。

    返回 correspondence / value_match / overall（pass/fail/inconclusive）+ reason，
    以及规范化比较明细与 evidence。设计断言直接使用本函数，不得另写一套判定。

    可信性规则：
    - 可信快照缺少 manufacturer_part 键、值为 null 或空白串时，无法确认采购型号；
      设计侧有 MPN → INCONCLUSIVE / trusted_manufacturer_part_missing；
      设计侧无 MPN → INCONCLUSIVE / manufacturer_part_missing。
    - 只有双方 MPN 均存在且对应、物料值可解释且等于设计值，才可 PASS。
    - 任何缺失可信来源或设计侧证据不足均保持 INCONCLUSIVE，不把缺省当真值。
    - 双方值均无量纲且快照 category 缺失/未知时无法确认物理量纲：
      INCONCLUSIVE / material_dimension_unverified（数值 parse 相等也不得 PASS）。
      已知 category（resistor/capacitor/inductor）可把无量纲值解析到对应物理量纲；
      双方均有显式单位时，只有归一后属于同一已知物理量纲才可比较/通过。
    - 已知 category 且快照 value 自带显式物理单位时，该单位量纲必须与 category
      一致；如 resistor 10F/capacitor 10H/inductor 10F 属快照自相矛盾，返回
      INCONCLUSIVE / snapshot_semantic_inconsistency，不能据其 PASS（也不当作
      权威 FAIL）。未识别单位仍按原语义保守返回 uninterpretable。
    """
    from .electrical_value import compare_electrical
    if not isinstance(part, dict):
        return {"overall": "inconclusive", "reason": "no_trusted_source_for_supplier",
                "correspondence": "unknown", "value_match": "unknown",
                "compare_status": None, "supplier_part": supplier,
                "design_manufacturer_part": manufacturer, "design_value": design_value,
                "trusted_manufacturer_part": None, "trusted_value": None,
                "source_url": None, "queried_at": None,
                "design_dimension": None, "material_dimension": None, "evidence": []}

    def _present(value: Any) -> bool:
        if value is None:
            return False
        if isinstance(value, str):
            return value.strip() != ""
        return True

    raw_trusted_mpn = part.get("manufacturer_part")
    trusted_mpn_present = _present(raw_trusted_mpn)
    trusted_mpn = raw_trusted_mpn.strip() if isinstance(raw_trusted_mpn, str) and trusted_mpn_present else (
        raw_trusted_mpn if trusted_mpn_present else None
    )
    design_mpn_present = _present(manufacturer)
    trusted_value = part.get("value")
    source_url = part.get("source_url")
    queried_at = part.get("queried_at")

    correspondence = "unknown"
    if design_mpn_present and trusted_mpn_present:
        correspondence = (
            "match" if str(manufacturer).strip() == str(trusted_mpn).strip() else "mismatch"
        )
    elif not design_mpn_present:
        correspondence = "missing"
    category = part.get("category")
    cat_dim = _CATEGORY_DIMENSION.get(category.strip().lower()) if isinstance(category, str) else None
    cmp = compare_electrical(trusted_value, design_value, context_category=cat_dim, rel_tol=rel_tol)
    material_dimension = cmp["expected"].get("resolved_dimension", cmp["expected"]["dimension"])
    design_dimension = cmp["actual"].get("resolved_dimension", cmp["actual"]["dimension"])
    # 快照内 category 是可信记录自身声明的器件类别；value 的显式单位若指向另一已知
    # 物理量纲，则证据自相矛盾，既不能凭数值/类别上下文 PASS，也不把矛盾快照当作
    # 权威物料规格去 FAIL 设计。解析/比较始终针对原始不可变 parts，不改写缓存或哈希。
    snapshot_inconsistency = bool(
        cat_dim is not None
        and cmp["expected"].get("explicit_unit") is True
        and material_dimension in _PHYSICAL_DIMENSIONS
        and material_dimension != cat_dim
    )
    # 无量纲只表示“只有倍率/纯数”，并未证明物料与设计值具有同一物理量纲。
    # category 未知时即使 10000 == 10k 也不能把纯数比较当作阻容感规格一致。
    dimension_unverified = (
        cmp["status"] in ("equal", "not_equal")
        and material_dimension == "dimensionless"
        and design_dimension == "dimensionless"
    )
    if snapshot_inconsistency:
        value_match = "uninterpretable"
    elif dimension_unverified:
        value_match = "uninterpretable"
    elif cmp["status"] == "equal":
        value_match = "match"
    elif cmp["status"] in ("not_equal", "dimension_mismatch"):
        value_match = "mismatch"
    else:
        value_match = "uninterpretable"
    if snapshot_inconsistency:
        overall, reason = "inconclusive", "snapshot_semantic_inconsistency"
    elif correspondence == "mismatch":
        overall, reason = "fail", "supplier_manufacturer_mismatch"
    elif not design_mpn_present:
        overall, reason = "inconclusive", "manufacturer_part_missing"
    elif not trusted_mpn_present:
        overall, reason = "inconclusive", "trusted_manufacturer_part_missing"
    elif dimension_unverified:
        overall, reason = "inconclusive", "material_dimension_unverified"
    elif value_match == "mismatch":
        overall, reason = "fail", "material_dimension_mismatch" if cmp["status"] == "dimension_mismatch" else "material_value_mismatch"
    elif value_match == "uninterpretable":
        overall, reason = "inconclusive", "value_uninterpretable"
    else:
        overall, reason = "pass", "procurement_spec_matches_design"
    evidence = [{
        "kind": "material_spec", "supplier_part": supplier,
        "trusted_manufacturer_part": trusted_mpn, "trusted_value": trusted_value,
        "source_url": source_url, "queried_at": queried_at,
    }]
    return {"overall": overall, "reason": reason, "correspondence": correspondence,
            "value_match": value_match, "compare_status": cmp["status"],
            "supplier_part": supplier, "design_manufacturer_part": manufacturer,
            "design_value": design_value, "trusted_manufacturer_part": trusted_mpn,
            "trusted_value": trusted_value, "source_url": source_url,
            "queried_at": queried_at, "design_dimension": design_dimension,
            "material_dimension": material_dimension, "evidence": evidence}
