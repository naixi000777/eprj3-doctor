"""RC3 M4：可信物料快照（本地、版本管理、哈希校验）。

不构建大规模器件数据库，不强制联网，不破坏离线核心。用户/CI 提供本地可信物料快照
（来源 URL、查询时间、厂商、型号、封装、阻值/容值、容差等），工具据此做确定性采购规格判定。
快照内容哈希校验：防止修改规格后静默改变验收结果。无充分可信来源 → INCONCLUSIVE；
已有权威证据表明不一致 → FAIL。不猜测 C 号/料号电气规格，不自动替换生产物料。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

SNAPSHOT_SCHEMA = "eprj3-doctor.material-snapshot/v1"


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


def load_snapshot(path: str | Path, *, expected_sha256: str | None = None) -> dict[str, Any]:
    """加载并校验快照哈希。expected_sha256 由调用方/CI 独立保管时强制比对（防篡改）。"""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != SNAPSHOT_SCHEMA:
        raise ValueError(f"物料快照 schema 不支持: {data.get('schema_version')}")
    parts, sources = data.get("parts", {}), data.get("sources", [])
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
                           design_value: Any, part: dict | None) -> dict[str, Any]:
    """权威物料规格判定（供 Studio/MCP/HTML 复用，与断言同语义）。

    返回 correspondence / value_match / overall（pass/fail/inconclusive）+ reason。
    """
    from .electrical_value import compare_electrical
    if part is None:
        return {"overall": "inconclusive", "reason": "no_trusted_source_for_supplier",
                "correspondence": "unknown", "value_match": "unknown"}
    correspondence = "unknown"
    if manufacturer and part.get("manufacturer_part"):
        correspondence = "match" if part["manufacturer_part"] == manufacturer else "mismatch"
    elif not manufacturer:
        correspondence = "missing"
    cat_dim = {"resistor": "resistance", "capacitor": "capacitance", "inductor": "inductance"}.get(part.get("category"))
    cmp = compare_electrical(part.get("value"), design_value, context_category=cat_dim)
    if cmp["status"] == "equal":
        value_match = "match"
    elif cmp["status"] in ("not_equal", "dimension_mismatch"):
        value_match = "mismatch"
    else:
        value_match = "uninterpretable"
    if correspondence == "mismatch":
        overall, reason = "fail", "supplier_manufacturer_mismatch"
    elif correspondence == "missing":
        overall, reason = "inconclusive", "manufacturer_part_missing"
    elif value_match == "mismatch":
        overall, reason = "fail", "material_dimension_mismatch" if cmp["status"] == "dimension_mismatch" else "material_value_mismatch"
    elif value_match == "uninterpretable":
        overall, reason = "inconclusive", "value_uninterpretable"
    else:
        overall, reason = "pass", "procurement_spec_matches_design"
    return {"overall": overall, "reason": reason, "correspondence": correspondence,
            "value_match": value_match, "compare_status": cmp["status"],
            "trusted_manufacturer_part": part.get("manufacturer_part"),
            "trusted_value": part.get("value"), "source_url": part.get("source_url"),
            "queried_at": part.get("queried_at")}
