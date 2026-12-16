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
    }
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = _deep_merge(merged[k], v)
        else:
            merged[k] = copy.deepcopy(v)
    return merged


def load_rules_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """加载规则配置；未传路径时返回默认配置副本。"""
    if config_path is None:
        return copy.deepcopy(DEFAULT_RULES_CONFIG)
    path = Path(config_path)
    user_cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(user_cfg, dict):
        raise ValueError(f"规则配置文件必须是 JSON 对象: {path}")
    return _deep_merge(DEFAULT_RULES_CONFIG, user_cfg)
