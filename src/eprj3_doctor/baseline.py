"""RC3 工程基线：语义快照 + 原始文件哈希 + 语义指纹。

设计原则（见 docs/rc3/BASELINE_FORMAT.md）：
- 基线保存真实电气/几何语义，剔除绝对路径、行号、时间戳等易变噪声，
  保证跨目录、跨机器可复现。
- 语义哈希（semantic_sha256）与原始文件哈希（source.file_hashes / project_tree_sha256）
  分离：前者锚定设计语义，后者锚定字节内容。
- 基线生成（create）与验收（design_tests）是不同操作；本模块只读工程、只写基线文件。
- 不自动认定历史工程的所有设计决策都正确——基线只是「当时的样子」，不是「正确」。

信任锚点说明：spec.baseline.sha256 由调用方/CI 独立保管才有防篡改意义；
同一文件内可同时修改的哈希只能检测「基线被单独改动」，不构成防篡改证明。
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .coverage import build_coverage
from .fix_contract import finding_fid
from .project_parser import parse_eprj3_project
from .rules import run_rules
from .rules_config import load_rules_config

BASELINE_SCHEMA = "eprj3-doctor.baseline/v1"          # 旧版（legacy 语义哈希，不含有效采购身份）
BASELINE_SCHEMA_V2 = "eprj3-doctor.baseline/v2"        # 新版（完整语义哈希覆盖 effective_identity/pcb_uuid）
SUPPORTED_BASELINE_SCHEMAS = (BASELINE_SCHEMA, BASELINE_SCHEMA_V2)

# 语义快照中剔除的易变字段（绝对路径 / 行号），保证跨目录跨机器可复现。
_VOLATILE = {"file", "line", "root_dir", "index_file"}

# 已知能力边界（随基线一并披露，避免把未覆盖当通过）。
KNOWN_LIMITS = [
    "板框曲线/贝塞尔轮廓标记为 curve/unknown，board_outline_unchanged 对其返回 INCONCLUSIVE",
    "原理图连通性为受保护子集（sch_electrical_guard），非完整网表等价",
    "铺铜/REGION/POUR 等未建模对象不参与语义快照",
    "基线不判定历史设计决策正确性，仅冻结当时语义",
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


# P0-3：新增组件投影字段（有效采购身份 / PCB 文档 uuid）。这些字段**不参与** legacy semantic_sha256
# （见 semantic_sha256），以保持冻结 RC3/旧基线哈希与独立信任锚逐字不变；有效身份另由
# effective_identity_sha256 锚定。旧基线缺这些字段时采购锁定返回未决并提示迁移。
_NEW_COMPONENT_FIELDS = ("effective_identity", "pcb_uuid")


def _project_component(c: dict[str, Any], devices: dict[str, Any] | None = None) -> dict[str, Any]:
    from .material_identity import resolve_component_identity
    eff = resolve_component_identity(c, devices or {})["effective_identity"]
    return {
        "id": c.get("id"),
        "board_uuid": c.get("board_uuid"),
        "pcb": c.get("pcb"),
        "designator": c.get("designator"),
        "name": c.get("name"),
        "device_uuid": c.get("device_uuid"),
        "footprint_uuid": c.get("footprint_uuid"),
        "footprint_title": c.get("footprint_title"),
        "layer_id": c.get("layer_id"),
        "x_mm": c.get("x_mm"),
        "y_mm": c.get("y_mm"),
        "angle": c.get("angle"),
        "value": c.get("value"),
        "manufacturer_part": c.get("manufacturer_part"),
        "supplier_part": c.get("supplier_part"),
        "attrs": c.get("attrs") or {},
        # 新增（不入 legacy 哈希）：
        "pcb_uuid": c.get("pcb_uuid"),
        "effective_identity": eff,
    }


def _project_pad(p: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": p.get("id"),
        "component_id": p.get("component_id"),
        "component_designator": p.get("component_designator"),
        "num": p.get("num"),
        "net_name": p.get("net_name"),
        "layer_id": p.get("layer_id"),
        "pad_type": p.get("pad_type"),
        "shape": p.get("shape"),
        "plated": p.get("plated"),
        "center_x_mm": p.get("center_x_mm"),
        "center_y_mm": p.get("center_y_mm"),
        "width_mm": p.get("width_mm"),
        "height_mm": p.get("height_mm"),
        "hole_width_mm": p.get("hole_width_mm"),
        "hole_height_mm": p.get("hole_height_mm"),
        # 原生 POLYGON 几何：与 width/height 同等参与语义锁定与回归比较。
        "geometry_type": p.get("geometry_type"),
        "raw_path": p.get("raw_path"),
        "polygon_points_mil": p.get("polygon_points_mil"),
        "polygon_points_mm": p.get("polygon_points_mm"),
        "circle_mil": p.get("circle_mil"),
        "circle_mm": p.get("circle_mm"),
        "bbox_mil": p.get("bbox_mil"),
        "bbox_mm": p.get("bbox_mm"),
        "closed": p.get("closed"),
    }


def _project_track(t: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": t.get("id"),
        "type": t.get("type"),
        "pcb": t.get("pcb"),
        "net_name": t.get("net_name"),
        "layer_id": t.get("layer_id"),
        "start_x_mm": t.get("start_x_mm"),
        "start_y_mm": t.get("start_y_mm"),
        "end_x_mm": t.get("end_x_mm"),
        "end_y_mm": t.get("end_y_mm"),
        "width_mm": t.get("width_mm"),
        "angle": t.get("angle"),
        "center_x_mm": t.get("center_x_mm"),
        "center_y_mm": t.get("center_y_mm"),
        "hole_diameter_mm": t.get("hole_diameter_mm"),
        "via_diameter_mm": t.get("via_diameter_mm"),
    }


def _project_outline(o: dict[str, Any]) -> dict[str, Any]:
    out = {
        "id": o.get("id"),
        "pcb": o.get("pcb"),
        "min_x_mm": o.get("min_x_mm"),
        "min_y_mm": o.get("min_y_mm"),
        "max_x_mm": o.get("max_x_mm"),
        "max_y_mm": o.get("max_y_mm"),
        "merged": o.get("merged", False),
        "fragment_count": o.get("fragment_count", 1),
        "geometry": o.get("geometry"),
    }
    if o.get("fragments"):
        out["fragments"] = [
            {"id": f.get("id"), "geometry": f.get("geometry"),
             "min_x_mm": f.get("min_x_mm"), "min_y_mm": f.get("min_y_mm"),
             "max_x_mm": f.get("max_x_mm"), "max_y_mm": f.get("max_y_mm")}
            for f in o["fragments"]
        ]
    return out


def _project_silk(s: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": s.get("id"),
        "pcb": s.get("pcb"),
        "layer_id": s.get("layer_id"),
        "text": s.get("text"),
        "component_designator": s.get("component_designator"),
        "x_mm": s.get("x_mm"),
        "y_mm": s.get("y_mm"),
        "min_x_mm": s.get("min_x_mm"),
        "min_y_mm": s.get("min_y_mm"),
        "max_x_mm": s.get("max_x_mm"),
        "max_y_mm": s.get("max_y_mm"),
    }


def build_semantic_snapshot(
    ir: dict[str, Any], cfg: dict[str, Any], report: dict[str, Any], coverage: dict[str, Any]
) -> dict[str, Any]:
    """从 IR + 配置 + 体检报告构建确定性语义快照（已剔除易变噪声）。"""
    pcb = ir.get("pcb", {})
    boards = []
    for doc in pcb.get("documents", []):
        boards.append({"uuid": doc.get("uuid"), "title": doc.get("title"),
                       "board_uuid": doc.get("board_uuid"), "kind": "pcb"})
    ec = coverage.get("effective_config", {})
    rules_status = coverage.get("rules", {})
    enabled = sorted(k for k, v in rules_status.items() if (v or {}).get("status") == "executed")
    disabled = sorted(k for k, v in rules_status.items() if (v or {}).get("status") in ("disabled", "na"))
    return {
        "components": sorted((_project_component(c, ir.get("devices", {})) for c in pcb.get("components", [])),
                             key=lambda c: str(c.get("id"))),
        "pads": sorted((_project_pad(p) for p in pcb.get("pads", [])), key=lambda p: str(p.get("id"))),
        "tracks": sorted((_project_track(t) for t in pcb.get("tracks", [])), key=lambda t: str(t.get("id"))),
        "outlines": sorted((_project_outline(o) for o in pcb.get("board_outlines", [])),
                           key=lambda o: str(o.get("id"))),
        "silkscreens": sorted((_project_silk(s) for s in pcb.get("silkscreens", [])),
                              key=lambda s: str(s.get("id"))),
        "nets": sorted(ir.get("nets", []), key=lambda n: str(n.get("name"))),
        "boards": sorted(boards, key=lambda b: str(b.get("uuid"))),
        "bom": report.get("bom", []),
        # 体检 finding 稳定指纹（供 no_new_findings 跨快照对齐，不含行号/中文 message）。
        "findings": sorted(
            (
                {
                    "fid": finding_fid(f),
                    "rule_id": f.get("rule_id"),
                    "severity": f.get("severity"),
                    "designator": f.get("designator"),
                }
                for f in report.get("findings", [])
            ),
            key=lambda x: x["fid"],
        ),
        "config": {
            "config_sha256": ec.get("sha256"),
            "profile": ec.get("profile"),
            "enabled_rules": enabled,
            "disabled_rules": disabled,
        },
        "coverage": {
            "coverage_status": coverage.get("coverage_status"),
            "documents_parsed": coverage.get("documents_parsed"),
            "records_recognized": coverage.get("records_recognized"),
            "unknown_record_types": coverage.get("unknown_record_types", {}),
            "skipped_objects_count": coverage.get("skipped_objects_count"),
        },
        "limits": list(KNOWN_LIMITS),
    }


def semantic_sha256(snapshot: dict[str, Any]) -> str:
    """语义哈希（legacy 兼容）：剔除 P0-3 新增组件字段（effective_identity/pcb_uuid），
    保证冻结 RC3 与旧基线的 semantic_sha256 逐字不变、独立信任锚不被破坏。
    新增有效采购身份由 effective_identity_sha256 单独锚定（见 create_baseline）。"""
    legacy = dict(snapshot)
    comps = snapshot.get("components")
    if isinstance(comps, list):
        legacy["components"] = [
            {k: v for k, v in c.items() if k not in _NEW_COMPONENT_FIELDS}
            for c in comps if isinstance(c, dict)
        ]
    return _sha256_text(_canonical(legacy))


def effective_identity_sha256(snapshot: dict[str, Any]) -> str:
    """P0-3：有效采购身份独立锚（覆盖 legacy 哈希未覆盖的新字段，防篡改）。"""
    effs = sorted(
        ({"id": c.get("id"), "board_uuid": c.get("board_uuid"),
          "effective_identity": c.get("effective_identity")}
         for c in snapshot.get("components", []) if isinstance(c, dict)),
        key=lambda x: str(x.get("id")),
    )
    return _sha256_text(_canonical(effs))


def full_semantic_sha256(snapshot: dict[str, Any]) -> str:
    """R3 P0：版本化完整语义哈希——覆盖完整快照（含 effective_identity、pcb_uuid 等全部新增判定字段）。

    与 legacy semantic_sha256（剔除新字段）互补：legacy 保持冻结 RC3/旧规格信任锚逐字不变；
    full 覆盖所有参与新增可信判定的数据，必须由独立外部规格/CI 指纹绑定（防合法基线替换）。
    """
    return _sha256_text(_canonical(snapshot))


def _snapshot_has_new_identity(snapshot: Any) -> bool:
    """快照是否含新增身份字段（effective_identity / pcb_uuid），用于反降级检测。"""
    if not isinstance(snapshot, dict):
        return False
    for c in snapshot.get("components", []) or []:
        if isinstance(c, dict) and ("effective_identity" in c or "pcb_uuid" in c):
            return True
    return False


# 基线快照必备字段（缺失视为结构不合法）。
_REQUIRED_SNAPSHOT_FIELDS = ("components", "pads", "tracks", "outlines", "nets", "config")


def verify_baseline_integrity(
    baseline: Any, *, expected_sha256: str | None = None,
    expected_full_sha256: str | None = None,
) -> dict[str, Any]:
    """集中式基线完整性 + 绑定信任校验（Studio/CLI/MCP/HTML 共用同一逻辑）。

    区分三层（R3 P0）：
    - 内部完整性：legacy semantic_sha256 与 full_semantic_sha256/effective_identity_sha256
      对实际 snapshot 重算须等于登记值（检测篡改但保留旧摘要）。
    - 外部受信任绑定：legacy 须等于规格/CI 独立持有的 expected_sha256；新增身份须等于独立持有的
      expected_full_sha256（覆盖 effective_identity/pcb_uuid）。**仅文件内部摘要不足以抗替换**——
      合法基线替换/删摘要/重算内部摘要都必须被独立外部锚阻断。
    - 旧版兼容与反降级：v1 旧基线按 legacy 校验；含新增身份字段却无任何保护登记 → 反降级报错。

    返回含 ok/errors/recomputed_sha256/recomputed_full_sha256/has_new_identity_fields/
    new_identity_externally_bound 等。绝不修改或重生成基线。
    """
    import re as _re

    def _is_sha(x: Any) -> bool:
        return isinstance(x, str) and bool(_re.fullmatch(r"[0-9a-f]{64}", x))

    errors: list[str] = []
    recomputed: str | None = None
    recomputed_full: str | None = None
    registered: Any = None
    has_new = False
    if not isinstance(baseline, dict):
        return {"ok": False, "errors": ["baseline_not_object"],
                "recomputed_sha256": None, "registered_sha256": None, "expected_sha256": expected_sha256,
                "has_new_identity_fields": False, "new_identity_externally_bound": False}
    schema = baseline.get("schema_version")
    if schema not in SUPPORTED_BASELINE_SCHEMAS:
        errors.append("unsupported_schema_version")
    registered = baseline.get("semantic_sha256")
    snap = baseline.get("snapshot")
    if not isinstance(snap, dict):
        errors.append("missing_snapshot")
    else:
        for k in _REQUIRED_SNAPSHOT_FIELDS:
            if k not in snap:
                errors.append(f"missing_snapshot_field:{k}")
        recomputed = semantic_sha256(snap)
        if not _is_sha(registered):
            errors.append("invalid_registered_sha256")
        elif recomputed != registered:
            errors.append("baseline_content_hash_mismatch")
        has_new = _snapshot_has_new_identity(snap)
        recomputed_full = full_semantic_sha256(snap)
        eff_registered = baseline.get("effective_identity_sha256")
        full_registered = baseline.get("full_semantic_sha256")
        # 内部完整性：新增身份摘要（若登记）须与重算一致。
        if eff_registered is not None:
            if not _is_sha(eff_registered):
                errors.append("invalid_effective_identity_sha256")
            elif effective_identity_sha256(snap) != eff_registered:
                errors.append("effective_identity_hash_mismatch")
        if full_registered is not None:
            if not _is_sha(full_registered):
                errors.append("invalid_full_semantic_sha256")
            elif recomputed_full != full_registered:
                errors.append("full_semantic_hash_mismatch")
        # v2 必须登记完整语义哈希；含新增字段却无任何保护登记 → 反降级（禁止删摘要/降级绕过）。
        if schema == BASELINE_SCHEMA_V2 and full_registered is None:
            errors.append("missing_full_semantic_sha256")
        if has_new and schema == BASELINE_SCHEMA and eff_registered is None and full_registered is None:
            errors.append("new_identity_fields_unprotected")
    # 外部 legacy 绑定。
    if expected_sha256 is not None:
        if not _is_sha(expected_sha256):
            errors.append("invalid_expected_sha256")
        elif recomputed is None or recomputed != expected_sha256:
            errors.append("binding_sha256_mismatch")
    # 外部新增身份绑定（独立锚，抗合法基线替换/删摘要/重算内部摘要）。
    new_bound = False
    if expected_full_sha256 is not None:
        if not _is_sha(expected_full_sha256):
            errors.append("invalid_expected_full_sha256")
        elif not has_new:
            errors.append("full_anchor_requires_new_baseline")
        elif recomputed_full is None or recomputed_full != expected_full_sha256:
            errors.append("full_binding_sha256_mismatch")
        else:
            new_bound = True
    return {
        "ok": not errors,
        "errors": errors,
        "recomputed_sha256": recomputed,
        "registered_sha256": registered,
        "expected_sha256": expected_sha256,
        "recomputed_full_sha256": recomputed_full,
        "registered_full_sha256": baseline.get("full_semantic_sha256"),
        "expected_full_sha256": expected_full_sha256,
        "has_new_identity_fields": has_new,
        "new_identity_externally_bound": new_bound,
    }


def _file_hashes(project_dir: Path, ir: dict[str, Any]) -> dict[str, str]:
    """对工程源文件（索引 + sch/pcb/panel）计算相对路径 → sha256。"""
    hashes: dict[str, str] = {}
    files = ir.get("project", {}).get("files", {})
    rels: list[str] = []
    for group in files.values():
        rels.extend(group)
    # 索引文件
    idx = ir.get("project", {}).get("index_file")
    if idx:
        try:
            rels.append(str(Path(idx).relative_to(project_dir)).replace("\\", "/"))
        except ValueError:
            pass
    for rel in sorted(set(rels)):
        # 统一正斜杠相对路径，保证跨平台（Windows/POSIX）project_tree_sha256 一致。
        rel_norm = rel.replace("\\", "/")
        fp = project_dir / rel_norm
        if fp.is_file():
            hashes[rel_norm] = hashlib.sha256(fp.read_bytes()).hexdigest()
    return hashes


def create_baseline(
    project_path: str | Path,
    *,
    profile: str | None = None,
    config_path: str | Path | None = None,
) -> dict[str, Any]:
    """解析工程并生成基线字典（不写文件；写文件由 CLI 负责）。"""
    parsed = parse_eprj3_project(project_path)
    ir = parsed.to_dict()
    cfg = load_rules_config(config_path, profile=profile, project_dir=parsed.project_dir)
    report = run_rules(ir, cfg)
    coverage = build_coverage(ir, cfg, report, profile=profile, config_path=config_path)
    snapshot = build_semantic_snapshot(ir, cfg, report, coverage)
    file_hashes = _file_hashes(parsed.project_dir, ir)
    tree_hash = _sha256_text(_canonical(sorted(file_hashes.items())))
    boards = [{"uuid": b.get("uuid"), "title": b.get("title"), "board_uuid": b.get("board_uuid")}
              for b in snapshot["boards"]]
    return {
        "schema_version": BASELINE_SCHEMA_V2,
        "tool_version": __version__,
        "created_at": _utc_now_iso(),
        "project": {
            "name": ir.get("project", {}).get("name"),
            "boards": boards,
            "files": ir.get("project", {}).get("files", {}),
        },
        "source": {"project_tree_sha256": tree_hash, "file_hashes": file_hashes},
        # legacy 语义哈希（剔除新字段）：保持冻结 RC3/旧规格信任锚逐字兼容。
        "semantic_sha256": semantic_sha256(snapshot),
        # R3 P0：完整语义哈希（覆盖 effective_identity/pcb_uuid），须由独立外部规格/CI 绑定。
        "full_semantic_sha256": full_semantic_sha256(snapshot),
        # P0-3：有效采购身份独立锚（保留兼容）。
        "effective_identity_sha256": effective_identity_sha256(snapshot),
        "snapshot": snapshot,
    }


def load_baseline(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") not in SUPPORTED_BASELINE_SCHEMAS:
        raise ValueError(f"不是有效的基线文件（schema_version 应为 {SUPPORTED_BASELINE_SCHEMAS}）: {path}")
    return data


def inspect_baseline(path: str | Path) -> dict[str, Any]:
    """返回基线摘要（不含完整快照），供 CLI inspect 与 Studio 展示。"""
    b = load_baseline(path)
    snap = b.get("snapshot", {})
    return {
        "schema_version": b.get("schema_version"),
        "tool_version": b.get("tool_version"),
        "created_at": b.get("created_at"),
        "project": b.get("project"),
        "semantic_sha256": b.get("semantic_sha256"),
        "source": b.get("source"),
        "counts": {
            "components": len(snap.get("components", [])),
            "pads": len(snap.get("pads", [])),
            "tracks": len(snap.get("tracks", [])),
            "outlines": len(snap.get("outlines", [])),
            "silkscreens": len(snap.get("silkscreens", [])),
            "nets": len(snap.get("nets", [])),
        },
        "config": snap.get("config"),
        "coverage": snap.get("coverage"),
        "limits": snap.get("limits"),
    }
