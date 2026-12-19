"""坐标与尺寸单位换算模块。

官方 V3 格式约定：
- 原理图文档（SCH_PAGE、SYMBOL、SIMULATION）：1 单位 = 10 mil = 0.01 inch = 0.254 mm
- PCB / 封装文档（PCB、FOOTPRINT）：1 单位 = 1 mil = 0.0254 mm

容错约定（真实工程压测加固）：
- 历史版本 / 第三方导出工程可能出现缺失、字符串化、null 甚至结构化的坐标字段。
  所有换算入口统一走 :func:`safe_float`，非法值降级为默认值而非抛异常，
  保证「容错降级优于崩溃」。
"""

from __future__ import annotations

import math
from typing import Any

MIL_TO_MM = 0.0254
SCH_UNIT_IN_MIL = 10.0
SCH_UNIT_TO_MM = SCH_UNIT_IN_MIL * MIL_TO_MM  # 0.254 mm
POURED_UNIT_IN_MIL = 10.0
POURED_UNIT_TO_MM = POURED_UNIT_IN_MIL * MIL_TO_MM  # 0.254 mm


def safe_float(value: Any, default: float = 0.0, *, warn: list | None = None) -> float:
    """容错数值转换：把任意输入安全地转为有限 float。

    - int / float / 数值字符串 -> 对应 float；
    - None / 空串 / 布尔 / list / dict / 非数值字符串 / NaN / Inf -> ``default``。

    绝不抛异常。当输入「存在但非法」（非 None/空串）且提供 ``warn`` 列表时，
    追加一条 warning 级降级记录，供上层汇总到 ``parse_warnings``，不中断解析。
    """
    result = default
    ok = False
    if isinstance(value, bool):
        ok = False  # 布尔坐标/尺寸视为畸形字段
    elif isinstance(value, (int, float)):
        f = float(value)
        ok = math.isfinite(f)
        result = f if ok else default
    elif isinstance(value, str):
        s = value.strip()
        if s:
            try:
                f = float(s)
            except ValueError:
                ok = False
            else:
                ok = math.isfinite(f)
                result = f if ok else default
    if not ok and warn is not None and value is not None and value != "":
        warn.append(
            {
                "reason": "non_numeric_or_non_finite",
                "value": repr(value)[:120],
                "default": default,
            }
        )
    return result


def sch_to_mil(value: float | int) -> float:
    """将原理图坐标/长度（10 mil）换算为 mil。"""
    return round(safe_float(value) * SCH_UNIT_IN_MIL, 6)


def sch_to_mm(value: float | int) -> float:
    """将原理图坐标/长度（10 mil）换算为 mm。"""
    return round(safe_float(value) * SCH_UNIT_TO_MM, 6)


def pcb_to_mil(value: float | int) -> float:
    """将 PCB 坐标/长度（mil）规范化为 float mil。"""
    return round(safe_float(value), 6)


def pcb_to_mm(value: float | int) -> float:
    """将 PCB 坐标/长度（mil）换算为 mm。"""
    return round(safe_float(value) * MIL_TO_MM, 6)


def poured_to_mm(value: float | int) -> float:
    """将 POURED.pourFill.path 内部坐标（10 mil）换算为 mm。"""
    return round(safe_float(value) * POURED_UNIT_TO_MM, 6)