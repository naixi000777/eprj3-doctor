"""体检规则配置加载与默认规则集定义。"""

from __future__ import annotations

import copy
import json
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
    }
}


PROJECT_CONFIG_FILENAME = ".eprj3doctor.json"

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
    project_rules = project_cfg.get("rules")
    if project_rules is not None:
        if not isinstance(project_rules, dict):
            raise ValueError(f"项目配置文件 {PROJECT_CONFIG_FILENAME} 的 rules 必须是 JSON 对象")
        cfg = _deep_merge(cfg, {"rules": project_rules})

    # 3) 显式 config_path（最高优先级）
    if config_path is not None:
        path = Path(config_path)
        user_cfg = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(user_cfg, dict):
            raise ValueError(f"规则配置文件必须是 JSON 对象: {path}")
        cfg = _deep_merge(cfg, user_cfg)

    return cfg
