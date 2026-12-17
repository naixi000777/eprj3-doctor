"""RC3 M4：跨文档器件语义一致性审查（统一器件模型）。

Board → PCB 元件 → 对应原理图器件 → 属性记录 → BOM 采购身份 → 可验证物料规格。
对每个位号汇总 原理图/PCB/BOM 三方有效属性，逐项给出一致性状态：
  consistent           一致（两侧有效值归一后相等）
  confirmed_inconsistent 已确认不一致（两侧有效值归一后不等）
  missing              缺失（一侧或两侧无有效值）
  unverified           暂时无法验证（值无法可靠归一/身份歧义）
  not_applicable       不适用

有效值优先级：实例级 ATTR > 器件库 META。来源不明保持空，不编造数值。
采购一致性：属性改变但供应商编号/制造商型号未变 → 采购一致性风险/待核实。
不通过猜测 C 号/料号字符串确定电气参数；无可靠物料规格来源时保持 unverified。
"""

from __future__ import annotations

from typing import Any

from .design_tests import parse_component_value


def _effective_value(comp: dict | None, devices: dict) -> tuple[Any, str]:
    """返回 (有效原始值, 来源)。统一多来源解析：独立实例 ATTR > 内嵌 attrs > 器件库（TD-007/P0-1）。"""
    from .material_identity import effective_value
    return effective_value(comp, devices)


def _norm_status(sch_val: Any, pcb_val: Any) -> tuple[str, dict]:
    """比较两侧有效值，返回 (status, detail)。"""
    if sch_val is None and pcb_val is None:
        return "missing", {"sch": None, "pcb": None}
    if sch_val is None or pcb_val is None:
        return "missing", {"sch": sch_val, "pcb": pcb_val}
    from .electrical_value import compare_electrical
    cmp = compare_electrical(sch_val, pcb_val)
    detail = {"sch": sch_val, "pcb": pcb_val,
              "sch_dimension": cmp["expected"]["dimension"], "pcb_dimension": cmp["actual"]["dimension"]}
    if cmp["status"] == "equal":
        detail["normalized"] = str(cmp["expected"]["value"])
        return "consistent", detail
    if cmp["status"] in ("not_equal", "dimension_mismatch"):
        detail["reason"] = cmp["reason"]
        return "confirmed_inconsistent", detail
    # invalid / inconclusive：非数值（型号/文本）退化为字符串精确比较
    if str(sch_val).strip() == str(pcb_val).strip():
        return "consistent", {"sch": sch_val, "pcb": pcb_val, "compare": "string_exact"}
    return "unverified", {"sch": sch_val, "pcb": pcb_val, "reason": cmp["reason"] or "value_uninterpretable"}


def _resolve_board_uuid(boards: list[dict] | None, spec: str | None) -> str | None:
    """P0-4：把板指定符（板名/板UUID/PCB文档名/PCB UUID）准确解析为板 UUID。

    boards 条目可含 uuid（PCB 文档 uuid）、title（PCB 文档名）、board_uuid（板 uuid）。
    命中任一身份即返回对应板 uuid；指定符无法匹配任何已知板 → None（板不存在/无法关联）。
    绝不把未知板指定符当作板 uuid 直接回退全局。
    """
    if not spec:
        return None
    for b in boards or []:
        if spec in (b.get("uuid"), b.get("title"), b.get("board_uuid")):
            return b.get("board_uuid") or b.get("uuid")
    return None


def _find_comp(comps: list[dict], designator: str, board: str | None,
               boards: list[dict] | None = None) -> tuple[dict | None, str]:
    cands = [c for c in comps if c.get("designator") == designator]
    if board:
        if boards is not None:
            buuid = _resolve_board_uuid(boards, board)
            if buuid is None:
                return None, "board_not_found"   # 明确指定的板不存在 → 不回退全局
            # 板 uuid 可跨保存漂移，PCB 文档名稳定：板 uuid 或 PCB 文档名匹配（板级限定，非全局）。
            f = [c for c in cands if c.get("board_uuid") == buuid or c.get("pcb") == board]
            if not f and len(boards) == 1:
                # 单板工程原理图板关联丢失（board_uuid 空）：唯一板可按位号安全推断，
                # 不回退全局多板；多板工程不做此推断（禁止跨板盲配）。
                f = [c for c in cands if not c.get("board_uuid")]
        else:
            f = [c for c in cands if c.get("board_uuid") == board or c.get("pcb") == board]
        if not f:
            return None, "not_found"   # 板存在但该板无此位号 → 不回退全局
        cands = f
    if len(cands) == 1:
        return cands[0], "ok"
    if not cands:
        return None, "not_found"
    return None, "ambiguous"


def review_component(ir: dict[str, Any], designator: str, board: str | None = None,
                     baseline_ir: dict[str, Any] | None = None) -> dict[str, Any]:
    """统一器件跨文档审查：原理图/PCB/BOM 三方属性 + 逐项一致性 + 采购风险（含基线→当前变更风险）。"""
    devices = ir.get("devices", {})
    boards = ir.get("pcb", {}).get("documents", [])
    sch_comp, sch_err = _find_comp(ir.get("schematics", {}).get("components", []), designator, board, boards)
    pcb_comp, pcb_err = _find_comp(ir.get("pcb", {}).get("components", []), designator, board, boards)
    if sch_err == "ambiguous" or pcb_err == "ambiguous":
        return {"found": False, "designator": designator, "reason": "ambiguous_designator",
                "suggestion": "指定 board 消除同名位号歧义"}
    if "board_not_found" in (sch_err, pcb_err):
        return {"found": False, "designator": designator, "reason": "board_not_found",
                "suggestion": "指定的板不存在或无法关联，核实板名/PCB名/UUID"}
    if sch_comp is None and pcb_comp is None:
        return {"found": False, "designator": designator, "reason": "component_not_found"}

    sch_val, sch_src = _effective_value(sch_comp, devices)
    pcb_val, pcb_src = _effective_value(pcb_comp, devices)
    val_status, val_detail = _norm_status(sch_val, pcb_val)

    # BOM 行（按位号查找）
    bom_row = None
    for g in ir.get("_bom", []) or []:
        if designator in (g.get("designators") or []):
            bom_row = g
            break

    from .material_identity import resolve_component_identity, binding_residue, effective_attr

    def _attr(comp, key, dev_key):
        # 统一多来源有效采购身份（独立实例 ATTR > 内嵌 attrs > 器件库），与物料规格断言同路径（TD-003/P0-1）。
        return effective_attr(comp, devices, key)

    sch_mp = _attr(sch_comp, "manufacturer_part", "Manufacturer Part")
    pcb_mp = _attr(pcb_comp, "manufacturer_part", "Manufacturer Part")
    sch_sp = _attr(sch_comp, "supplier_part", "Supplier Part")
    pcb_sp = _attr(pcb_comp, "supplier_part", "Supplier Part")
    sch_ident = resolve_component_identity(sch_comp, devices, side="schematic")
    pcb_ident = resolve_component_identity(pcb_comp, devices, side="pcb")
    residue = ([{"side": "pcb", **c} for c in binding_residue(pcb_ident)]
               + [{"side": "schematic", **c} for c in binding_residue(sch_ident)])
    sch_fp = (sch_comp or {}).get("footprint_uuid")
    pcb_fp = (pcb_comp or {}).get("footprint_uuid")

    def _simple_status(a, b):
        if a is None and b is None:
            return "missing"
        if a is None or b is None:
            return "missing"
        return "consistent" if str(a).strip() == str(b).strip() else "confirmed_inconsistent"

    # 采购一致性风险：值不一致但采购身份未变
    procurement_risk = (val_status == "confirmed_inconsistent"
                        and _simple_status(sch_sp, pcb_sp) == "consistent"
                        and _simple_status(sch_mp, pcb_mp) == "consistent")

    # 基线→当前物料变更风险（核心逻辑，非仅实验脚本）：值相对基线改变但采购身份未变 → 待核实
    procurement_change_risk = False
    baseline_compare = None
    if baseline_ir is not None:
        b_sch, _ = _find_comp(baseline_ir.get("schematics", {}).get("components", []), designator, board)
        b_pcb, _ = _find_comp(baseline_ir.get("pcb", {}).get("components", []), designator, board)
        b_devices = baseline_ir.get("devices", {})
        b_val, _ = _effective_value(b_pcb, b_devices)
        if b_val is None:
            b_val, _ = _effective_value(b_sch, b_devices)
        b_sp = _attr(b_pcb, "supplier_part", "Supplier Part") or _attr(b_sch, "supplier_part", "Supplier Part")
        b_mp = _attr(b_pcb, "manufacturer_part", "Manufacturer Part") or _attr(b_sch, "manufacturer_part", "Manufacturer Part")
        cur_val = pcb_val if pcb_val is not None else sch_val
        cur_sp, cur_mp = pcb_sp or sch_sp, pcb_mp or sch_mp
        value_changed = _norm_status(b_val, cur_val)[0] == "confirmed_inconsistent"
        identity_unchanged = (_simple_status(b_sp, cur_sp) == "consistent"
                              and _simple_status(b_mp, cur_mp) == "consistent")
        procurement_change_risk = value_changed and identity_unchanged
        baseline_compare = {"baseline_value": b_val, "current_value": cur_val,
                            "baseline_supplier": b_sp, "current_supplier": cur_sp,
                            "baseline_manufacturer": b_mp, "current_manufacturer": cur_mp,
                            "value_changed": value_changed, "identity_unchanged": identity_unchanged}

    return {
        "found": True,
        "designator": designator,
        "board_uuid": (pcb_comp or sch_comp or {}).get("board_uuid"),
        "schematic": {"value": sch_val, "value_source": sch_src, "manufacturer_part": sch_mp,
                      "supplier_part": sch_sp, "footprint_uuid": sch_fp,
                      "file": (sch_comp or {}).get("file"), "line": (sch_comp or {}).get("line")},
        "pcb": {"value": pcb_val, "value_source": pcb_src, "manufacturer_part": pcb_mp,
                "supplier_part": pcb_sp, "footprint_uuid": pcb_fp,
                "file": (pcb_comp or {}).get("file"), "line": (pcb_comp or {}).get("line")},
        "bom": {"value": (bom_row or {}).get("value"), "lcsc_part": (bom_row or {}).get("lcsc_part"),
                "manufacturer_part": (bom_row or {}).get("manufacturer_part"),
                "device_title": (bom_row or {}).get("device_title")} if bom_row else None,
        "consistency": {
            "value": {"status": val_status, **val_detail},
            "manufacturer_part": {"status": _simple_status(sch_mp, pcb_mp), "sch": sch_mp, "pcb": pcb_mp},
            "supplier_part": {"status": _simple_status(sch_sp, pcb_sp), "sch": sch_sp, "pcb": pcb_sp},
            "footprint": {"status": _simple_status(sch_fp, pcb_fp), "sch": sch_fp, "pcb": pcb_fp},
        },
        "procurement_risk": procurement_risk,
        "procurement_change_risk": procurement_change_risk,
        "baseline_compare": baseline_compare,
        "procurement_note": ("属性值已变但供应商编号/制造商型号未变 → 采购一致性待核实（需要可靠物料规格来源才能确定性判定）"
                             if (procurement_risk or procurement_change_risk) else None),
        # Project REAL TD-007：多来源身份模型（有效实例身份 / 器件绑定身份 / 冲突证据），
        # 供设计断言、MCP、报告共用，避免身份断言与物料规格断言取值路径分歧。
        "effective_identity": {"schematic": sch_ident["effective_identity"], "pcb": pcb_ident["effective_identity"]},
        "effective_sources": {"schematic": sch_ident["effective_sources"], "pcb": pcb_ident["effective_sources"]},
        "binding_identity": {"schematic": sch_ident["binding_identity"], "pcb": pcb_ident["binding_identity"]},
        "binding_residue": residue,
        "identity_conflicts": ([{"side": "schematic", **c} for c in sch_ident["conflicts"]]
                               + [{"side": "pcb", **c} for c in pcb_ident["conflicts"]]),
        "identity_evidence": {"schematic": sch_ident["evidence"], "pcb": pcb_ident["evidence"]},
        "semantics": "effective=embedded_attr>instance_attr>device_library；器件绑定身份单独保留，"
                     "固定采购身份器件库与实例不一致→device_binding_residue；通用器件参数化不判冲突；"
                     "无可靠物料规格来源时采购电气判定保持 unverified，不猜测料号电气参数",
    }


def attach_bom(ir: dict[str, Any], bom_summary: list[dict]) -> dict[str, Any]:
    """把 BOM 汇总挂到 IR 副本供 review_component 使用（不修改原 IR）。"""
    out = dict(ir)
    out["_bom"] = bom_summary
    return out
