"""覆盖率披露与有效配置查询。

回答评审核心质疑：「0 error 是工程没问题，还是解析器把对象忽略了？」
每份体检报告附带 coverage 节，自证：
- 解析覆盖了多少文档/记录，多少被跳过/降级/删除/覆盖；
- 每条规则是 executed（实际检查了多少对象）/ na（无支持对象）/ disabled（配置关闭）；
- 生效配置来自哪条优先级链、内容哈希是什么、哪些规则被关闭。

coverage_status 三态（仅描述解析覆盖，不等价于规则/DRC 全覆盖）：
- FULL：文档与已知记录全解析，unknown=0、解析错误=0，且只剩无损规范化提示
  （例如把首尾闭合的分片板框合并并保留原始 fragments）；
- PARTIAL：主体解析但存在 unknown/真实降级/解析错误/未解析文档；
- MINIMAL：documents_parsed==0 或 records_recognized==0（空工程/异常工程，
  即使 0 findings 也不得与好板 FULL 同绿）。

规则无法正确分析的原生变体不改写解析覆盖率，而是在对应 rule 条目下通过
``indeterminate_objects`` 披露；它们既不算已检查，也不被当作不存在。
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import zipfile
from pathlib import Path
from typing import Any

from .rules import CANONICAL_RULE_IDS, canonical_rule_id
from .rules_config import PROJECT_CONFIG_FILENAME, rule_enabled

COVERAGE_SCHEMA_VERSION = "eprj3-doctor.coverage/v1"


def _rule_support(
    ir: dict[str, Any], rule_key: str, rcfg: dict[str, Any] | None = None
) -> tuple[int, str, bool]:
    """返回 (objects_checked, na_reason, force_na)。

    force_na=True 表示无论对象数多少都判 na（如 E005/W003 在无 PCB 文档时）。
    objects_checked 为该规则实际检查的对象数；na_reason 在 na 时写明缺哪类支持对象。
    """
    pcb = ir.get("pcb", {})
    pcb_docs = pcb.get("documents", [])
    if rule_key == "sch_pcb_consistency" and not pcb_docs:  # E005：无 PCB 文档不检查
        return 0, "无 PCB 文档（纯原理图工程不检查一致性）", True
    if rule_key == "board_outline_missing" and not pcb_docs:  # W003
        return 0, "无 PCB 文档", True

    from .rules import rule_objects_checked

    count = rule_objects_checked(ir, rule_key, rcfg or {})
    if count > 0:
        return count, "已执行", False
    reasons = {
        "unconnected_net_or_pin": "无实际参与检查的未标记 NC 原理图引脚或需检查的 PCB 焊盘",
        "duplicate_or_missing_designator": "无原理图器件或 PCB 元件",
        "missing_footprint": "无原理图器件或 PCB 元件（或均应 Convert to PCB=no 而不检查）",
        "silkscreen_clearance": "无丝印对象",
        "track_width_current": "无 LINE/ARC 走线",
        "bom_and_lcsc_part": "无纳入 BOM 的原理图器件",
        "sch_pcb_consistency": "无可比较的已确认板归属器件（关联未知对象不参与比较）",
        "board_outline_missing": "无 PCB 文档",
        "clearance": "无同导电层（1/2/12）且已知网络的 LINE 走线候选（E006 不覆盖焊盘/ARC/VIA/无网络走线）",
        "annular_ring": "无同心圆形孔候选（需电镀圆焊盘带圆孔或直径完整的 VIA；纯 SMD 表贴不执行）",
        "testpoint_coverage": "无带焊盘且匹配 net_patterns 的网络候选",
        "net_connectivity": "无至少两个已分配网络的铜焊盘组成的多端网络（E007 仅检查未开始布线的保守子集）",
        "physical_connectivity": "无可完整建模的已布线多焊盘网络（E008 仅对同 PCB 内已有 LINE/ARC/VIA/已覆铜 POUR 且全部同网铜对象属于支持几何子集的网络建图；零布线网络归 E007；CENT/未知类型 ARC、未覆铜或非实心 POUR、POLY/FILL/POLYGON 或未知异形、缺失或非有限旋转角、槽孔或孔形不明的焊盘/非 NORMAL 或范围不明过孔/非铜层 LINE 等不完整网络不判定、不冒充通过）",
    }
    if rule_key in reasons:
        return 0, reasons[rule_key], False
    # 配置中出现但规则引擎未实现的规则键：如实判 na，不冒充已执行。
    return 0, "规则引擎未实现该规则键", True


def _build_rules_status(ir: dict[str, Any], cfg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """逐规则给出 executed / na / disabled 状态、原因与实际检查对象数。

    全部内置规则始终按固定注册表与 canonical ID 输出，不读取配置中的 `id`；
    即使调用方直接传入缺键/重排的配置，也不会漏掉内置 coverage 或让别名互相覆盖。
    未实现的多余配置键仍如实列出，但使用保留的 UNIMPLEMENTED 命名空间，不能
    冒用内置 ID（例如自定义 id=W001 不会覆盖丝印规则的执行状态）。
    """
    rules: dict[str, dict[str, Any]] = {}
    configured = cfg.get("rules", {}) if isinstance(cfg, dict) else {}
    if not isinstance(configured, dict):
        configured = {}
    entries = [(key, configured.get(key, {})) for key in CANONICAL_RULE_IDS]
    entries.extend(
        (key, rcfg) for key, rcfg in configured.items() if key not in CANONICAL_RULE_IDS
    )
    from .rules import rule_indeterminate_objects

    for key, raw_rcfg in entries:
        rcfg = raw_rcfg if isinstance(raw_rcfg, dict) else {}
        rule_id = canonical_rule_id(key)
        if not rule_enabled(rcfg, default=(key not in ("testpoint_coverage", "net_connectivity", "physical_connectivity"))):
            rules[key] = {
                "rule_id": rule_id,
                "status": "disabled",
                "reason": "配置关闭（enabled=false）",
                "objects_checked": 0,
            }
            continue
        count, na_reason, force_na = _rule_support(ir, key, rcfg)
        indeterminate = rule_indeterminate_objects(ir, key, rcfg)
        if force_na or count == 0:
            reason = na_reason
            if indeterminate:
                reason = f"{reason}；另有 {len(indeterminate)} 个原生几何对象不可判定"
            rules[key] = {
                "rule_id": rule_id,
                "status": "na",
                "reason": reason,
                "objects_checked": 0,
            }
            # NA 也要披露有限 DFM 子集边界：无候选 ≠ 完整 DFM/DRC 通过。
            if key in _DFM_SCOPE_NOTES:
                rules[key]["scope_note"] = _scope_note_for(key, configured)
                rules[key]["full_drc_equivalent"] = False
        else:
            assoc = (ir.get("board_association") or {}).get("unknown") or []
            reason = "已执行"
            if key == "sch_pcb_consistency" and assoc:
                reason = f"已执行（板级作用域；关联不明对象未参与比较: {len(assoc)}）"
            if indeterminate:
                reason = f"{reason}；另有 {len(indeterminate)} 个原生几何对象不可判定"
            entry = {
                "rule_id": rule_id,
                "status": "executed",
                "reason": reason,
                "objects_checked": count,
            }
            # TD-005：有限 DFM 子集的能力边界机器可读披露——executed/无 finding ≠ 完整 DFM 通过。
            if key in _DFM_SCOPE_NOTES:
                entry["scope_note"] = _scope_note_for(key, configured)
                entry["full_drc_equivalent"] = False
            rules[key] = entry
        if indeterminate:
            rules[key]["indeterminate_objects"] = indeterminate
            rules[key]["indeterminate_count"] = len(indeterminate)
            rules[key]["scope_complete"] = False
    return rules


# 有限几何子集规则的显式不覆盖声明（随覆盖诊断进入 CLI/报告/MCP，防止把子集通过描述成完整 DFM 通过）。
_DFM_SCOPE_NOTES = {
    "clearance": "E006 仅覆盖同导电层异网 LINE↔LINE 铜边间距；pad–pad / pad–track / VIA / ARC / 铺铜 / 槽孔间距不覆盖。"
                 "无 E006 finding 不等于完整 DRC 通过（Project REAL T02：官方 DRC 检出 R8_1↔J2_4 焊盘间距 2.1mil<6mil，离线 E006 未覆盖）。",
    "annular_ring": "W004 仅覆盖同心圆形孔子集孔环；偏心/槽孔/非圆/无铜孔不覆盖。",
    "physical_connectivity": "E008 仅对同一物理 PCB 内 ≥2 个电镀铜焊盘且已有带网络 LINE/ARC/VIA/已覆铜 POUR 的网络，在全部同网铜对象均可完整建模时按实际铜接触建图。"
                             "支持子集：Top/Bottom 上任意有限旋转角的无孔 RECT/ELLIPSE/OVAL SMD 焊盘；电镀、NORMAL、Multi(12)、圆形 ROUND 钻孔且外铜为任意有限旋转角 RECT/ELLIPSE/OVAL 的通孔焊盘（按外铜实心形贯通 Top/Bottom 及 Inner1–32 参与同网接触，孔壁不单独扣除，与既有贯通 VIA 同口径）；Top(1)/Bottom(2)/Inner1–32(15–46) 铜层 LINE、两点圆弧 DOT ARC、实心 SOLID POUR（带实心填充 POURED 结果，按奇偶规则与独立 pourFill 铜岛建图）、圆形 NORMAL 全贯通 VIA；"
                             "坐标/线宽/半径/距离统一 mm，接触容差 contact_tolerance_mm（默认 0.001 mm）。"
                             "零布线多焊盘网络归 E007，不由 E008 重复报告。"
                             "CENT/未知 ARC、未覆铜 POUR（无 POURED）、非实心/描边网格覆铜、POURED 单位或边界不匹配、POLY/FILL、POLYGON/未知形状/缺失或非有限旋转角/槽孔或非圆孔/层范围不明有孔焊盘、圆角/偏移超容差/特殊焊盘、"
                             "非圆形或盲埋/范围不明/缺类型过孔、缺层或非铜层 LINE 等一律不判定并披露 indeterminate_objects；"
                             "E008 executed/无 finding 不等于整板完整物理连通或投板 DRC 通过。",
}


def _scope_note_for(key: str, configured: dict[str, Any]) -> str:
    note = _DFM_SCOPE_NOTES[key]
    if key == "physical_connectivity":
        e007_cfg = configured.get("net_connectivity", {})
        if not rule_enabled(e007_cfg, default=False):
            note += (
                " 当前生效配置中 E007 未启用：零布线多焊盘网络不在 E008 范围内，"
                "E008 不会代为检查或报告这些网络。"
            )
    return note


def _effective_config(
    ir: dict[str, Any],
    cfg: dict[str, Any],
    *,
    profile: str | None,
    config_path: str | Path | None,
) -> dict[str, Any]:
    """重建实际生效的配置优先级链、内容哈希与关闭规则清单。

    优先级：DEFAULT < profile < 项目 .eprj3doctor.json.rules < 显式 config_path。
    sources 按实际参与加载的层列出；sha256 覆盖完整生效配置（含阈值），
    可用于跨报告比对配置是否一致。
    """
    project_dir = ir.get("project", {}).get("root_dir")
    proj_cfg: dict[str, Any] = {}
    project_file_present = False
    if project_dir:
        p = Path(project_dir) / PROJECT_CONFIG_FILENAME
        if p.is_file():
            project_file_present = True
            try:
                loaded = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                loaded = {}
            if isinstance(loaded, dict):
                proj_cfg = loaded

    effective_profile = profile if profile is not None else proj_cfg.get("profile")
    sources = ["default"]
    if isinstance(effective_profile, str) and effective_profile:
        sources.append(f"profile:{effective_profile}")
    if project_file_present:
        sources.append(f"project:{PROJECT_CONFIG_FILENAME}")
    if config_path is not None:
        sources.append(f"config:{config_path}")

    canonical = json.dumps(cfg, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    sha256 = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    disabled_rules = sorted(
        key
        for key, rcfg in cfg.get("rules", {}).items()
        if isinstance(rcfg, dict)
        and not rule_enabled(rcfg, default=(key not in ("testpoint_coverage", "net_connectivity", "physical_connectivity")))
    )
    return {
        "profile": effective_profile if isinstance(effective_profile, str) else None,
        "sources": sources,
        "sha256": sha256,
        "disabled_rules": disabled_rules,
    }


def build_coverage(
    ir: dict[str, Any],
    cfg: dict[str, Any],
    report: dict[str, Any],
    *,
    profile: str | None = None,
    config_path: str | Path | None = None,
) -> dict[str, Any]:
    """构建覆盖率披露节。report 预留用于未来扩展（当前状态仅依赖 ir 与 cfg）。"""
    stats = ir.get("parse_stats", {})
    warnings = ir.get("parse_warnings", [])
    skipped = stats.get("skipped_objects", [])
    unknown = stats.get("unknown_record_types", {})
    assoc_unknown = (ir.get("board_association") or {}).get("unknown") or []

    discovered = int(stats.get("documents_discovered", 0))
    parsed = int(stats.get("documents_parsed", 0))
    recognized = int(stats.get("records_recognized", 0))
    head_errors = int(stats.get("head_parse_error_records", 0) or 0)
    payload_errors = int(stats.get("payload_parse_error_records", 0) or 0)
    malformed_lines = int(stats.get("malformed_record_lines", 0) or 0)
    unsupported_variants = int(stats.get("unsupported_native_variant_records", 0) or 0)
    malformed_payload = int(stats.get("malformed_payload_records", 0) or 0)
    parse_errors = int(
        stats.get("parse_error_records", head_errors + payload_errors + malformed_lines) or 0
    )
    # 无损规范化提示：分片板框合并仍保留全部 fragments/原始路径，记录没有丢失；
    # 它保留在 parse_warnings/skipped_objects 中供审计，但不应把“完整解析”降为 PARTIAL。
    non_degrading_reasons = {"fragmented_board_outline_merged"}
    degrading_warnings = [
        w for w in warnings
        if not (isinstance(w, dict) and w.get("reason") in non_degrading_reasons)
    ]
    degrading_skipped = [
        s for s in skipped
        if not (isinstance(s, dict) and s.get("reason") in non_degrading_reasons)
    ]

    if parsed == 0 or recognized == 0:
        status = "MINIMAL"
    elif (
        parsed == discovered
        and not unknown
        and not degrading_skipped
        and not degrading_warnings
        and not assoc_unknown
        and head_errors == 0
        and payload_errors == 0
        and parse_errors == 0
    ):
        status = "FULL"
    else:
        status = "PARTIAL"

    rules_status = _build_rules_status(ir, cfg)
    indeterminate_total = sum(
        int(entry.get("indeterminate_count", 0) or 0) for entry in rules_status.values()
    )

    return {
        "schema_version": COVERAGE_SCHEMA_VERSION,
        "documents_discovered": discovered,
        "documents_parsed": parsed,
        "records_encountered": int(stats.get("records_encountered", 0)),
        "records_recognized": recognized,
        "unknown_record_types": dict(unknown),
        "head_parse_error_records": head_errors,
        "payload_parse_error_records": payload_errors,
        "malformed_record_lines": malformed_lines,
        "unsupported_native_variant_records": unsupported_variants,
        "malformed_payload_records": malformed_payload,
        "parse_error_records": parse_errors,
        "deleted_records": int(stats.get("deleted_records", 0)),
        "overridden_records": int(stats.get("overridden_records", 0)),
        "parse_warnings_count": len(warnings),
        "skipped_objects_count": len(skipped),
        "skipped_objects": list(skipped),
        "rules": rules_status,
        "rule_indeterminate_objects_count": indeterminate_total,
        "coverage_status": status,
        "board_association_unknown": list(assoc_unknown),
        "effective_config": _effective_config(ir, cfg, profile=profile, config_path=config_path),
    }


_BUNDLE_README = """eprj3-doctor 脱敏诊断包
========================

本包用于向工具维护者反馈「覆盖率/解析」问题，可在不泄露工程隐私的前提下
复现 coverage_status 与规则覆盖判定。

包内文件
--------
- README.txt        本说明。
- environment.json  工具版本 / Python / 操作系统 / 平台 / 工程格式（仅 folder 等枚举）。
- coverage.json     覆盖率计数、未知记录类型、coverage_status，以及有效配置的
                    profile / sha256 / disabled_rules（不含阈值细节、不含来源路径）。
- warnings.json     跳过/降级对象的 reason + 文件类型（扩展名）+ 行号。
- findings.json     体检发现的 rule_id + subtype + 匿名对象 id + severity。

隐私边界（已去除）
------------------
- 坐标（x/y，mm/mil）、网络名、位号、器件型号、BOM、工程名、原文/message。
- 绝对路径与用户名：文件仅保留扩展名（如 .epcb2），不保留目录与文件名。
- 对象 id 以 sha1(原 id)[:12] 匿名化，不可逆还原原始 id。
- 有效配置仅保留 profile / sha256 / disabled_rules，不含具体阈值与来源路径。

注意：sha256 覆盖完整生效配置（含阈值），仅用于比对配置是否一致，不反推阈值。
"""


def _anon_id(raw: Any) -> str:
    """对象 id 匿名化：sha1(原 id)[:12]（十六进制，不含原始字符）。"""
    return hashlib.sha1(str(raw).encode("utf-8")).hexdigest()[:12]


def _finding_object_id(finding: dict[str, Any]) -> Any:
    """从 finding 中提取代表性原始对象 id（用于匿名化，绝不原样输出）。"""
    extra = finding.get("extra") or {}
    for key in ("pad_id", "track_id", "component_id"):
        if extra.get(key):
            return extra[key]
    pair_ids = extra.get("pair_ids")
    if isinstance(pair_ids, list) and pair_ids:
        return pair_ids[0]
    loc = finding.get("location") or {}
    return f"{loc.get('file')}:{loc.get('line')}"


def _finding_subtype(finding: dict[str, Any]) -> str:
    extra = finding.get("extra") or {}
    return str(
        extra.get("issue")
        or extra.get("scope")
        or extra.get("kind")
        or finding.get("rule_key")
        or ""
    )


def build_diagnostic_bundle(
    ir: dict[str, Any],
    report: dict[str, Any],
    coverage: dict[str, Any],
    *,
    tool_version: str,
) -> dict[str, str]:
    """构建脱敏诊断包内容（文件名 -> UTF-8 文本）。不含任何工程隐私字段。"""
    stats = ir.get("parse_stats", {})
    ec = coverage.get("effective_config", {})

    environment = {
        "tool_version": tool_version,
        "python": platform.python_version(),
        "os": os.name,
        "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
        "format": ir.get("project", {}).get("format"),
    }

    cov_payload = {
        "schema_version": coverage.get("schema_version"),
        "coverage_status": coverage.get("coverage_status"),
        "documents_discovered": coverage.get("documents_discovered"),
        "documents_parsed": coverage.get("documents_parsed"),
        "records_encountered": coverage.get("records_encountered"),
        "records_recognized": coverage.get("records_recognized"),
        "head_parse_error_records": coverage.get("head_parse_error_records"),
        "unsupported_native_variant_records": coverage.get("unsupported_native_variant_records"),
        "malformed_payload_records": coverage.get("malformed_payload_records"),
        "rule_indeterminate_objects_count": coverage.get("rule_indeterminate_objects_count"),
        "deleted_records": coverage.get("deleted_records"),
        "overridden_records": coverage.get("overridden_records"),
        "parse_warnings_count": coverage.get("parse_warnings_count"),
        "skipped_objects_count": coverage.get("skipped_objects_count"),
        "unknown_record_types": coverage.get("unknown_record_types", {}),
        "effective_config": {
            "profile": ec.get("profile"),
            "sha256": ec.get("sha256"),
            "disabled_rules": ec.get("disabled_rules", []),
        },
    }

    warnings_payload = [
        {
            "reason": s.get("reason"),
            "file_type": Path(s["file"]).suffix if s.get("file") else None,
            "line": s.get("line"),
        }
        for s in stats.get("skipped_objects", [])
    ]

    findings_payload = [
        {
            "rule_id": f.get("rule_id"),
            "subtype": _finding_subtype(f),
            "object_id": _anon_id(_finding_object_id(f)),
            "severity": f.get("severity"),
        }
        for f in report.get("findings", [])
    ]

    def _dump(obj: Any) -> str:
        return json.dumps(obj, ensure_ascii=False, indent=2)

    return {
        "README.txt": _BUNDLE_README,
        "environment.json": _dump(environment),
        "coverage.json": _dump(cov_payload),
        "warnings.json": _dump(warnings_payload),
        "findings.json": _dump(findings_payload),
    }


def write_diagnostic_bundle(
    bundle_path: str | Path,
    ir: dict[str, Any],
    report: dict[str, Any],
    coverage: dict[str, Any],
    *,
    tool_version: str,
) -> dict[str, Any]:
    """把脱敏诊断包写入 zip（标准库 zipfile），返回包内清单供 stdout 预览。"""
    contents = build_diagnostic_bundle(ir, report, coverage, tool_version=tool_version)
    path = Path(bundle_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, text in contents.items():
            zf.writestr(name, text)
    return {
        "path": str(path),
        "entries": [
            {"name": name, "bytes": len(text.encode("utf-8"))}
            for name, text in contents.items()
        ],
        "warnings_count": len(json.loads(contents["warnings.json"])),
        "findings_count": len(json.loads(contents["findings.json"])),
    }
