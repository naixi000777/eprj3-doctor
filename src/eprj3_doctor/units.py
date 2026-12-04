"""坐标与尺寸单位换算模块。

官方 V3 格式约定：
- 原理图文档（SCH_PAGE、SYMBOL、SIMULATION）：1 单位 = 10 mil = 0.01 inch = 0.254 mm
- PCB / 封装文档（PCB、FOOTPRINT）：1 单位 = 1 mil = 0.0254 mm
"""

from __future__ import annotations

MIL_TO_MM = 0.0254
SCH_UNIT_IN_MIL = 10.0
SCH_UNIT_TO_MM = SCH_UNIT_IN_MIL * MIL_TO_MM  # 0.254 mm


def sch_to_mil(value: float | int) -> float:
    """将原理图坐标/长度（10 mil）换算为 mil。"""
    return round(float(value) * SCH_UNIT_IN_MIL, 6)


def sch_to_mm(value: float | int) -> float:
    """将原理图坐标/长度（10 mil）换算为 mm。"""
    return round(float(value) * SCH_UNIT_TO_MM, 6)


def pcb_to_mil(value: float | int) -> float:
    """将 PCB 坐标/长度（mil）规范化为 float mil。"""
    return round(float(value), 6)


def pcb_to_mm(value: float | int) -> float:
    """将 PCB 坐标/长度（mil）换算为 mm。"""
    return round(float(value) * MIL_TO_MM, 6)
