"""体检规则配置加载与默认规则集定义。"""

from __future__ import annotations

import copy
import json
import math
import re
from pathlib import Path
from typing import Any

DEFAULT_RULES_CONFIG: dict[str, Any] = {
    "rules": {
        "unconnected_net_or_pin": {
            "id": "E001",
            "name": "未连接网络 / 悬空引脚",
            "enabled": True,
            "severity": "error",
            "check_sch_dangling_pins": True,
            "check_pcb_unassigned_pads": True,
            "check_single_pin_nets": True,
            "pin_snap_tolerance_10mil": 0.5,
        },
        "duplicate_or_missing_designator": {
            "id": "E002",
            "name": "位号重复 / 缺失",
            "enabled": True,
            "severity": "error",
            "placeholder_patterns": [r"\?$", r"^$"],
        },
        "missing_footprint": {
            "id": "E003",
            "name": "封装缺失",
            "enabled": True,
            "severity": "error",
            "respect_convert_to_pcb": True,
        },
        "silkscreen_clearance": {
            "id": "W001",
            "name": "丝印压焊盘 / 丝印出板框",
            "enabled": True,
            "severity": "warning",
            "pad_margin_mm": 0.05,
            "outline_margin_mm": 0.0,
        },
        "track_width_current": {
            "id": "E004",
            "name": "走线宽度与电流不匹配",
            "enabled": True,
            "severity": "error",
            "default_min_width_mm": 0.15,
            "copper_oz": 1.0,
            "temp_rise_c": 10.0,
            "net_rules": [
                {
                    "pattern": r"^(VCC|VDD|VBUS|VIN|5V|12V|24V|PWR.*)$",
                    "current_a": 1.0,
                    "min_width_mm": 0.30,
                }
            ],
        },
        "bom_and_lcsc_part": {
            "id": "W002",
            "name": "BOM 汇总与 LCSC C 号缺失",
            "enabled": True,
            "severity": "warning",
            "lcsc_pattern": r"^C\d+$",
            "respect_add_into_bom": True,
        },
        "sch_pcb_consistency": {
            "id": "E005",
            "name": "原理图与 PCB 位号不一致",
            "enabled": True,
            "severity": "error",
            "respect_convert_to_pcb": True,
            "check_missing_in_pcb": True,
            "check_extra_in_pcb": True,
        },
        "board_outline_missing": {
            "id": "W003",
            "name": "PCB 板框缺失",
            "enabled": True,
            "severity": "warning",
        },
        # DFM 产线级规则（判定几何/阈值来源/误报控制/不覆盖声明见 docs/DFM_RULES.md，查询日期 2026-12-16）。
        # 默认阈值实测保证 good-board 与 eprj3-example 在 standard 档 0 findings：
        # 好板仅 2 条同网 GND 走线（无异网 LINE 对），最小孔环 0.3048mm（圆形通孔焊盘）。
        "clearance": {
            "id": "E006",
            "name": "走线铜边间距预检查",
            "description": "有限几何范围的离线 DFM 预检查（LINE↔LINE），不替代投板前完整 DRC",
            "enabled": True,
            "severity": "error",
            # 常规档保守设计值约 6mil（嘉立创 EDA 安全间距 wiki 推荐留余量）。
            "min_clearance_mm": 0.15,
        },
        "annular_ring": {
            "id": "W004",
            "name": "孔环不足",
            "description": "同心圆形孔子集孔环预检查；偏心/槽孔/非圆/无铜孔不覆盖",
            "enabled": True,
            "severity": "warning",
            # 常规档保守设计值约 6mil；JLCPCB 博客建议外径-内径差 >=0.15mm（环 >=0.075mm），此处留足余量。
            "min_annular_ring_mm": 0.15,
        },
        "testpoint_coverage": {
            "id": "W005",
            "name": "测试点覆盖统计建议",
            "description": "未识别到显式测试点的指定网络清单（统计建议，不阻断）",
            # 统计建议级 opt-in：默认关闭以免打扰既有用户；precision 档开启。
            "enabled": False,
            "severity": "info",
            "net_patterns": [r"^(VCC|VDD|VBUS|VIN|5V|12V|3V3|GND)$"],
        },
        "net_connectivity": {
            "id": "E007",
            "name": "未连接网络（未布线多焊盘网络）",
            "description": "保守子集：至少两个已分配网络的铜焊盘，但该 PCB 作用域内没有任何带网络的 LINE/ARC/VIA；已开始布线或可能依赖铺铜的网络不在本子集判定",
            # 新规则先以显式 opt-in 发布，避免把历史只演练单一规则的半布线夹具
            # 突然变成大量 error；公开未布线样板用 --config 或项目配置开启。
            "enabled": False,
            "severity": "error",
        },
        "physical_connectivity": {
            "id": "E008",
            "name": "物理铜连通性（有限几何子图）",
            "description": "仅检查同一 PCB 内已有 LINE/ARC/VIA 且全部同网络铜对象属于支持几何子集的多焊盘网络；按实际铜接触建图，未完整建模的网络只披露不可判定，不判通过；零布线网络归 E007",
            # 与 E007 一致的显式 opt-in：默认关闭，历史夹具默认结果不变。
            "enabled": False,
            "severity": "error",
            # 所有距离/坐标统一为 mm；铜形边界距离不超过该值即视为接触。
            "contact_tolerance_mm": 0.001,
        },
    }
}


PROJECT_CONFIG_FILENAME = ".eprj3doctor.json"

# severity 白名单：规则引擎、覆盖率、汇总和 Studio 共用同一组语义。
VALID_SEVERITIES: frozenset[str] = frozenset({"error", "warning", "info"})


def rule_enabled(rcfg: Any, *, default: bool = True) -> bool:
    """规则是否启用（全链路统一语义）。

    合法配置只接受 JSON bool；缺省视为启用。仅严格布尔 False 关闭规则，
    其它非法真值/假值在直接调用引擎时按启用处理（fail-closed，且 coverage
    使用同一判定，绝不出现引擎 disabled 而 coverage executed 的分叉）。
    """
    if not isinstance(rcfg, dict):
        return default
    return rcfg.get("enabled", default) is not False

# 工艺配置档预设：profile 名 -> 规则覆盖 dict（深合并到 DEFAULT_RULES_CONFIG）。
# 阈值依据见 docs/PROFILES.md（嘉立创工艺能力页 + 嘉立创 EDA 安全间距 wiki，查询日期 2026-12-16）。
# 线宽为“设计规则阈值”而非板厂极限：常规档留余量（约 6mil），精密档贴近 1oz 双面 4mil 极限。
PROFILES: dict[str, dict[str, Any]] = {
    # 嘉立创常规工艺：等同当前默认（最小线宽 0.15mm、丝印余量 0.05mm）。
    "jlcpcb-standard": {},
    # 精密工艺档：允许更小线宽（default 0.10mm、电源网 0.12mm@0.5A），
    # 但丝印/板框余量更严（pad/outline 均 0.10mm）。面向低电流精密板。
    "jlcpcb-precision": {
        "rules": {
            "silkscreen_clearance": {
                "pad_margin_mm": 0.10,
                "outline_margin_mm": 0.10,
            },
            "track_width_current": {
                "default_min_width_mm": 0.10,
                "net_rules": [
                    {
                        "pattern": r"^(VCC|VDD|VBUS|VIN|5V|12V|24V|PWR.*)$",
                        "current_a": 0.5,
                        "min_width_mm": 0.12,
                    }
                ],
            },
            # DFM：间距贴近多层 3.5/3.5mil 极限（0.09mm）、孔环 0.10mm（约 4mil），并开启测试点建议。
            "clearance": {"min_clearance_mm": 0.09},
            "annular_ring": {"min_annular_ring_mm": 0.10},
            "testpoint_coverage": {"enabled": True},
        }
    },
    # 教学/打样宽松档：更少告警——关闭 W001/W002，放宽引脚吸附容差，
    # E004 清空电源网专项规则且 default 降到 0.10mm。
    "prototype-relaxed": {
        "rules": {
            "unconnected_net_or_pin": {"pin_snap_tolerance_10mil": 1.0},
            "silkscreen_clearance": {"enabled": False},
            "track_width_current": {
                "default_min_width_mm": 0.10,
                "net_rules": [],
            },
            "bom_and_lcsc_part": {"enabled": False},
            # DFM：间距/孔环放到双面 4mil 极限附近（0.10mm）；W005 保持默认关闭。
            "clearance": {"min_clearance_mm": 0.10},
            "annular_ring": {"min_annular_ring_mm": 0.10},
        }
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = _deep_merge(merged[k], v)
        else:
            merged[k] = copy.deepcopy(v)
    return merged


def _load_project_config(project_dir: str | Path | None) -> dict[str, Any]:
    """读取工程根目录 .eprj3doctor.json；不存在时返回空 dict。"""
    if project_dir is None:
        return {}
    path = Path(project_dir) / PROJECT_CONFIG_FILENAME
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"项目配置文件必须是 JSON 对象: {path}")
    return data


def _resolve_profile_name(name: Any, source: str) -> str:
    """校验 profile 名；未知或非空字符串以外的值抛 ValueError（中文列出可用名）。"""
    if not isinstance(name, str) or not name:
        raise ValueError(f"{source} 的 profile 必须是非空字符串，当前: {name!r}")
    if name not in PROFILES:
        available = "、".join(sorted(PROFILES))
        raise ValueError(f"未知工艺配置档 profile '{name}'（{source}）。可用配置档: {available}")
    return name


_COMMON_RULE_FIELDS = {"id", "name", "description", "enabled", "severity"}
_BOOL_RULE_FIELDS = {
    "check_sch_dangling_pins",
    "check_pcb_unassigned_pads",
    "check_single_pin_nets",
    "respect_convert_to_pcb",
    "respect_add_into_bom",
    "check_missing_in_pcb",
    "check_extra_in_pcb",
}
_NUMERIC_RULE_FIELDS = {
    "pin_snap_tolerance_10mil",
    "pad_margin_mm",
    "outline_margin_mm",
    "default_min_width_mm",
    "min_clearance_mm",
    "min_annular_ring_mm",
    "contact_tolerance_mm",
}
_POSITIVE_NUMERIC_RULE_FIELDS = {"copper_oz", "temp_rise_c"}
_REGEX_RULE_FIELDS = {"lcsc_pattern"}
_REGEX_LIST_RULE_FIELDS = {"placeholder_patterns", "net_patterns"}
_RULE_FIELDS: dict[str, set[str]] = {
    "unconnected_net_or_pin": {
        "check_sch_dangling_pins", "check_pcb_unassigned_pads", "check_single_pin_nets",
        "pin_snap_tolerance_10mil",
    },
    "duplicate_or_missing_designator": {"placeholder_patterns"},
    "missing_footprint": {"respect_convert_to_pcb"},
    "silkscreen_clearance": {"pad_margin_mm", "outline_margin_mm"},
    "track_width_current": {
        "default_min_width_mm", "copper_oz", "temp_rise_c", "net_rules",
    },
    "bom_and_lcsc_part": {"lcsc_pattern", "respect_add_into_bom"},
    "sch_pcb_consistency": {
        "respect_convert_to_pcb", "check_missing_in_pcb", "check_extra_in_pcb",
    },
    "board_outline_missing": set(),
    "clearance": {"min_clearance_mm"},
    "annular_ring": {"min_annular_ring_mm"},
    "testpoint_coverage": {"net_patterns"},
    "net_connectivity": set(),
    "physical_connectivity": {"contact_tolerance_mm"},
}


def _schema_error(path: str, message: str) -> ValueError:
    return ValueError(f"规则配置 {path} {message}")


def _validate_number(value: Any, path: str, *, positive: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise _schema_error(path, f"必须是有限数值，当前: {value!r}")
    if positive and value <= 0:
        raise _schema_error(path, f"必须大于 0，当前: {value!r}")
    if not positive and value < 0:
        raise _schema_error(path, f"必须大于等于 0，当前: {value!r}")


def _validate_regex(value: Any, path: str) -> None:
    if not isinstance(value, str):
        raise _schema_error(path, f"必须是正则表达式字符串，当前: {value!r}")
    try:
        re.compile(value)
    except re.error as exc:
        raise _schema_error(path, f"不是合法正则表达式: {exc}") from exc


def validate_rules_config(cfg: Any, *, source: str = "规则配置") -> dict[str, Any]:
    """对生效规则配置做严格 schema 校验，不合法时抛 ValueError（CLI 映射为配置错误退出 2）。"""
    if not isinstance(cfg, dict):
        raise ValueError(f"{source} 顶层必须是 JSON 对象")
    allowed_top = {"rules", "profile"}
    unknown_top = sorted(set(cfg) - allowed_top)
    if unknown_top:
        raise ValueError(f"{source} 顶层包含未知字段: {', '.join(unknown_top)}")
    if "profile" in cfg and cfg["profile"] is not None:
        if not isinstance(cfg["profile"], str) or cfg["profile"] not in PROFILES:
            raise ValueError(f"{source} 的 profile 非法: {cfg['profile']!r}")
    rules = cfg.get("rules")
    if not isinstance(rules, dict):
        raise ValueError(f"{source} 的 rules 必须是 JSON 对象（当前: {type(rules).__name__}）")

    for rule_key, rcfg in rules.items():
        path = f"rules.{rule_key}"
        if not isinstance(rule_key, str) or not rule_key:
            raise ValueError(f"{source} 的规则键必须是非空字符串")
        if not isinstance(rcfg, dict):
            raise ValueError(f"{source} 的 {path} 必须是 JSON 对象（当前: {type(rcfg).__name__}）")

        allowed = _COMMON_RULE_FIELDS | _RULE_FIELDS.get(rule_key, set())
        unknown_fields = sorted(set(rcfg) - allowed)
        if unknown_fields:
            raise _schema_error(f"{source} {path}", f"包含未知字段: {', '.join(unknown_fields)}")

        if "id" in rcfg and (not isinstance(rcfg["id"], str) or not rcfg["id"].strip()):
            raise _schema_error(f"{source} {path}.id", "必须是非空字符串")
        for text_field in ("name", "description"):
            if text_field in rcfg and not isinstance(rcfg[text_field], str):
                raise _schema_error(f"{source} {path}.{text_field}", "必须是字符串")
        if "enabled" in rcfg and not isinstance(rcfg["enabled"], bool):
            raise _schema_error(f"{source} {path}.enabled", f"必须是 JSON 布尔值 true/false，当前: {rcfg['enabled']!r}")
        if "severity" in rcfg:
            sev = rcfg["severity"]
            if not isinstance(sev, str) or sev not in VALID_SEVERITIES:
                raise _schema_error(
                    f"{source} {path}.severity",
                    f"只允许 {'/'.join(sorted(VALID_SEVERITIES))}，当前: {sev!r}",
                )

        for field in allowed & _BOOL_RULE_FIELDS:
            if field in rcfg and not isinstance(rcfg[field], bool):
                raise _schema_error(f"{source} {path}.{field}", f"必须是 JSON 布尔值，当前: {rcfg[field]!r}")
        for field in allowed & _NUMERIC_RULE_FIELDS:
            if field in rcfg:
                _validate_number(rcfg[field], f"{source} {path}.{field}")
        for field in allowed & _POSITIVE_NUMERIC_RULE_FIELDS:
            if field in rcfg:
                _validate_number(rcfg[field], f"{source} {path}.{field}", positive=True)
        for field in allowed & _REGEX_RULE_FIELDS:
            if field in rcfg:
                _validate_regex(rcfg[field], f"{source} {path}.{field}")
        for field in allowed & _REGEX_LIST_RULE_FIELDS:
            if field not in rcfg:
                continue
            value = rcfg[field]
            if not isinstance(value, list):
                raise _schema_error(f"{source} {path}.{field}", "必须是正则表达式字符串列表")
            for idx, pattern in enumerate(value):
                _validate_regex(pattern, f"{source} {path}.{field}[{idx}]")

        if rule_key == "track_width_current" and "net_rules" in rcfg:
            net_rules = rcfg["net_rules"]
            if not isinstance(net_rules, list):
                raise _schema_error(f"{source} {path}.net_rules", "必须是对象列表")
            for idx, nr in enumerate(net_rules):
                nr_path = f"{source} {path}.net_rules[{idx}]"
                if not isinstance(nr, dict):
                    raise _schema_error(nr_path, "必须是 JSON 对象")
                unknown_nr = sorted(set(nr) - {"pattern", "current_a", "min_width_mm"})
                if unknown_nr:
                    raise _schema_error(nr_path, f"包含未知字段: {', '.join(unknown_nr)}")
                if "pattern" in nr:
                    _validate_regex(nr["pattern"], f"{nr_path}.pattern")
                if "current_a" in nr:
                    _validate_number(nr["current_a"], f"{nr_path}.current_a")
                if "min_width_mm" in nr and nr["min_width_mm"] is not None:
                    _validate_number(nr["min_width_mm"], f"{nr_path}.min_width_mm")

    return cfg


def load_rules_config(
    config_path: str | Path | None = None,
    *,
    profile: str | None = None,
    project_dir: str | Path | None = None,
) -> dict[str, Any]:
    """按优先级加载规则配置：DEFAULT < profile < 项目文件.rules < 显式 config_path。

    - profile: 显式工艺配置档名（PROFILES 键）；与项目文件 .eprj3doctor.json 的
      profile 冲突时显式参数优先。
    - project_dir: 工程根目录；若存在 .eprj3doctor.json 则读取其 profile 与 rules。
    - config_path: 显式规则配置文件（最高优先级），保持旧调用 load_rules_config(path) 兼容。

    未知 profile 名抛 ValueError（中文信息列出可用配置档）。
    """
    cfg = copy.deepcopy(DEFAULT_RULES_CONFIG)
    project_cfg = _load_project_config(project_dir)

    # 1) 生效 profile：显式参数 > 项目文件.profile
    effective_profile = profile
    profile_source = "显式 profile 参数"
    if effective_profile is None:
        proj_profile = project_cfg.get("profile")
        if proj_profile is not None:
            effective_profile = proj_profile
            profile_source = f"项目文件 {PROJECT_CONFIG_FILENAME}"
    if effective_profile is not None:
        cfg = _deep_merge(cfg, PROFILES[_resolve_profile_name(effective_profile, profile_source)])

    # 2) 项目文件.rules 单条覆盖
    if "rules" in project_cfg:
        project_rules = project_cfg["rules"]
        if not isinstance(project_rules, dict):
            raise ValueError(f"项目配置文件 {PROJECT_CONFIG_FILENAME} 的 rules 必须是 JSON 对象")
        cfg = _deep_merge(cfg, {"rules": project_rules})

    # 3) 显式 config_path（最高优先级）
    if config_path is not None:
        path = Path(config_path)
        user_cfg = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(user_cfg, dict):
            raise ValueError(f"规则配置文件必须是 JSON 对象: {path}")
        if "rules" in user_cfg and not isinstance(user_cfg["rules"], dict):
            raise ValueError(f"规则配置文件 {path} 的 rules 必须是 JSON 对象")
        cfg = _deep_merge(cfg, user_cfg)

    return validate_rules_config(cfg, source=f"生效规则配置（{config_path or profile or 'default'}）")
