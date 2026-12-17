"""RC3 统一电气数值比较器（量纲感知 + Decimal 精确十进制归一化）。

修复两类错误 PASS：
- P0-1：不同电气量纲同数值（10kF 电容 vs 10kΩ 电阻）不得因数字相同而通过。
- P0-2：统一绝对容差 1e-9F(=1000pF) 吞没小容量差异（100pF vs 470pF）。

原则：
- 保留量纲/单位/倍率/规范值/原始值。
- 默认比较标称值等价性（Decimal 精确相等），不用跨量纲统一绝对容差。
- 显式用户容差（rel_tol）、器件物理制造容差、数值解析误差分开处理。
- 显式不同量纲 → dimension_mismatch（FAIL）；无单位值结合断言上下文/器件类别解释；
  可靠性不足 → INCONCLUSIVE；NaN/Infinity/非法 → invalid（不得错误 PASS）。
- 不根据位号首字母单独推断器件类型。CLI/MCP/Studio/HTML 共享本比较器。
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any

# 倍率（Decimal 精确）
_MULT = {
    "R": Decimal("1"), "k": Decimal("1e3"), "K": Decimal("1e3"),
    "M": Decimal("1e6"), "G": Decimal("1e9"), "m": Decimal("1e-3"),
    "u": Decimal("1e-6"), "n": Decimal("1e-9"), "p": Decimal("1e-12"), "f": Decimal("1e-15"),
}
_UNIT_DIM = {"F": "capacitance", "H": "inductance", "R": "resistance"}
_CONTEXT_DIM = {
    "resistance": "resistance", "resistor": "resistance",
    "capacitance": "capacitance", "capacitor": "capacitance",
    "inductance": "inductance", "inductor": "inductance",
}


def parse_electrical(raw: Any, context_category: str | None = None) -> dict[str, Any]:
    """归一化电气值为 {value:Decimal|None, dimension, unit, multiplier, raw, explicit_unit, error}。

    dimension: resistance/capacitance/inductance/dimensionless/unknown。
    无单位（仅倍率或纯数）→ dimensionless，可由 context_category 解析。
    """
    out = {"value": None, "dimension": "unknown", "unit": "", "multiplier": "1",
           "raw": raw, "explicit_unit": False, "error": None}
    if raw is None:
        out["error"] = "missing_value"; return out
    s = str(raw).strip()
    if not s:
        out["error"] = "empty_value"; return out
    s = s.replace("µ", "u").replace("μ", "u").replace("Ω", "R")
    # "10 kΩ" / "10 kohm" / "100 nF" 等等价书写归一（仅去除空白，不接受未知单位）。
    s = re.sub(r"\s+", "", s)
    # 量纲检测（显式单位）。词形单位必须先映射回 dimension/unit 再剥离，
    # 不能删掉 "ohm/farad/henry" 后把剩下的数字当无量纲值。
    dimension = "dimensionless"
    unit = ""
    word_unit = re.search(r"\s*(ohms?|farads?|henries|henry)\s*$", s, flags=re.I)
    if word_unit:
        word = word_unit.group(1).lower()
        if word.startswith("ohm"):
            dimension, unit = "resistance", "R"
        elif word.startswith("farad"):
            dimension, unit = "capacitance", "F"
        else:
            dimension, unit = "inductance", "H"
        s = s[:word_unit.start()].strip()
    elif re.search(r"F$", s):
        dimension, unit = "capacitance", "F"; s = s[:-1].strip()
    elif re.search(r"H$", s):
        dimension, unit = "inductance", "H"; s = s[:-1].strip()
    elif re.search(r"R$", s) and not re.search(r"\dR\d", s):
        dimension, unit = "resistance", "R"; s = s[:-1].strip()
    elif "R" in s:
        dimension, unit = "resistance", "R"
    elif re.fullmatch(r"\d+[kKM]\d+", s):
        # 电阻标记约定：4K7 / 10K 等嵌入式 k/K/M 倍率记法为电阻（非位号推断）
        dimension, unit = "resistance", "R"
    out["dimension"], out["unit"] = dimension, unit
    out["explicit_unit"] = dimension in ("resistance", "capacitance", "inductance")
    # 嵌入式乘数：4K7 / 4R7
    m = re.fullmatch(r"(\d+)([RkKMmpnu])(\d+)", s)
    if m:
        whole, mult, frac = m.groups()
        try:
            out["value"] = Decimal(f"{whole}.{frac}") * _MULT[mult]
            out["multiplier"] = mult
        except (InvalidOperation, KeyError):
            out["error"] = "invalid_number"
        return _apply_context(out, context_category)
    # 后缀乘数：4.7k / 4700 / 100n / 0.1u
    m = re.fullmatch(r"(\d*\.?\d+)([RkKMmpnu]?)", s)
    if m:
        num, mult = m.groups()
        try:
            d = Decimal(num)
            if not d.is_finite():
                out["error"] = "non_finite"; return out
            out["value"] = d * (_MULT[mult] if mult else Decimal("1"))
            out["multiplier"] = mult or "1"
        except (InvalidOperation, KeyError):
            out["error"] = "invalid_number"
        return _apply_context(out, context_category)
    # 未识别出显式单位的非法后缀（如 10V/10X）是未知量纲，不得留在
    # dimensionless 被 context_category 误当作无单位阻容感值。
    if not out["explicit_unit"]:
        out["dimension"], out["unit"] = "unknown", ""
    out["error"] = "uninterpretable_value"
    return out


def _apply_context(out: dict, context_category: str | None) -> dict:
    """无单位值结合上下文档位解析量纲（不猜测；仅当上下文明确）。"""
    resolved = _CONTEXT_DIM.get(context_category) if isinstance(context_category, str) else None
    if out["dimension"] == "dimensionless" and resolved is not None:
        out["resolved_dimension"] = resolved
    else:
        out["resolved_dimension"] = out["dimension"]
    return out


def compare_electrical(expected_raw: Any, actual_raw: Any, *,
                       rel_tol: Decimal | float | None = None,
                       context_category: str | None = None) -> dict[str, Any]:
    """量纲感知比较。返回 {status, equal, expected, actual, reason}。

    status: equal / not_equal / dimension_mismatch / inconclusive / invalid。
    默认标称值精确等价（Decimal）；rel_tol 为显式用户相对容差（与解析误差/制造容差分离）。
    """
    e = parse_electrical(expected_raw, context_category)
    a = parse_electrical(actual_raw, context_category)
    res = {"expected": e, "actual": a, "equal": None, "status": "invalid", "reason": None}
    if e["error"] or a["error"] or e["value"] is None or a["value"] is None:
        res["status"] = "invalid"
        res["reason"] = e["error"] or a["error"] or "missing_value"
        return res
    if not e["value"].is_finite() or not a["value"].is_finite():
        res["status"] = "invalid"; res["reason"] = "non_finite"; return res
    ed, ad = e["resolved_dimension"], a["resolved_dimension"]
    physical = ("resistance", "capacitance", "inductance")
    # 量纲冲突判定
    if ed in physical and ad in physical and ed != ad:
        res["status"] = "dimension_mismatch"; res["reason"] = f"{ed}_vs_{ad}"; res["equal"] = False
        return res
    if ed == "dimensionless" and ad in physical:
        # 数值不同 → 必然不等；数值相同但量纲未证实 → INCONCLUSIVE（不武断 PASS）
        if e["value"] != a["value"]:
            res["status"] = "not_equal"; res["reason"] = "value_mismatch"; res["equal"] = False
        else:
            res["status"] = "inconclusive"; res["reason"] = "expected_unitless_vs_explicit_unit"; res["equal"] = None
        return res
    if ad == "dimensionless" and ed in physical:
        if e["value"] != a["value"]:
            res["status"] = "not_equal"; res["reason"] = "value_mismatch"; res["equal"] = False
        else:
            res["status"] = "inconclusive"; res["reason"] = "actual_unitless_vs_explicit_unit"; res["equal"] = None
        return res
    # 同量纲（或均无单位）：Decimal 精确比较 / 显式相对容差
    if rel_tol is not None:
        rt = Decimal(str(rel_tol))
        diff = abs(e["value"] - a["value"])
        scale = max(abs(e["value"]), abs(a["value"]))
        equal = diff <= rt * scale if scale > 0 else diff == 0
    else:
        equal = e["value"] == a["value"]
    res["equal"] = equal
    res["status"] = "equal" if equal else "not_equal"
    res["reason"] = "nominal_equal" if equal else "value_mismatch"
    return res
