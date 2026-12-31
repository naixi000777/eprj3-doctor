"""`.eprj3` 文件夹工程解析与结构化中间 JSON 生成模块。"""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .log_parser import DocumentSection, parse_log_file
from .pad_geometry import analyze_pad_path
from .units import pcb_to_mil, pcb_to_mm, poured_to_mm, safe_float, sch_to_mil, sch_to_mm


# 单次解析期间收集的 warning 级降级记录（畸形数值字段、碎片板框合并等）。
# 在 parse_eprj3_project 入口清空，结束时写入 data["parse_warnings"]。
_PARSE_WARNINGS: list[dict[str, Any]] = []

# 单次解析期间收集的「被跳过/降级对象」披露记录（畸形数值降级、非法板框路径、
# 碎片合并、deleted/orphan 文档等）。入口清空，结束时写入 data["parse_stats"]["skipped_objects"]。
_PARSE_SKIPPED: list[dict[str, Any]] = []

# 当前正在处理的对象上下文（file/line/object_id），供 _f 在降级时给 skipped_objects 定位。
# 与 _PARSE_WARNINGS 一样是单线程解析期的模块级状态，入口清空。
_PARSE_CONTEXT: dict[str, Any] = {}

# 已知记录类型集合：官方 format-skill 的 ESchDataType / EPcbDataType / EPanelDataType
# 枚举 + 协议控制记录（DOCHEAD/EDIT_HEAD/DELETE_DOC/ELE_PLACEHOLDER）+ 各文档域原语
# （BLOB/FONT/UNIVERSAL 等）+ 解析器显式处理的历史网络标记（NETLABEL/PORT）+ 旧别名。
# records_recognized 统计 type 归一化后落在本集合的记录行；其余计入 unknown_record_types。
KNOWN_RECORD_TYPES: frozenset[str] = frozenset(
    {
        # 协议 / 最终一致性控制记录
        "DOCHEAD", "EDIT_HEAD", "DELETE_DOC", "ELE_PLACEHOLDER",
        # ESchDataType（官方 e-sch-data-type）
        "META", "CANVAS", "GROUP", "ATTR", "LINE", "WIRE", "BUS", "TEXT", "POLY",
        "CIRCLE", "ARC", "BUSENTRY", "RECT", "MASK_REGION", "PIN", "OBJ", "COMPONENT",
        "PART", "ELLIPSE", "BEZIER", "TABLE", "NG_SETTING",
        # EPcbDataType 增量（官方 e-pcb-data-type）
        "D3_ATTRIBUTE", "LAYER", "LAYER_3D", "LAYER_PHYS", "ACTIVE_LAYER", "PARTITION",
        "NET", "PRIMITIVE", "SILK_OPTS", "PREFERENCE", "VIA", "PAD", "EQLEN_GRP",
        "FILL", "LAYER_FILL", "REGION", "POUR", "POURED", "IMAGE", "TEARDROP",
        "FPC_FILL", "SHELL", "CREASE", "SHELLCUT", "SHELL_ENTITY", "BOSS", "STRING",
        "DIMENSION", "PAD_NET", "FOOTPRINT_NET", "RULE_TEMPLATE", "RULE",
        "RULE_SELECTOR", "PANELIZE", "BOARD", "X_NET", "X_NET_GROUP",
        # EPanelDataType 增量
        "AUXLINE",
        # 其它文档域原语（SYMBOL/FOOTPRINT/DEVICE/PANEL/CONFIG/SIMULATION 等）
        "BLOB", "FONT", "UNIVERSAL", "DIFFERENTIAL_PAIR", "EQL_NET_GRP", "NET_CLASS",
        "PANELIZE_SIDE", "PANELIZE_STAMP",
        # 解析器显式处理的原理图网络标记（历史 / 兼容类型）
        "NETLABEL", "PORT",
        # 记录类型旧别名（log_parser.normalize_record_type 归一化前的名字）
        "X_SIGNALS", "X_SIGNAL_GROUP", "X_SIGNALS_GROUP",
    }
)


def _f(value: Any, default: float = 0.0) -> float:
    """容错数值读取：替代裸 float()，畸形/缺失字段降级而非崩溃，并记录 warning。

    降级发生时额外向 _PARSE_SKIPPED 追加一条带当前对象上下文（file/line/object_id）
    的披露记录，供覆盖率统计如实反映「哪些对象因畸形字段被降级处理」。
    """
    before = len(_PARSE_WARNINGS)
    result = safe_float(value, default, warn=_PARSE_WARNINGS)
    if len(_PARSE_WARNINGS) > before:
        _PARSE_SKIPPED.append(
            {
                "reason": "malformed_numeric_field_degraded",
                "file": _PARSE_CONTEXT.get("file"),
                "line": _PARSE_CONTEXT.get("line"),
                "object_id": _PARSE_CONTEXT.get("object_id"),
            }
        )
    return result


def _is_number(value: Any) -> bool:
    """判断 path 参数是否为可用有限数值（int/float/数值字符串，排除布尔）。"""
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    if isinstance(value, str):
        try:
            return math.isfinite(float(value.strip()))
        except ValueError:
            return False
    return False


@dataclass(slots=True)
class ParsedProject:
    """解析后的 `.eprj3` 工程中间模型。"""

    project_dir: Path
    index_file: Path
    index_data: dict[str, Any]
    source_files: list[Path] = field(default_factory=list)
    config_files: list[Path] = field(default_factory=list)
    variant_files: list[Path] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """返回可直接序列化为 JSON 的结构化字典。"""
        return self.data

    def dumps(self, indent: int = 2) -> str:
        """序列化为 UTF-8 JSON 字符串。"""
        return json.dumps(self.data, ensure_ascii=False, indent=indent)


def _find_index_file(project_dir: Path) -> Path:
    """在工程根目录查找 `.eprj3` 索引文件。"""
    candidates = sorted(project_dir.glob("*.eprj3"))
    if not candidates:
        raise FileNotFoundError(f"未在目录中找到 .eprj3 索引文件: {project_dir}")
    preferred = project_dir / f"{project_dir.name}.eprj3"
    return preferred if preferred in candidates else candidates[0]


def _parse_json_list_id(raw_id: str) -> list[Any] | None:
    """解析如 '["NET","VCC"]' 的复合 ID。"""
    if not raw_id.startswith("["):
        return None
    try:
        val = json.loads(raw_id)
        return val if isinstance(val, list) else None
    except json.JSONDecodeError:
        return None


def _index_attrs_by_parent(section: DocumentSection) -> dict[str, dict[str, Any]]:
    """按 parentId 聚合当前文档段内有效的 ATTR 键值对。"""
    result: dict[str, dict[str, Any]] = {}
    for atom in section.active_atoms("ATTR"):
        if not isinstance(atom.data, dict):
            continue
        parent_id = atom.data.get("parentId")
        key = atom.data.get("key")
        if isinstance(parent_id, str) and isinstance(key, str):
            result.setdefault(parent_id, {})[key] = atom.data.get("value")
    return result


def _rel_path(fpath: Path, project_dir: Path) -> str:
    """返回统一正斜杠相对路径。"""
    return str(fpath.relative_to(project_dir)).replace("\\", "/")


def _parse_device_name_attr(raw_val: Any) -> tuple[str, str]:
    """从 attrs.DeviceName 解析 (device_uuid, device_name)。"""
    if isinstance(raw_val, str) and raw_val.startswith("{"):
        try:
            obj = json.loads(raw_val)
            if isinstance(obj, dict):
                return str(obj.get("uuid") or ""), str(obj.get("name") or "")
        except json.JSONDecodeError:
            pass
    return "", ""


def _transform_local_point(
    local_x: float, local_y: float, origin_x: float, origin_y: float, angle_deg: float
) -> tuple[float, float]:
    """将封装局部坐标绕原点逆时针旋转 angle_deg 并平移到 PCB 坐标。"""
    rad = math.radians(angle_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    rx = local_x * cos_a - local_y * sin_a
    ry = local_x * sin_a + local_y * cos_a
    return origin_x + rx, origin_y + ry


def parse_eprj3_project(project_path: str | Path) -> ParsedProject:
    """离线解析完整 `.eprj3` 工程目录，输出结构化中间模型。"""
    _PARSE_WARNINGS.clear()
    _PARSE_SKIPPED.clear()
    _PARSE_CONTEXT.clear()
    path = Path(project_path).resolve()
    if path.is_file() and path.suffix.lower() == ".eprj3":
        index_file = path
        project_dir = path.parent
    elif path.is_dir():
        project_dir = path
        index_file = _find_index_file(project_dir)
    else:
        raise FileNotFoundError(f"无效的 .eprj3 工程路径: {project_path}")

    index_data = json.loads(index_file.read_text(encoding="utf-8"))
    profile = index_data.get("profile") or {}
    def _profile_mapping(name: str) -> dict[str, Any]:
        value = profile.get(name) if isinstance(profile, dict) else None
        return value if isinstance(value, dict) else {}

    def _mapping_field(entry: Any, field: str) -> Any:
        return entry.get(field) if isinstance(entry, dict) else None

    sch_to_board = {u: _mapping_field(s, "board") for u, s in _profile_mapping("schematics").items()}
    sheet_to_sch = {u: _mapping_field(s, "schematic_uuid") for u, s in _profile_mapping("sheets").items()}
    pcb_to_board = {u: _mapping_field(s, "board") for u, s in _profile_mapping("pcbs").items()}
    known_boards = set(_profile_mapping("boards").keys())

    sch_files = sorted((project_dir / "sch").rglob("*.esch2")) if (project_dir / "sch").exists() else []
    ecfg_files = sorted((project_dir / "sch").rglob("*.ecfg")) if (project_dir / "sch").exists() else []
    evar_files = sorted((project_dir / "sch").rglob("*.evar")) if (project_dir / "sch").exists() else []
    pcb_files = sorted((project_dir / "pcb").rglob("*.epcb2")) if (project_dir / "pcb").exists() else []
    panel_files = sorted((project_dir / "panel").rglob("*.epan2")) if (project_dir / "panel").exists() else []

    source_files = [*sch_files, *pcb_files, *panel_files]

    # 库索引（按文档段 uuid 存储）
    symbols_by_uuid: dict[str, dict[str, Any]] = {}
    footprints_by_uuid: dict[str, dict[str, Any]] = {}
    devices_by_uuid: dict[str, dict[str, Any]] = {}

    # 原理图与 PCB 解析容器
    sch_pages: list[dict[str, Any]] = []
    sch_components: list[dict[str, Any]] = []
    sch_nets_map: dict[str, dict[str, Any]] = {}

    pcb_docs: list[dict[str, Any]] = []
    pcb_components: list[dict[str, Any]] = []
    pcb_pads: list[dict[str, Any]] = []
    pcb_tracks: list[dict[str, Any]] = []
    pcb_outlines: list[dict[str, Any]] = []
    pcb_silkscreens: list[dict[str, Any]] = []
    pcb_pours: list[dict[str, Any]] = []
    pcb_nets_map: dict[str, dict[str, Any]] = {}

    # 1. 解析所有原理图文件（含模拟原理图与普通原理图）
    sch_page_sections: list[tuple[Path, DocumentSection]] = []
    all_sections: list[tuple[Path, DocumentSection]] = []
    for fpath in sch_files:
        sections = parse_log_file(fpath)
        for sec in sections:
            all_sections.append((fpath, sec))
            if sec.deleted:
                continue
            _PARSE_CONTEXT.update(
                file=_rel_path(fpath, project_dir),
                line=sec.header.file_line if sec.header else None,
                object_id=sec.uuid or None,
            )
            if sec.doc_type == "SYMBOL" and sec.uuid:
                symbols_by_uuid[sec.uuid] = _extract_symbol_info(sec)
            elif sec.doc_type == "FOOTPRINT" and sec.uuid:
                footprints_by_uuid[sec.uuid] = _extract_footprint_info(sec)
            elif sec.doc_type == "DEVICE" and sec.uuid:
                meta = next((a.data for a in sec.active_atoms("META") if isinstance(a.data, dict)), {})
                devices_by_uuid[sec.uuid] = {"uuid": sec.uuid, "meta": meta}
            elif sec.doc_type == "SCH_PAGE":
                sch_page_sections.append((fpath, sec))

    for fpath, sec in sch_page_sections:
        page_info, page_comps, page_nets = _extract_sch_page(sec, fpath, project_dir, symbols_by_uuid)
        sch_pages.append(page_info)
        sch_components.extend(page_comps)
        for net_name in page_nets:
            entry = sch_nets_map.setdefault(net_name, {"name": net_name, "sources": set(), "pages": set()})
            entry["sources"].add("schematic")
            entry["pages"].add(page_info["title"])

    # 2. 解析所有 PCB 文件（先收集库段再解析 PCB 主段）
    pcb_sections_all: list[tuple[Path, list[DocumentSection]]] = []
    for fpath in pcb_files:
        sections = parse_log_file(fpath)
        pcb_sections_all.append((fpath, sections))
        for sec in sections:
            all_sections.append((fpath, sec))
            if sec.deleted:
                continue
            _PARSE_CONTEXT.update(
                file=_rel_path(fpath, project_dir),
                line=sec.header.file_line if sec.header else None,
                object_id=sec.uuid or None,
            )
            if sec.doc_type == "SYMBOL" and sec.uuid:
                symbols_by_uuid[sec.uuid] = _extract_symbol_info(sec)
            elif sec.doc_type == "FOOTPRINT" and sec.uuid:
                footprints_by_uuid[sec.uuid] = _extract_footprint_info(sec)
            elif sec.doc_type == "DEVICE" and sec.uuid:
                meta = next((a.data for a in sec.active_atoms("META") if isinstance(a.data, dict)), {})
                devices_by_uuid[sec.uuid] = {"uuid": sec.uuid, "meta": meta}

    for fpath, sections in pcb_sections_all:
        for sec in sections:
            if sec.deleted or sec.doc_type != "PCB":
                continue
            _PARSE_CONTEXT.update(
                file=_rel_path(fpath, project_dir),
                line=sec.header.file_line if sec.header else None,
                object_id=sec.uuid or None,
            )
            pcb_info, comps, pads, tracks, outlines, silks, pours, net_names = _extract_pcb_section(
                sec, fpath, project_dir, footprints_by_uuid
            )
            pcb_docs.append(pcb_info)
            pcb_components.extend(comps)
            pcb_pads.extend(pads)
            pcb_tracks.extend(tracks)
            pcb_outlines.extend(outlines)
            pcb_silkscreens.extend(silks)
            pcb_pours.extend(pours)
            for net_name in net_names:
                entry = pcb_nets_map.setdefault(
                    net_name,
                    {"name": net_name, "sources": set(), "pad_count": 0, "track_count": 0},
                )
                entry["sources"].add("pcb")

    # 统计每个网络上的焊盘数与走线数
    for pad in pcb_pads:
        net_name = pad.get("net_name")
        if net_name:
            entry = pcb_nets_map.setdefault(
                net_name,
                {"name": net_name, "sources": {"pcb"}, "pad_count": 0, "track_count": 0},
            )
            entry["pad_count"] += 1

    for trk in pcb_tracks:
        net_name = trk.get("net_name")
        if net_name:
            entry = pcb_nets_map.setdefault(
                net_name,
                {"name": net_name, "sources": {"pcb"}, "pad_count": 0, "track_count": 0},
            )
            entry["track_count"] += 1

    # 合并原理图与 PCB 网络清单
    all_net_names = sorted(set(sch_nets_map.keys()) | set(pcb_nets_map.keys()))
    nets_list: list[dict[str, Any]] = []
    for net_name in all_net_names:
        s_entry = sch_nets_map.get(net_name)
        p_entry = pcb_nets_map.get(net_name)
        sources = sorted(
            (s_entry["sources"] if s_entry else set()) | (p_entry["sources"] if p_entry else set())
        )
        nets_list.append(
            {
                "name": net_name,
                "sources": sources,
                "schematic_pages": sorted(s_entry["pages"]) if s_entry else [],
                "pcb_pad_count": p_entry["pad_count"] if p_entry else 0,
                "pcb_track_count": p_entry["track_count"] if p_entry else 0,
            }
        )

    sch_device_components = [c for c in sch_components if c["kind"] == "device"]

    # Board 级作用域关联（评审 P1.4）：页→schematic→board；PCB→board；关联不明单列
    unknown_assoc: list[str] = []
    for page in sch_pages:
        sch_uuid = sheet_to_sch.get(page.get("uuid"))
        board = sch_to_board.get(sch_uuid) if sch_uuid else None
        page["schematic_uuid"] = sch_uuid
        # board_uuid 仅表示「已在 profile.boards 确认的板归属」；原始引用单独保留，
        # 防止删除 boards 声明后幽灵板仍被 E005 当作已确认板比较。
        page["raw_board_uuid"] = board
        page["board_uuid"] = board if board in known_boards else None
        if not page["board_uuid"]:
            unknown_assoc.append(f"sheet:{page.get('uuid')}")
    for comp in sch_components:
        page = next((p for p in sch_pages if p.get("uuid") == comp.get("page_uuid")), None)
        comp["board_uuid"] = (page or {}).get("board_uuid")
        comp["raw_board_uuid"] = (page or {}).get("raw_board_uuid")
    for doc in pcb_docs:
        board = pcb_to_board.get(doc.get("uuid"))
        doc["raw_board_uuid"] = board
        doc["board_uuid"] = board if board in known_boards else None
        if not doc["board_uuid"]:
            unknown_assoc.append(f"pcb:{doc.get('uuid')}")
    for comp in pcb_components:
        doc = next((d for d in pcb_docs if d.get("uuid") == comp.get("pcb_uuid")), None)
        comp["board_uuid"] = (doc or {}).get("board_uuid")
        comp["raw_board_uuid"] = (doc or {}).get("raw_board_uuid")

    # 几何/统计对象统一携带文档与（已确认的）板作用域，供规则按板/文档隔离。
    pcb_doc_by_uuid = {d.get("uuid"): d for d in pcb_docs}
    for item in [*pcb_pads, *pcb_tracks, *pcb_outlines, *pcb_silkscreens, *pcb_pours]:
        doc = pcb_doc_by_uuid.get(item.get("pcb_uuid")) or {}
        item["board_uuid"] = doc.get("board_uuid")
        item["raw_board_uuid"] = doc.get("raw_board_uuid")

    # 覆盖率统计（仅新增披露字段，不改变上方任何既有语义/计数）。
    # documents_parsed：被日志引擎成功分段并归并、且非 deleted/orphan 的文档段
    # （含 SYMBOL/FOOTPRINT/DEVICE 库段与 SCH/SIMULATION 等容器段——它们无规则可检
    # 几何，规则适用性由 coverage.rules 的 na/executed 状态另行披露）。
    unknown_record_types: Counter[str] = Counter()
    records_encountered = 0
    records_recognized = 0
    head_parse_error_records = 0
    payload_parse_error_records = 0
    malformed_record_lines = 0
    unsupported_native_variant_records = 0
    malformed_payload_records = 0
    parse_error_records = 0
    deleted_records = 0
    overridden_records = 0
    documents_parsed = 0
    for fpath, sec in all_sections:
        records_encountered += len(sec.records)
        rel = _rel_path(fpath, project_dir)
        for rec in sec.records:
            if rec.parse_error is not None:
                # 有 parse_error 的记录不能算「已识别」；分项计数并写入 warnings/skipped，
                # 供覆盖率和规则引擎 fail-closed 使用。
                parse_error_records += 1
                if rec.head_error:
                    head_parse_error_records += 1
                if rec.payload_error:
                    payload_parse_error_records += 1
                if rec.malformed_error:
                    malformed_record_lines += 1
                if rec.unsupported_native_variant:
                    unsupported_native_variant_records += 1
                elif rec.payload_schema_error:
                    malformed_payload_records += 1
                if rec.head_error:
                    reason = "head_parse_error"
                elif rec.unsupported_native_variant:
                    reason = "unsupported_native_variant"
                elif rec.payload_error:
                    reason = "payload_parse_error"
                else:
                    reason = "malformed_record"
                issue_kind = rec.issue_kind or ("MALFORMED" if not rec.unsupported_native_variant else "UNSUPPORTED_NATIVE_VARIANT")
                entry = {
                    "reason": reason,
                    "category": (
                        "unsupported_native_variant"
                        if issue_kind == "UNSUPPORTED_NATIVE_VARIANT"
                        else "record_parse_error"
                    ),
                    "issue_kind": issue_kind,
                    "file": rel,
                    "line": rec.file_line,
                    "object_id": rec.id or None,
                    "record_type": rec.type or None,
                    "parse_error": rec.parse_error,
                    "detail": rec.parse_error,
                }
                _PARSE_WARNINGS.append(dict(entry))
                _PARSE_SKIPPED.append(dict(entry))
                continue
            if not rec.type:
                head_parse_error_records += 1
            elif rec.type in KNOWN_RECORD_TYPES:
                records_recognized += 1
            else:
                unknown_record_types[rec.type] += 1
        for atom in sec.atoms:
            if atom.deleted:
                deleted_records += 1
            overridden_records += atom.history_count - 1
        head_line = sec.header.file_line if sec.header else None
        if sec.deleted:
            _PARSE_SKIPPED.append(
                {"reason": "deleted_document", "file": rel, "line": head_line, "object_id": sec.uuid or None}
            )
        elif sec.orphan:
            _PARSE_SKIPPED.append(
                {"reason": "orphan_section", "file": rel, "line": head_line, "object_id": sec.uuid or None}
            )
        else:
            documents_parsed += 1

    parse_stats: dict[str, Any] = {
        "documents_discovered": len(all_sections),
        "documents_parsed": documents_parsed,
        "records_encountered": records_encountered,
        "records_recognized": records_recognized,
        "unknown_record_types": dict(unknown_record_types),
        "head_parse_error_records": head_parse_error_records,
        "payload_parse_error_records": payload_parse_error_records,
        "malformed_record_lines": malformed_record_lines,
        "unsupported_native_variant_records": unsupported_native_variant_records,
        "malformed_payload_records": malformed_payload_records,
        "parse_error_records": parse_error_records,
        "deleted_records": deleted_records,
        "overridden_records": overridden_records,
        "parse_warnings_count": len(_PARSE_WARNINGS),
        "skipped_objects": list(_PARSE_SKIPPED),
    }

    data: dict[str, Any] = {
        "schema_version": "eprj3-doctor.ir/v1",
        "project": {
            "name": index_data.get("name") or project_dir.name,
            "format": index_data.get("format") or "folder",
            "root_dir": str(project_dir),
            "index_file": str(index_file),
            "files": {
                "sch_pages": [str(p.relative_to(project_dir)) for p in sch_files],
                "sch_configs": [str(p.relative_to(project_dir)) for p in ecfg_files],
                "sch_variants": [str(p.relative_to(project_dir)) for p in evar_files],
                "pcbs": [str(p.relative_to(project_dir)) for p in pcb_files],
                "panels": [str(p.relative_to(project_dir)) for p in panel_files],
            },
        },
        "units": {
            "schematic_raw": "10mil (0.01 inch)",
            "pcb_raw": "mil",
            "normalized": "mm / mil",
        },
        "summary": {
            "schematic_pages": len(sch_pages),
            "schematic_device_components": len(sch_device_components),
            "schematic_raw_components": len(sch_components),
            "schematic_nets": len(sch_nets_map),
            "pcb_documents": len(pcb_docs),
            "pcb_components": len(pcb_components),
            "pcb_pads": len(pcb_pads),
            "pcb_tracks": len(pcb_tracks),
            "pcb_nets": len(pcb_nets_map),
            "total_unique_nets": len(nets_list),
        },
        "schematics": {
            "pages": sch_pages,
            "components": sch_components,
        },
        "pcb": {
            "documents": pcb_docs,
            "components": pcb_components,
            "pads": pcb_pads,
            "tracks": pcb_tracks,
            "board_outlines": pcb_outlines,
            "silkscreens": pcb_silkscreens,
            "pours": pcb_pours,
        },
        "devices": {
            uid: {
                "uuid": uid,
                "title": info["meta"].get("title"),
                "attributes": info["meta"].get("attributes") or {},
            }
            for uid, info in devices_by_uuid.items()
        },
        "footprints": {
            uid: {
                "uuid": uid,
                "title": info["meta"].get("title"),
                "pad_count": len(info["pads_by_id"]),
            }
            for uid, info in footprints_by_uuid.items()
        },
        "nets": nets_list,
        "parse_warnings": list(_PARSE_WARNINGS),
        "parse_stats": parse_stats,
        "board_association": {
            "schematic_to_board": sch_to_board,
            "pcb_to_board": pcb_to_board,
            "known_boards": sorted(known_boards),
            "unknown": unknown_assoc,
        },
    }

    return ParsedProject(
        project_dir=project_dir,
        index_file=index_file,
        index_data=index_data,
        source_files=source_files,
        config_files=ecfg_files,
        variant_files=evar_files,
        data=data,
    )


def _extract_symbol_info(sec: DocumentSection) -> dict[str, Any]:
    """提取 SYMBOL 文档段中的引脚定义（局部坐标单位：10 mil）。"""
    meta = next((a.data for a in sec.active_atoms("META") if isinstance(a.data, dict)), {})
    attrs_by_parent = _index_attrs_by_parent(sec)
    pins: list[dict[str, Any]] = []
    for atom in sec.active_atoms("PIN"):
        if not isinstance(atom.data, dict):
            continue
        _PARSE_CONTEXT.update(line=atom.winner.file_line, object_id=atom.id)
        p_attrs = attrs_by_parent.get(atom.id, {})
        pins.append(
            {
                "id": atom.id,
                "x": _f(atom.data.get("x") or 0),
                "y": _f(atom.data.get("y") or 0),
                "length": _f(atom.data.get("length") or 0),
                "rotation": _f(atom.data.get("rotation") or 0),
                "pin_number": p_attrs.get("Pin Number"),
                "pin_name": p_attrs.get("Pin Name"),
                "pin_type": p_attrs.get("Pin Type"),
            }
        )
    return {"uuid": sec.uuid, "meta": meta, "pins": pins}


def _extract_footprint_info(sec: DocumentSection) -> dict[str, Any]:
    """提取 FOOTPRINT 文档段中的焊盘定义（局部坐标单位：mil）。"""
    meta = next((a.data for a in sec.active_atoms("META") if isinstance(a.data, dict)), {})
    pads_by_id: dict[str, dict[str, Any]] = {}
    for atom in sec.active_atoms("PAD"):
        if isinstance(atom.data, dict):
            pads_by_id[atom.id] = atom.data
    return {"uuid": sec.uuid, "meta": meta, "pads_by_id": pads_by_id}


def _extract_sch_page(
    sec: DocumentSection,
    fpath: Path,
    project_dir: Path,
    symbols_by_uuid: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]], set[str]]:
    """提取单张 SCH_PAGE 原理图页的数据（坐标单位：10 mil -> mil / mm）。"""
    meta = next((a.data for a in sec.active_atoms("META") if isinstance(a.data, dict)), {})
    page_title = str(meta.get("title") or fpath.stem)
    rel_file = _rel_path(fpath, project_dir)
    _PARSE_CONTEXT["file"] = rel_file
    attrs_by_parent = _index_attrs_by_parent(sec)

    # 显式 No Connect 标记（官方格式：ATTR key="NO_CONNECT"，parentId 为引脚 id/派生 id）
    nc_parent_ids = {
        a.data.get("parentId")
        for a in sec.active_atoms("ATTR")
        if isinstance(a.data, dict) and a.data.get("key") == "NO_CONNECT" and a.data.get("parentId")
    }

    components: list[dict[str, Any]] = []
    pins_abs: list[dict[str, Any]] = []
    nets: set[str] = set()

    for atom in sec.active_atoms("COMPONENT"):
        if not isinstance(atom.data, dict):
            continue
        _PARSE_CONTEXT.update(line=atom.winner.file_line, object_id=atom.id)
        comp_attrs = attrs_by_parent.get(atom.id, {})
        raw_attrs = atom.data.get("attrs") if isinstance(atom.data.get("attrs"), dict) else {}
        designator = comp_attrs.get("Designator")
        global_net = comp_attrs.get("Global Net Name")
        dev_uuid, dev_name = _parse_device_name_attr(raw_attrs.get("DeviceName"))
        device_ref = comp_attrs.get("Device") or dev_uuid

        if isinstance(designator, str) and designator.strip():
            kind = "device"
        elif isinstance(global_net, str) and global_net.strip():
            kind = "net_flag"
            nets.add(global_net.strip())
        elif "Border" in comp_attrs or "Title Block" in comp_attrs or "Page Size" in comp_attrs:
            kind = "drawing_frame"
        elif device_ref:
            # 未标注器件实例：客户端落盘时实例级 Designator 可能为 null
            # （运行时占位符 U? 不序列化），但带有 Device 库引用，仍是真实器件，
            # 应判为 device 并交由 E002 报位号缺失，避免静默漏报。
            kind = "device"
        else:
            kind = "other"

        x_raw = _f(atom.data.get("x") or 0)
        y_raw = _f(atom.data.get("y") or 0)
        rot = _f(atom.data.get("rotation") or 0)
        is_mirror = bool(atom.data.get("isMirror", False))
        sym_uuid = comp_attrs.get("Symbol") or ""

        components.append(
            {
                "id": atom.id,
                "kind": kind,
                "page": page_title,
                "page_uuid": sec.uuid,
                "file": rel_file,
                "line": atom.winner.file_line,
                "designator": designator if isinstance(designator, str) else None,
                "name": comp_attrs.get("Name") or dev_name or None,
                "device_uuid": comp_attrs.get("Device") or dev_uuid or None,
                "symbol_uuid": sym_uuid or None,
                "footprint_uuid": comp_attrs.get("Footprint") or None,
                # 元件实例级 ATTR（parentId=元件 id）：Supplier Part/Add into BOM 可 overrides 器件库 META。
                # 显式空串表示实例级清空，必须原样保留（None 才表示未设置/可继承）。
                "supplier_part": comp_attrs.get("Supplier Part") if "Supplier Part" in comp_attrs else None,
                "add_into_bom": comp_attrs.get("Add into BOM") if "Add into BOM" in comp_attrs else None,
                # RC3 M4：实例级 Value/Manufacturer Part 与完整 ATTR（跨文档器件一致性审查）。
                "value": comp_attrs.get("Value") or None,
                "manufacturer_part": comp_attrs.get("Manufacturer Part") or None,
                "attrs": dict(comp_attrs),
                # Project REAL TD-007：COMPONENT 记录内嵌 attrs（官方 BOM 实例快照来源），
                # 与独立实例 ATTR 分离保留，供多来源采购身份统一解析（附加字段，不改既有语义）。
                "embedded_attrs": dict(raw_attrs),
                "global_net_name": global_net if isinstance(global_net, str) else None,
                "x_mil": sch_to_mil(x_raw),
                "y_mil": sch_to_mil(y_raw),
                "x_mm": sch_to_mm(x_raw),
                "y_mm": sch_to_mm(y_raw),
                "rotation": rot,
                "is_mirror": is_mirror,
            }
        )

        # 展开原理图引脚绝对坐标（仅真实器件）
        if kind == "device" and sym_uuid in symbols_by_uuid:
            for sp in symbols_by_uuid[sym_uuid]["pins"]:
                lx = -sp["x"] if is_mirror else sp["x"]
                ly = sp["y"]
                gx, gy = _transform_local_point(lx, ly, x_raw, y_raw, rot)
                derived_ids = {sp.get("id"), f"{sym_uuid}{sp.get('id')}", f"{sym_uuid}-{sp.get('id')}"}
                pins_abs.append(
                    {
                        "component_id": atom.id,
                        "designator": designator,
                        "pin_number": sp.get("pin_number"),
                        "pin_name": sp.get("pin_name"),
                        "pin_type": sp.get("pin_type"),
                        "symbol_pin_id": sp.get("id"),
                        "nc": bool(derived_ids & nc_parent_ids),
                        "x_raw": round(gx, 4),
                        "y_raw": round(gy, 4),
                        "x_mil": sch_to_mil(gx),
                        "y_mil": sch_to_mil(gy),
                        "x_mm": sch_to_mm(gx),
                        "y_mm": sch_to_mm(gy),
                        "file": rel_file,
                        "line": atom.winner.file_line,
                    }
                )

    # 提取原理图 NETLABEL / PORT 网络
    net_labels: list[dict[str, Any]] = []
    ports: list[dict[str, Any]] = []
    for nl in sec.active_atoms("NETLABEL"):
        if isinstance(nl.data, dict):
            _PARSE_CONTEXT.update(line=nl.winner.file_line, object_id=nl.id)
            val = nl.data.get("net") or nl.data.get("name") or nl.data.get("text")
            if isinstance(val, str) and val.strip():
                nets.add(val.strip())
                nl_x = _f(nl.data.get("x"), 0.0)
                nl_y = _f(nl.data.get("y"), 0.0)
                net_labels.append(
                    {
                        "id": nl.id,
                        "net_name": val.strip(),
                        "x_raw": nl_x,
                        "y_raw": nl_y,
                        "x_mm": sch_to_mm(nl_x),
                        "y_mm": sch_to_mm(nl_y),
                        "file": rel_file,
                        "line": nl.winner.file_line,
                    }
                )
    for pt in sec.active_atoms("PORT"):
        if isinstance(pt.data, dict):
            _PARSE_CONTEXT.update(line=pt.winner.file_line, object_id=pt.id)
            val = pt.data.get("net") or pt.data.get("name")
            if isinstance(val, str) and val.strip():
                nets.add(val.strip())
                # PORT 坐标与其它图元共用 _f：畸形值降级为 0 并登记 parse warning/skipped，
                # 不再直接 float() 导致解析崩溃。
                pt_x = _f(pt.data.get("x"), 0.0)
                pt_y = _f(pt.data.get("y"), 0.0)
                ports.append(
                    {
                        "id": pt.id,
                        "net": val.strip(),
                        "x_raw": pt_x,
                        "y_raw": pt_y,
                        "file": rel_file,
                        "line": pt.winner.file_line,
                    }
                )

    # 原理图导线线段（LINE 在 SCH_PAGE 中是导线或图形线，严禁混入 PCB 走线）
    wire_groups = {w.id for w in sec.active_atoms("WIRE")}
    sch_wire_lines: list[dict[str, Any]] = []
    for line in sec.active_atoms("LINE"):
        if not isinstance(line.data, dict):
            continue
        _PARSE_CONTEXT.update(line=line.winner.file_line, object_id=line.id)
        lg = line.data.get("lineGroup") or ""
        sx = _f(line.data.get("startX") or 0)
        sy = _f(line.data.get("startY") or 0)
        ex = _f(line.data.get("endX") or 0)
        ey = _f(line.data.get("endY") or 0)
        sch_wire_lines.append(
            {
                "id": line.id,
                "kind": "schematic_wire_line" if lg in wire_groups else "schematic_graphic_line",
                "line_group": lg,
                "start_x_raw": sx,
                "start_y_raw": sy,
                "end_x_raw": ex,
                "end_y_raw": ey,
                "start_x_mm": sch_to_mm(sx),
                "start_y_mm": sch_to_mm(sy),
                "end_x_mm": sch_to_mm(ex),
                "end_y_mm": sch_to_mm(ey),
                "file": rel_file,
                "line": line.winner.file_line,
            }
        )

    page_info = {
        "uuid": sec.uuid,
        "title": page_title,
        "file": rel_file,
        "wire_group_count": len(wire_groups),
        "line_count": len(sch_wire_lines),
        "device_component_count": sum(1 for c in components if c["kind"] == "device"),
        "raw_component_count": len(components),
        "pins": pins_abs,
        "wire_lines": sch_wire_lines,
        "net_labels": net_labels,
        "ports": ports,
    }
    return page_info, components, nets


def _extract_pcb_section(
    sec: DocumentSection,
    fpath: Path,
    project_dir: Path,
    footprints_by_uuid: dict[str, dict[str, Any]],
) -> tuple[
    dict[str, Any],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    set[str],
]:
    """提取 PCB 文档段数据（坐标单位：mil -> mil / mm）。"""
    meta = next((a.data for a in sec.active_atoms("META") if isinstance(a.data, dict)), {})
    pcb_title = str(meta.get("title") or fpath.stem)
    rel_file = _rel_path(fpath, project_dir)
    _PARSE_CONTEXT["file"] = rel_file
    attrs_by_parent = _index_attrs_by_parent(sec)

    # 提取 PCB NET 记录
    net_names: set[str] = set()
    for net_atom in sec.active_atoms("NET"):
        parsed_id = _parse_json_list_id(net_atom.id)
        if parsed_id and len(parsed_id) >= 2 and isinstance(parsed_id[1], str):
            net_names.add(parsed_id[1])

    # 提取 PAD_NET 映射: (component_id, fp_pad_id, pad_num) -> net_name
    pad_net_by_comp_fp: dict[tuple[str, str], str] = {}
    for pn in sec.active_atoms("PAD_NET"):
        parsed_id = _parse_json_list_id(pn.id)
        if parsed_id and len(parsed_id) >= 4 and isinstance(pn.data, dict):
            comp_id = str(parsed_id[1])
            fp_pad_id = str(parsed_id[3])
            pad_net = pn.data.get("padNet")
            if isinstance(pad_net, str) and pad_net.strip():
                pad_net_by_comp_fp[(comp_id, fp_pad_id)] = pad_net.strip()
                net_names.add(pad_net.strip())

    components: list[dict[str, Any]] = []
    pads: list[dict[str, Any]] = []

    for atom in sec.active_atoms("COMPONENT"):
        if not isinstance(atom.data, dict):
            continue
        _PARSE_CONTEXT.update(line=atom.winner.file_line, object_id=atom.id)
        comp_attrs = attrs_by_parent.get(atom.id, {})
        raw_attrs = atom.data.get("attrs") if isinstance(atom.data.get("attrs"), dict) else {}
        designator = comp_attrs.get("Designator")
        footprint_uuid = comp_attrs.get("Footprint") or ""
        device_uuid = comp_attrs.get("Device") or ""
        dev_uuid_raw, dev_name = _parse_device_name_attr(raw_attrs.get("DeviceName"))

        cx = _f(atom.data.get("x") or 0)
        cy = _f(atom.data.get("y") or 0)
        angle = _f(atom.data.get("angle") or 0)

        fp_meta = (footprints_by_uuid.get(footprint_uuid) or {}).get("meta") or {}
        components.append(
            {
                "id": atom.id,
                "pcb": pcb_title,
                "pcb_uuid": sec.uuid,
                "file": rel_file,
                "line": atom.winner.file_line,
                "designator": designator if isinstance(designator, str) else None,
                "name": dev_name or None,
                "device_uuid": device_uuid or dev_uuid_raw or None,
                "footprint_uuid": footprint_uuid or None,
                # RC3 增量：器件级 ATTR 键值（Value/Manufacturer Part/Supplier Part 等），
                # 供 component_value_equals / component_unchanged 断言取数。附加字段，
                # 不改变既有 designator/坐标/封装语义。
                "attrs": dict(comp_attrs),
                # Project REAL TD-007：COMPONENT 记录内嵌 attrs（官方 PCB BOM 实际导出的实例
                # 采购身份来源）。独立实例 ATTR 与内嵌 attrs 分离保留，冲突显式披露。
                "embedded_attrs": dict(raw_attrs),
                "value": comp_attrs.get("Value"),
                "manufacturer_part": comp_attrs.get("Manufacturer Part"),
                "supplier_part": comp_attrs.get("Supplier Part"),
                "footprint_title": fp_meta.get("title"),
                "layer_id": atom.data.get("layerId"),
                "x_mil": pcb_to_mil(cx),
                "y_mil": pcb_to_mil(cy),
                "x_mm": pcb_to_mm(cx),
                "y_mm": pcb_to_mm(cy),
                "angle": angle,
            }
        )

        # 展开元件关联封装中的焊盘
        fp_info = footprints_by_uuid.get(footprint_uuid)
        if fp_info:
            for fp_pad_id, fp_pad in fp_info["pads_by_id"].items():
                lx = _f(fp_pad.get("centerX") or 0)
                ly = _f(fp_pad.get("centerY") or 0)
                gx, gy = _transform_local_point(lx, ly, cx, cy, angle)
                net_name = pad_net_by_comp_fp.get((atom.id, fp_pad_id)) or fp_pad.get("netName") or None
                pads.append(
                    _build_pad_entry(
                        pad_id=f"{atom.id}:{fp_pad_id}",
                        pad_data=fp_pad,
                        cx=gx,
                        cy=gy,
                        net_name=net_name,
                        component_id=atom.id,
                        component_designator=designator if isinstance(designator, str) else None,
                        source="footprint_instance",
                        file=rel_file,
                        line=atom.winner.file_line,
                        pcb_uuid=sec.uuid,
                        local_transform=(cx, cy, angle),
                    )
                )

    # 顶层独立 PAD
    for atom in sec.active_atoms("PAD"):
        if not isinstance(atom.data, dict):
            continue
        _PARSE_CONTEXT.update(line=atom.winner.file_line, object_id=atom.id)
        cx = _f(atom.data.get("centerX") or 0)
        cy = _f(atom.data.get("centerY") or 0)
        net_name = atom.data.get("netName") or None
        if isinstance(net_name, str) and net_name.strip():
            net_names.add(net_name.strip())
        pads.append(
            _build_pad_entry(
                pad_id=atom.id,
                pad_data=atom.data,
                cx=cx,
                cy=cy,
                net_name=net_name,
                component_id=None,
                component_designator=None,
                source="standalone",
                file=rel_file,
                line=atom.winner.file_line,
                pcb_uuid=sec.uuid,
            )
        )

    # PCB 走线（LINE / ARC / VIA）
    tracks: list[dict[str, Any]] = []
    for line in sec.active_atoms("LINE"):
        if not isinstance(line.data, dict):
            continue
        _PARSE_CONTEXT.update(line=line.winner.file_line, object_id=line.id)
        net_name = line.data.get("netName") or None
        if isinstance(net_name, str) and net_name.strip():
            net_names.add(net_name.strip())
        sx = _f(line.data.get("startX") or 0)
        sy = _f(line.data.get("startY") or 0)
        ex = _f(line.data.get("endX") or 0)
        ey = _f(line.data.get("endY") or 0)
        width = _f(line.data.get("width") or 0)
        tracks.append(
            {
                "id": line.id,
                "type": "LINE",
                "pcb": pcb_title,
                "pcb_uuid": sec.uuid,
                "file": rel_file,
                "line": line.winner.file_line,
                "net_name": net_name,
                "layer_id": line.data.get("layerId"),
                "start_x_mil": pcb_to_mil(sx),
                "start_y_mil": pcb_to_mil(sy),
                "end_x_mil": pcb_to_mil(ex),
                "end_y_mil": pcb_to_mil(ey),
                "start_x_mm": pcb_to_mm(sx),
                "start_y_mm": pcb_to_mm(sy),
                "end_x_mm": pcb_to_mm(ex),
                "end_y_mm": pcb_to_mm(ey),
                "width_mil": pcb_to_mil(width),
                "width_mm": pcb_to_mm(width),
            }
        )

    for arc in sec.active_atoms("ARC"):
        if not isinstance(arc.data, dict):
            continue
        _PARSE_CONTEXT.update(line=arc.winner.file_line, object_id=arc.id)
        net_name = arc.data.get("netName") or None
        if isinstance(net_name, str) and net_name.strip():
            net_names.add(net_name.strip())
        width = _f(arc.data.get("width"), 0.0)
        arc_sx = _f(arc.data.get("startX"), 0.0)
        arc_sy = _f(arc.data.get("startY"), 0.0)
        arc_ex = _f(arc.data.get("endX"), 0.0)
        arc_ey = _f(arc.data.get("endY"), 0.0)
        raw_angle = arc.data.get("angle")
        arc_angle = _f(raw_angle, 0.0) if raw_angle is not None and _is_number(raw_angle) else None
        tracks.append(
            {
                "id": arc.id,
                "type": "ARC",
                "pcb": pcb_title,
                "pcb_uuid": sec.uuid,
                "file": rel_file,
                "line": arc.winner.file_line,
                "net_name": net_name,
                "layer_id": arc.data.get("layerId"),
                "arc_type": arc.data.get("arcType"),
                "start_x_mil": pcb_to_mil(arc_sx),
                "start_y_mil": pcb_to_mil(arc_sy),
                "end_x_mil": pcb_to_mil(arc_ex),
                "end_y_mil": pcb_to_mil(arc_ey),
                "start_x_mm": pcb_to_mm(arc_sx),
                "start_y_mm": pcb_to_mm(arc_sy),
                "end_x_mm": pcb_to_mm(arc_ex),
                "end_y_mm": pcb_to_mm(arc_ey),
                "angle": arc_angle,
                "width_mil": pcb_to_mil(width),
                "width_mm": pcb_to_mm(width),
            }
        )

    for via in sec.active_atoms("VIA"):
        if not isinstance(via.data, dict):
            continue
        _PARSE_CONTEXT.update(line=via.winner.file_line, object_id=via.id)
        net_name = via.data.get("netName") or None
        if isinstance(net_name, str) and net_name.strip():
            net_names.add(net_name.strip())
        via_cx = _f(via.data.get("centerX"), 0.0)
        via_cy = _f(via.data.get("centerY"), 0.0)
        via_hd = _f(via.data.get("holeDiameter"), 0.0)
        via_vd = _f(via.data.get("viaDiameter"), 0.0)
        tracks.append(
            {
                "id": via.id,
                "type": "VIA",
                "pcb": pcb_title,
                "pcb_uuid": sec.uuid,
                "file": rel_file,
                "line": via.winner.file_line,
                "net_name": net_name,
                "center_x_mm": pcb_to_mm(via_cx),
                "center_y_mm": pcb_to_mm(via_cy),
                "hole_diameter_mm": pcb_to_mm(via_hd),
                "via_diameter_mm": pcb_to_mm(via_vd),
                # 附加几何字段（不改既有字段语义）：E008 物理连通规则据此区分
                # 可确认全贯通的 NORMAL 圆形通孔与盲/埋/范围不明的过孔。
                "via_type": via.data.get("viaType"),
                "via_shape": (
                    via.data.get("viaShape")
                    or via.data.get("shape")
                    or via.data.get("shapeType")
                ),
                "layer_id": via.data.get("layerId"),
                "unused_inner_layers": via.data.get("unusedInnerLayers"),
            }
        )

    # 提取板框（POLY: BOARD_OUTLINE / layerId == 11）
    # 真实工程（如异形尺子板）的板框常由多段开放 POLY 线段拼成，逐段会产出
    # 退化（零宽/零高）bbox。这里收集所有板框碎片：>1 段时合并为单一并集板框，
    # 避免把一块物理板误报成多块「退化板框」；单段闭合板框保持原样输出（官方样例不变）。
    outline_fragments: list[dict[str, Any]] = []
    for poly in sec.active_atoms("POLY"):
        if not isinstance(poly.data, dict):
            continue
        if poly.data.get("polyType") != "BOARD_OUTLINE" and poly.data.get("layerId") != 11:
            continue
        _PARSE_CONTEXT.update(file=rel_file, line=poly.winner.file_line, object_id=poly.id)
        bbox = _parse_pcb_path_bbox(poly.data.get("path"))
        if bbox is not None:
            raw_path = poly.data.get("path")
            outline_fragments.append(
                {
                    "id": poly.id,
                    "line": poly.winner.file_line,
                    "bbox": bbox,
                    # RC3 增量：保留原始路径与几何分类，供 board_outline_unchanged
                    # 做精确轮廓比较（曲线/未知轮廓显式披露，不冒充 bbox 等价）。
                    "path": raw_path if isinstance(raw_path, list) else None,
                    "geometry": _outline_path_geometry(raw_path),
                }
            )
        else:
            _PARSE_SKIPPED.append(
                {
                    "reason": "invalid_outline_path",
                    "file": rel_file,
                    "line": poly.winner.file_line,
                    "object_id": poly.id,
                }
            )

    outlines: list[dict[str, Any]] = []
    if outline_fragments:
        min_x = min(fr["bbox"][0] for fr in outline_fragments)
        min_y = min(fr["bbox"][1] for fr in outline_fragments)
        max_x = max(fr["bbox"][2] for fr in outline_fragments)
        max_y = max(fr["bbox"][3] for fr in outline_fragments)
        first = outline_fragments[0]
        merged_entry: dict[str, Any] = {
            "id": first["id"],
            "pcb": pcb_title,
            "pcb_uuid": sec.uuid,
            "file": rel_file,
            "line": first["line"],
            "min_x_mil": pcb_to_mil(min_x),
            "min_y_mil": pcb_to_mil(min_y),
            "max_x_mil": pcb_to_mil(max_x),
            "max_y_mil": pcb_to_mil(max_y),
            "min_x_mm": pcb_to_mm(min_x),
            "min_y_mm": pcb_to_mm(min_y),
            "max_x_mm": pcb_to_mm(max_x),
            "max_y_mm": pcb_to_mm(max_y),
        }
        if len(outline_fragments) > 1:
            merged_entry["merged"] = True
            merged_entry["fragment_count"] = len(outline_fragments)
            merged_entry["fragments"] = [
                {
                    "id": fr["id"],
                    "line": fr["line"],
                    "min_x_mm": pcb_to_mm(fr["bbox"][0]),
                    "min_y_mm": pcb_to_mm(fr["bbox"][1]),
                    "max_x_mm": pcb_to_mm(fr["bbox"][2]),
                    "max_y_mm": pcb_to_mm(fr["bbox"][3]),
                    "path": fr.get("path"),
                    "geometry": fr.get("geometry"),
                }
                for fr in outline_fragments
            ]
            _PARSE_WARNINGS.append(
                {
                    "reason": "fragmented_board_outline_merged",
                    "pcb": pcb_title,
                    "file": rel_file,
                    "fragment_count": len(outline_fragments),
                }
            )
            _PARSE_SKIPPED.append(
                {
                    "reason": "fragmented_board_outline_merged",
                    "file": rel_file,
                    "line": first["line"],
                    "object_id": first["id"],
                    "fragment_count": len(outline_fragments),
                }
            )
        else:
            merged_entry["path"] = first.get("path")
            merged_entry["geometry"] = first.get("geometry")
        outlines.append(merged_entry)

    # 提取 PCB 丝印文本（STRING 及可见丝印 ATTR，layerId in (3, 4)）
    comp_designator_by_id = {c["id"]: c["designator"] for c in components}
    silkscreens: list[dict[str, Any]] = []
    for st in sec.active_atoms("STRING"):
        if not isinstance(st.data, dict):
            continue
        _PARSE_CONTEXT.update(line=st.winner.file_line, object_id=st.id)
        layer_id = st.data.get("layerId")
        if layer_id not in (3, 4):
            continue
        text_val = str(st.data.get("text") or "")
        if not text_val.strip():
            continue
        x = _f(st.data.get("x") or 0)
        y = _f(st.data.get("y") or 0)
        fsize = _f(st.data.get("fontSize") or 40)
        silkscreens.append(
            _build_silkscreen_entry(
                item_id=st.id,
                text=text_val,
                layer_id=layer_id,
                x=x,
                y=y,
                font_size_mil=fsize,
                angle=_f(st.data.get("angle") or 0),
                origin=str(st.data.get("origin") or "LEFT_BOTTOM"),
                component_designator=None,
                pcb_title=pcb_title,
                pcb_uuid=sec.uuid,
                file=rel_file,
                line=st.winner.file_line,
            )
        )

    for attr in sec.active_atoms("ATTR"):
        if not isinstance(attr.data, dict):
            continue
        _PARSE_CONTEXT.update(line=attr.winner.file_line, object_id=attr.id)
        layer_id = attr.data.get("layerId")
        if layer_id not in (3, 4) or not attr.data.get("valueVisible"):
            continue
        x_val = attr.data.get("x")
        y_val = attr.data.get("y")
        text_val = str(attr.data.get("value") or "")
        if x_val is None or y_val is None or not text_val.strip():
            continue
        fsize = _f(attr.data.get("fontSize") or 40)
        parent_id = attr.data.get("parentId")
        silkscreens.append(
            _build_silkscreen_entry(
                item_id=attr.id,
                text=text_val,
                layer_id=layer_id,
                x=_f(x_val),
                y=_f(y_val),
                font_size_mil=fsize,
                angle=_f(attr.data.get("angle") or 0),
                origin=str(attr.data.get("origin") or "LEFT_BOTTOM"),
                component_designator=comp_designator_by_id.get(parent_id),
                pcb_title=pcb_title,
                pcb_uuid=sec.uuid,
                file=rel_file,
                line=attr.winner.file_line,
            )
        )

    # 提取已覆铜的 POUR + POURED（POUR 仅是边框定义，POURED 才是扣除避让/挖空后的实际铜皮）。
    # 无对应活跃 POURED 的 POUR（未覆铜或仅内电层定义）不进入 pours，仍留在 unmodeled_copper
    # 供 E008 保守披露为 indeterminate；孤立/残留的 POURED 记录忽略。
    poured_by_pour_id: dict[str, Any] = {}
    for poured_atom in sec.active_atoms("POURED"):
        if not isinstance(poured_atom.data, dict):
            continue
        try:
            key_arr = json.loads(poured_atom.id)
        except (TypeError, ValueError):
            continue
        if (
            isinstance(key_arr, list)
            and len(key_arr) == 2
            and key_arr[0] == "POURED"
            and isinstance(key_arr[1], str)
            and key_arr[1]
        ):
            poured_by_pour_id[key_arr[1]] = poured_atom

    pours: list[dict[str, Any]] = []
    poured_ids_handled: set[str] = set()
    for pour in sec.active_atoms("POUR"):
        if not isinstance(pour.data, dict):
            continue
        _PARSE_CONTEXT.update(line=pour.winner.file_line, object_id=pour.id)
        raw_net = pour.data.get("netName")
        net_name = raw_net.strip() if isinstance(raw_net, str) and raw_net.strip() else None
        if net_name:
            net_names.add(net_name)
        poured_atom = poured_by_pour_id.get(pour.id)
        if poured_atom is None:
            continue
        poured_ids_handled.add(pour.id)
        pt_raw = pour.data.get("pourType")
        pour_type = (
            pt_raw.get("pourType")
            if isinstance(pt_raw, dict)
            else (pt_raw if isinstance(pt_raw, str) else None)
        )
        fills_ir: list[dict[str, Any]] = []
        raw_fills = poured_atom.data.get("pourFill")
        if isinstance(raw_fills, list):
            for f_item in raw_fills:
                if not isinstance(f_item, dict):
                    fills_ir.append({"valid": False, "error": "fill_item_not_dict"})
                    continue
                raw_paths = f_item.get("path")
                converted_paths: list[list[Any]] = []
                all_ok = isinstance(raw_paths, list) and len(raw_paths) > 0
                first_err: str | None = None if all_ok else "empty_or_invalid_path_list"
                if all_ok:
                    for sp in raw_paths:
                        conv, err = _convert_poured_subpath_to_mm(sp)
                        if conv is None:
                            all_ok = False
                            first_err = err
                            break
                        converted_paths.append(conv)
                fills_ir.append(
                    {
                        "id": f_item.get("id"),
                        "fill": f_item.get("fill"),
                        "stroke_width_raw": f_item.get("strokeWidth"),
                        "paths_mm": converted_paths if all_ok else [],
                        "valid": all_ok,
                        "error": first_err,
                    }
                )
        pours.append(
            {
                "id": pour.id,
                "type": "POUR",
                "pcb": pcb_title,
                "pcb_uuid": sec.uuid,
                "file": rel_file,
                "line": pour.winner.file_line,
                "net_name": net_name,
                "layer_id": pour.data.get("layerId"),
                "name": pour.data.get("name"),
                "order": pour.data.get("order"),
                "width_mil": pcb_to_mil(_f(pour.data.get("width"), 0.0)),
                "width_mm": pcb_to_mm(_f(pour.data.get("width"), 0.0)),
                "pour_type": pour_type,
                "keep_island": pour.data.get("keepIsland"),
                "outline_bbox_mm": _pour_outline_bbox_mm(pour.data.get("path")),
                "has_poured": True,
                "poured_id": poured_atom.id,
                "poured_line": poured_atom.winner.file_line,
                "poured_unit_mil": 10.0,
                "fills": fills_ir,
            }
        )

    # 附加披露：带明确网络的非 LINE/VIA/ARC/已建模POUR 铜类原生对象。
    unmodeled_copper: list[dict[str, Any]] = []
    # 白名单是已经进入 IR 的导体/网表记录；其余任何带明确 netName 的活跃原生
    # 记录都可能是未建模铜类（POLY/未覆铜POUR/FILL/RECT/REGION/FPC_FILL/
    # TEARDROP/CIRCLE 或未来新类型），统一保守披露，绝不冒充完整焊盘等价图。
    _modelled_copper_types = {"LINE", "ARC", "VIA", "PAD", "PAD_NET", "NET", "COMPONENT", "POURED"}
    for copper_atom in sec.active_atoms():
        if copper_atom.type in _modelled_copper_types:
            continue
        if copper_atom.type == "POUR" and copper_atom.id in poured_ids_handled:
            continue
        copper_data = copper_atom.data
        if not isinstance(copper_data, dict):
            continue
        raw_net = copper_data.get("netName")
        if not isinstance(raw_net, str) or not raw_net.strip():
            continue
        unmodeled_copper.append(
            {
                "id": copper_atom.id,
                "type": copper_atom.type,
                "pcb_uuid": sec.uuid,
                "file": rel_file,
                "line": copper_atom.winner.file_line,
                "net_name": raw_net.strip(),
                "layer_id": copper_data.get("layerId"),
            }
        )

    pcb_info = {
        "uuid": sec.uuid,
        "title": pcb_title,
        "file": rel_file,
        "component_count": len(components),
        "pad_count": len(pads),
        "track_count": len(tracks),
        "pour_count": len(pours),
        "net_count": len(net_names),
        "unmodeled_copper": unmodeled_copper,
    }
    return pcb_info, components, pads, tracks, outlines, silkscreens, pours, net_names


def _strict_finite_num(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    f = float(value)
    return f if math.isfinite(f) else None


def _convert_poured_subpath_to_mm(subpath: Any) -> tuple[list[Any] | None, str | None]:
    """将 POURED.pourFill.path 单条子路径从 10-mil 内部单位校验并换算为 mm。"""
    if not isinstance(subpath, list) or not subpath:
        return None, "empty_or_non_list_subpath"
    if subpath[0] == "CIRCLE":
        if len(subpath) != 4:
            return None, "malformed_circle_subpath"
        cx = _strict_finite_num(subpath[1])
        cy = _strict_finite_num(subpath[2])
        r = _strict_finite_num(subpath[3])
        if cx is None or cy is None or r is None or r <= 0:
            return None, "invalid_circle_geometry"
        return ["CIRCLE", poured_to_mm(cx), poured_to_mm(cy), poured_to_mm(r)], None

    if len(subpath) < 2:
        return None, "subpath_missing_start"
    x0 = _strict_finite_num(subpath[0])
    y0 = _strict_finite_num(subpath[1])
    if x0 is None or y0 is None:
        return None, f"unsupported_or_malformed_token:{subpath[0]!r}"
    out: list[Any] = [poured_to_mm(x0), poured_to_mm(y0)]
    i = 2
    saw_cmd = False
    while i < len(subpath):
        tok = subpath[i]
        if not isinstance(tok, str):
            return None, f"expected_command_at_{i}"
        if tok == "L":
            saw_cmd = True
            out.append("L")
            i += 1
            count = 0
            while i < len(subpath) and not isinstance(subpath[i], str):
                if i + 1 >= len(subpath):
                    return None, "odd_L_coordinate_count"
                nx = _strict_finite_num(subpath[i])
                ny = _strict_finite_num(subpath[i + 1])
                if nx is None or ny is None:
                    return None, "invalid_L_coordinate"
                out.extend((poured_to_mm(nx), poured_to_mm(ny)))
                i += 2
                count += 1
            if count == 0:
                return None, "empty_L_segment"
        elif tok == "ARC":
            saw_cmd = True
            if i + 3 >= len(subpath):
                return None, "truncated_ARC_segment"
            ang = _strict_finite_num(subpath[i + 1])
            ex = _strict_finite_num(subpath[i + 2])
            ey = _strict_finite_num(subpath[i + 3])
            if ang is None or ex is None or ey is None:
                return None, "invalid_ARC_parameter"
            out.extend(("ARC", ang, poured_to_mm(ex), poured_to_mm(ey)))
            i += 4
        else:
            return None, f"unsupported_or_malformed_token:{tok!r}"
    if not saw_cmd:
        return None, "subpath_without_commands"
    return out, None


def _pour_outline_bbox_mm(raw_path: Any) -> list[float] | None:
    """计算 TPcbPour.path（1 mil）外轮廓的保守 mm 外接矩形，供单位一致性校验。"""
    if not isinstance(raw_path, list) or not raw_path:
        return None
    sub = raw_path[0] if isinstance(raw_path[0], list) else raw_path
    if not isinstance(sub, list) or not sub:
        return None
    if sub[0] == "CIRCLE" and len(sub) == 4:
        cx = _strict_finite_num(sub[1])
        cy = _strict_finite_num(sub[2])
        r = _strict_finite_num(sub[3])
        if cx is None or cy is None or r is None or r <= 0:
            return None
        return [pcb_to_mm(cx - r), pcb_to_mm(cy - r), pcb_to_mm(cx + r), pcb_to_mm(cy + r)]
    if sub[0] == "R" and len(sub) >= 5:
        x = _strict_finite_num(sub[1])
        y = _strict_finite_num(sub[2])
        w = _strict_finite_num(sub[3])
        h = _strict_finite_num(sub[4])
        rot = _strict_finite_num(sub[5]) if len(sub) >= 6 else 0.0
        if x is None or y is None or w is None or h is None or rot is None:
            return None
        corners = [(x, y), (x + w, y), (x + w, y - h), (x, y - h)]
        if abs(rot % 360.0) > 1e-6:
            rad = math.radians(rot)
            ca, sa = math.cos(rad), math.sin(rad)
            corners = [
                (x + (px - x) * ca - (py - y) * sa, y + (px - x) * sa + (py - y) * ca)
                for px, py in corners
            ]
        xs = [c[0] for c in corners]
        ys = [c[1] for c in corners]
        return [pcb_to_mm(min(xs)), pcb_to_mm(min(ys)), pcb_to_mm(max(xs)), pcb_to_mm(max(ys))]

    if len(sub) < 2:
        return None
    cx0 = _strict_finite_num(sub[0])
    cy0 = _strict_finite_num(sub[1])
    if cx0 is None or cy0 is None:
        return None
    xs = [cx0]
    ys = [cy0]
    i = 2
    while i < len(sub):
        tok = sub[i]
        if tok == "L":
            i += 1
            while i + 1 < len(sub) and not isinstance(sub[i], str):
                nx = _strict_finite_num(sub[i])
                ny = _strict_finite_num(sub[i + 1])
                if nx is None or ny is None:
                    return None
                cx0, cy0 = nx, ny
                xs.append(cx0)
                ys.append(cy0)
                i += 2
        elif tok == "ARC" and i + 3 < len(sub):
            ang = _strict_finite_num(sub[i + 1])
            ex = _strict_finite_num(sub[i + 2])
            ey = _strict_finite_num(sub[i + 3])
            if ang is None or ex is None or ey is None:
                return None
            dx, dy = ex - cx0, ey - cy0
            chord = math.hypot(dx, dy)
            theta = math.radians(ang)
            if chord > 1e-9 and abs(ang) > 1e-9 and abs(ang) < 360.0 - 1e-9:
                half = theta / 2.0
                sin_h = math.sin(half)
                if abs(sin_h) > 1e-12:
                    h = (chord / 2.0) * (math.cos(half) / sin_h)
                    acx = (cx0 + ex) / 2.0 + h * (-dy / chord)
                    acy = (cy0 + ey) / 2.0 + h * (dx / chord)
                    r = chord / (2.0 * abs(sin_h))
                    a0 = math.atan2(cy0 - acy, cx0 - acx)
                    for card in (0.0, math.pi / 2.0, math.pi, -math.pi / 2.0):
                        if theta > 0:
                            d = (card - a0) % (2.0 * math.pi)
                            on = d <= theta + 1e-9 or d >= 2.0 * math.pi - 1e-9
                        else:
                            d = (a0 - card) % (2.0 * math.pi)
                            on = d <= -theta + 1e-9 or d >= 2.0 * math.pi - 1e-9
                        if on:
                            xs.append(acx + r * math.cos(card))
                            ys.append(acy + r * math.sin(card))
            cx0, cy0 = ex, ey
            xs.append(cx0)
            ys.append(cy0)
            i += 4
        else:
            return None
    return [pcb_to_mm(min(xs)), pcb_to_mm(min(ys)), pcb_to_mm(max(xs)), pcb_to_mm(max(ys))]


def _parse_pcb_path_bbox(path: Any) -> tuple[float, float, float, float] | None:
    """解析 PCB path（如 ['R', x, y, w, h, ...] 或 ['M', x, y, 'L', ...]）的外接矩形（mil）。"""
    if not isinstance(path, list) or not path:
        return None
    if path[0] == "R" and len(path) >= 5:
        # R 路径参数畸形（字符串化/null/结构化）时跳过该板框碎片，避免崩溃或错误 bbox。
        if not all(_is_number(v) for v in path[1:5]):
            return None
        x = _f(path[1])
        y = _f(path[2])
        w = _f(path[3])
        h = _f(path[4])
        return min(x, x + w), min(y, y - h), max(x, x + w), max(y, y - h)

    nums = [_f(v) for v in path if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if len(nums) >= 4:
        xs = nums[0::2]
        ys = nums[1::2]
        return min(xs), min(ys), max(xs), max(ys)
    return None


def _outline_path_geometry(path: Any) -> dict[str, Any]:
    """RC3：把板框原始 path 分类为 rect / polyline / curve / unknown 并给出 mm 顶点。

    供 board_outline_unchanged 做精确轮廓比较：线性轮廓（矩形/折线）逐顶点比较；
    含圆弧/贝塞尔（A/C/Q/B/S/T）或无法识别的轮廓标记为 curve/unknown，由断言层
    显式披露为 INCONCLUSIVE，绝不以外接矩形相等冒充轮廓等价。
    """
    if not isinstance(path, list) or not path:
        return {"kind": "unknown", "points_mm": [], "closed": False, "commands": []}
    upper = [t.upper() for t in path if isinstance(t, str)]
    if any(c in ("A", "C", "Q", "B", "S", "T") for c in upper):
        return {"kind": "curve", "points_mm": [], "closed": False, "commands": upper}
    if upper and upper[0] == "R" and len(path) >= 5 and all(_is_number(v) for v in path[1:5]):
        x, y, w, h = (_f(v) for v in path[1:5])
        pts = [(x, y), (x + w, y), (x + w, y - h), (x, y - h)]
        return {
            "kind": "rect",
            "points_mm": [[pcb_to_mm(a), pcb_to_mm(b)] for a, b in pts],
            "closed": True,
            "commands": upper,
        }
    if upper and all(c in ("M", "L", "Z") for c in upper):
        pts: list[list[float]] = []
        cur: str | None = None
        buf: list[float] = []
        closed = False
        for t in path:
            if isinstance(t, str):
                cu = t.upper()
                if cu == "Z":
                    closed = True
                elif cu in ("M", "L"):
                    cur = cu
                    buf = []
                continue
            if _is_number(t) and cur in ("M", "L"):
                buf.append(_f(t))
                if len(buf) == 2:
                    pts.append([pcb_to_mm(buf[0]), pcb_to_mm(buf[1])])
                    buf = []
        if len(pts) >= 2:
            if pts[0] == pts[-1]:
                closed = True
            return {"kind": "polyline", "points_mm": pts, "closed": closed, "commands": upper}
    return {"kind": "unknown", "points_mm": [], "closed": False, "commands": upper}


def _build_silkscreen_entry(
    *,
    item_id: str,
    text: str,
    layer_id: int,
    x: float,
    y: float,
    font_size_mil: float,
    angle: float,
    origin: str,
    component_designator: str | None,
    pcb_title: str,
    pcb_uuid: str,
    file: str,
    line: int,
) -> dict[str, Any]:
    """构建 PCB 丝印文本条目及按 origin + angle 旋转后的包围盒（单位：mil / mm）。"""
    height = max(font_size_mil, 10.0)
    width = max(len(text) * height * 0.55, height)

    origin_upper = origin.upper()
    if "RIGHT" in origin_upper:
        lx0, lx1 = -width, 0.0
    elif "CENTER" in origin_upper:
        lx0, lx1 = -width / 2.0, width / 2.0
    else:
        lx0, lx1 = 0.0, width

    if "TOP" in origin_upper:
        ly0, ly1 = -height, 0.0
    elif "MIDDLE" in origin_upper:
        ly0, ly1 = -height / 2.0, height / 2.0
    else:
        ly0, ly1 = 0.0, height

    corners = [
        _transform_local_point(lx, ly, x, y, angle)
        for lx, ly in ((lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1))
    ]
    min_x = min(c[0] for c in corners)
    max_x = max(c[0] for c in corners)
    min_y = min(c[1] for c in corners)
    max_y = max(c[1] for c in corners)
    return {
        "id": item_id,
        "pcb": pcb_title,
        "pcb_uuid": pcb_uuid,
        "file": file,
        "line": line,
        "layer_id": layer_id,
        "text": text,
        "component_designator": component_designator,
        "x_mil": pcb_to_mil(x),
        "y_mil": pcb_to_mil(y),
        "x_mm": pcb_to_mm(x),
        "y_mm": pcb_to_mm(y),
        "min_x_mm": pcb_to_mm(min_x),
        "min_y_mm": pcb_to_mm(min_y),
        "max_x_mm": pcb_to_mm(max_x),
        "max_y_mm": pcb_to_mm(max_y),
    }


def _build_pad_entry(
    pad_id: str,
    pad_data: dict[str, Any],
    cx: float,
    cy: float,
    net_name: str | None,
    component_id: str | None,
    component_designator: str | None,
    source: str,
    file: str,
    line: int,
    pcb_uuid: str | None = None,
    local_transform: tuple[float, float, float] | None = None,
) -> dict[str, Any]:
    """构建结构化焊盘字典。

    尺寸型焊盘保持原有 width/height 语义。原生 POLYGON 焊盘没有 width/height：
    这里保留 shape、geometry_type、原始 path 与计算后的几何/外接框，尺寸字段为
    ``None``（不会静默置 0）。封装内焊盘用 ``local_transform=(x, y, angle)``
    把路径顶点从封装局部坐标变换到 PCB 全局坐标；顶层独立焊盘直接用原始坐标。
    """
    hole = pad_data.get("hole") if isinstance(pad_data.get("hole"), dict) else None
    default_pad = pad_data.get("defaultPad") if isinstance(pad_data.get("defaultPad"), dict) else {}
    shape = default_pad.get("padType")
    is_polygon = shape == "POLYGON"
    pad_w: float | None = None if is_polygon else _f(default_pad.get("width"), 0.0)
    pad_h: float | None = None if is_polygon else _f(default_pad.get("height"), 0.0)
    hole_w = _f(hole.get("width"), 0.0) if hole else 0.0
    hole_h = _f(hole.get("height"), 0.0) if hole else 0.0
    entry: dict[str, Any] = {
        "id": pad_id,
        "num": pad_data.get("num"),
        "source": source,
        "pcb_uuid": pcb_uuid,
        "file": file,
        "line": line,
        "component_id": component_id,
        "component_designator": component_designator,
        "net_name": net_name,
        "layer_id": pad_data.get("layerId"),
        "pad_type": pad_data.get("padType"),
        "shape": shape,
        "width_mm": pcb_to_mm(pad_w) if pad_w is not None else None,
        "height_mm": pcb_to_mm(pad_h) if pad_h is not None else None,
        "hole_width_mm": pcb_to_mm(hole_w),
        "hole_height_mm": pcb_to_mm(hole_h),
        "center_x_mil": pcb_to_mil(cx),
        "center_y_mil": pcb_to_mil(cy),
        "center_x_mm": pcb_to_mm(cx),
        "center_y_mm": pcb_to_mm(cy),
        "plated": bool(pad_data.get("plated", True)),
    }
    # 附加几何字段（不改既有 width/height/layer_id 语义）：用于物理连通等有限
    # 几何规则保守判断焊盘是否属于可精确建模的轴对齐矩形。旋转为封装实例角度
    # 与原生 padAngle 的合成；未识别的附加结构显式保留，不由规则猜测。
    pad_angle = _f(pad_data.get("padAngle"), 0.0)
    component_angle = _f(local_transform[2], 0.0) if local_transform is not None else 0.0
    special_pad = pad_data.get("specialPad")
    if special_pad is None:
        special_types: list[Any] = []
    elif isinstance(special_pad, list):
        special_types = list(special_pad)
    else:
        special_types = [special_pad]
    entry.update(
        {
            "rotation_deg": round((pad_angle + component_angle) % 360.0, 6),
            "pad_angle_deg": round(pad_angle % 360.0, 6),
            "pad_offset_x_mm": pcb_to_mm(_f(pad_data.get("padOffsetX"), 0.0)),
            "pad_offset_y_mm": pcb_to_mm(_f(pad_data.get("padOffsetY"), 0.0)),
            "corner_radius_mm": pcb_to_mm(_f(default_pad.get("radius"), 0.0)),
            "hole_type": hole.get("holeType") if hole else None,
            "hole_corner_radius_mm": pcb_to_mm(_f(hole.get("cornerRadius"), 0.0)) if hole else 0.0,
            "hole_relative_angle_deg": round(_f(pad_data.get("relativeAngle"), 0.0) % 360.0, 6),
            "special_pad_types": special_types,
        }
    )
    if is_polygon:
        raw_path = default_pad.get("path")
        analysis = analyze_pad_path(raw_path)
        # 能进入 IR 的活跃 PAD 已由 log_parser 校验；这里仍显式 fail-closed，
        # 防止直接调用/手工 IR 把未验证的路径当作已支持几何。
        if not analysis.ok:
            raise ValueError(f"PAD {pad_id} 的 POLYGON path 未通过几何分析: {analysis.message or analysis.issue_kind}")
        ox, oy, rot = local_transform if local_transform is not None else (0.0, 0.0, 0.0)
        entry["geometry_type"] = analysis.geometry_type
        entry["raw_path"] = list(analysis.raw_path or [])
        if analysis.geometry_type == "polygon":
            local_points = list(analysis.points_mil or ())
            if local_transform is not None:
                global_points = [
                    _transform_local_point(px, py, ox, oy, rot) for px, py in local_points
                ]
            else:
                global_points = local_points
            min_x = min(p[0] for p in global_points)
            min_y = min(p[1] for p in global_points)
            max_x = max(p[0] for p in global_points)
            max_y = max(p[1] for p in global_points)
            entry["polygon_points_mil"] = [[px, py] for px, py in global_points]
            entry["polygon_points_mm"] = [
                [pcb_to_mm(px), pcb_to_mm(py)] for px, py in global_points
            ]
            entry["closed"] = analysis.closed
        else:
            # POLYGON path 的 ["CIRCLE", cx, cy, r] 原生整圆形；旋转不改圆的 bbox。
            pcx, pcy, radius = analysis.circle_mil or (0.0, 0.0, 0.0)
            if local_transform is not None:
                pcx, pcy = _transform_local_point(pcx, pcy, ox, oy, rot)
            min_x, min_y = pcx - radius, pcy - radius
            max_x, max_y = pcx + radius, pcy + radius
            entry["circle_mil"] = [pcx, pcy, radius]
            entry["circle_mm"] = [pcb_to_mm(pcx), pcb_to_mm(pcy), pcb_to_mm(radius)]
        entry["bbox_mil"] = [min_x, min_y, max_x, max_y]
        entry["bbox_mm"] = [
            pcb_to_mm(min_x), pcb_to_mm(min_y), pcb_to_mm(max_x), pcb_to_mm(max_y)
        ]
    return entry
