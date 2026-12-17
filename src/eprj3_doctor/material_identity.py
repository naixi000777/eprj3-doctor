"""Project REAL 可靠性整改：多来源器件采购身份统一解析语义（TD-007 / TD-003）。

嘉立创 EDA 专业版工程中，同一器件的标称值/制造商型号/供应商编号可能出现在多个来源，
含义不同，不能混为一谈，也不能静默丢弃冲突来源：

  A. 独立实例 ATTR 记录（parentId=器件 id 的 ATTR；解析为 comp.value/manufacturer_part/supplier_part）。
  B. COMPONENT 记录内嵌 attrs（comp.embedded_attrs；官方 PCB BOM 实际导出的实例快照）。
  C. DeviceName 中的名称与 UUID（器件绑定指针）。
  D. Device 库绑定及器件级属性（devices[uuid].attributes；器件级采购身份/默认参数）。
  E/F. 原理图实例 / PCB 实例（同一器件在不同文档侧的实例）。
  G. BOM 有效采购身份（官方客户端重开导出的实际采购清单）。
  H. 制造商型号 ↔ 可信供应商编号映射（本地可信物料快照）。
  I. 官方网表 PARTTYPE（器件绑定级型号，可能与 BOM 实例型号分歧）。

取值策略（与官方客户端实际导出行为对齐，经两轮 Project REAL 官方回读验证）：
  有效实例身份 effective_identity = 独立实例 ATTR(A) > 内嵌 attrs(B) > 器件库(D)。
  - 第二轮官方回读（conflict/inverse）：独立 ATTR=C21190、内嵌=C23162 → 官方 BOM=C21190；
    独立 ATTR=C23162、内嵌=C21190 → 官方 BOM=C23162。**独立实例 ATTR 存在时权威优先**。
  - 第一轮 control-order：独立 ATTR 无 Supplier Part 键（缺失）、仅改内嵌 → 官方 BOM 采用内嵌值。
    即独立 ATTR 缺失时回退内嵌 attrs；两者均缺失回退器件库（继承）。
  - 显式空串与缺失严格区分（第二轮 emptySP/emptyMP/emptyVal/nullSP 官方回读确认）：
    实例字段显式 ""（清空）→ 官方 BOM 该字段为空，**不继承**器件库/内嵌/另一侧；
    实例字段 JSON null/键缺失 → 合法继承（内嵌或器件库）。nullSP 官方回退 C23162。
  - 器件库绑定身份 binding_identity 单独保留：当器件库带固定采购身份（非空制造商型号或
    供应商编号）且与有效实例身份不一致 → device_binding_residue（真实绑定残留，T03/T06 首轮）。
  - 器件库无固定采购身份（通用器件）时，实例参数化覆盖属正常，不判绑定冲突。
  - 来源冲突（独立 ATTR vs 内嵌）显式保留并传递给断言/审查/MCP；有效身份按上述证据规则确定，
    无法确定有效身份时不得 PASS。

所有来源原始值、冲突、解析状态与证据均显式保留，供组件审查/设计断言/MCP/报告共用，
避免「身份断言」与「物料规格断言」取值路径不一致（TD-003）。
"""

from __future__ import annotations

from typing import Any

# 采购身份字段：实例字段名 → (内嵌/独立 ATTR 键, 器件库 ATTR 键)
_FIELDS = {
    "value": ("Value", "Value"),
    "manufacturer_part": ("Manufacturer Part", "Manufacturer Part"),
    "supplier_part": ("Supplier Part", "Supplier Part"),
}

# 有效实例身份取值优先级（来源标签）：独立实例 ATTR 权威优先于内嵌 attrs（官方回读确认）。
# 器件库继承单独标注。显式空串清空优先于继承（见 _is_explicit_empty）。
_INSTANCE_SOURCE_ORDER = ("instance_attr", "embedded_attrs")


def _present(v: Any) -> bool:
    """字段是否「有值」。None 与空字符串视为缺失；保留 0 / False / '0' 等真实值。

    工程语义：空字符串清空字段 ≠ 数值 0；缺失 ≠ 显式 0。采购身份/标称值均为字符串记法，
    空串按缺失处理，数值 0（如 0Ω）必须保留。
    """
    if v is None:
        return False
    if isinstance(v, str):
        return v.strip() != ""
    return True


def _is_explicit_empty(v: Any) -> bool:
    """显式空字符串（字段存在但被清空），区别于 None/键缺失（未设置）。

    第二轮官方回读已确认（emptySP/emptyMP/emptyVal）：实例字段显式 "" → 官方 PCB BOM
    该字段真实为空，**不继承**器件库旧值；JSON null（nullSP）则合法继承器件库。
    故显式清空时有效值置缺失（不继承），采购判定保持 INCONCLUSIVE（官方 BOM 无该身份）。
    """
    return isinstance(v, str) and v.strip() == ""


def _device_attrs(comp: dict | None, devices: dict) -> dict:
    if not comp or not isinstance(devices, dict):
        return {}
    device_uuid = comp.get("device_uuid")
    # 缺失/空/非字符串绑定没有可查询的器件库条目；绝不能用 {} 作为 dict key。
    if not isinstance(device_uuid, str) or not device_uuid:
        return {}
    dev = devices.get(device_uuid)
    if not isinstance(dev, dict):
        return {}
    attrs = dev.get("attributes")
    return attrs if isinstance(attrs, dict) else {}


def _raw_sources(comp: dict | None, devices: dict) -> dict[str, dict[str, Any]]:
    """三侧原始来源（不做归一/猜测，空字段保持 None）。"""
    comp = comp or {}
    embedded = comp.get("embedded_attrs") if isinstance(comp.get("embedded_attrs"), dict) else {}
    indep = comp.get("attrs") if isinstance(comp.get("attrs"), dict) else {}
    dev = _device_attrs(comp, devices)
    out: dict[str, dict[str, Any]] = {}
    for field, (attr_key, dev_key) in _FIELDS.items():
        # 独立实例 ATTR：优先用解析器已抽取的实例字段，回退完整 attrs 字典。
        inst = comp.get(field)
        if inst is None:
            inst = indep.get(attr_key)
        out.setdefault("embedded_attrs", {})[field] = embedded.get(attr_key)
        out.setdefault("instance_attr", {})[field] = inst
        out.setdefault("device_library", {})[field] = dev.get(dev_key)
    return out


def resolve_component_identity(comp: dict | None, devices: dict, *, side: str | None = None) -> dict[str, Any]:
    """统一解析单个器件实例的多来源采购身份。返回结构化、可追溯、含冲突证据的身份模型。

    side: 'schematic' / 'pcb' / None（仅用于证据标注，不改变取值优先级）。
    """
    comp = comp or {}
    raw = _raw_sources(comp, devices)
    dev = _device_attrs(comp, devices)

    effective: dict[str, Any] = {}
    sources: dict[str, str] = {}
    explicit_empty: dict[str, str] = {}   # field → 显式清空的实例来源标签
    for field in _FIELDS:
        chosen, src = None, "missing"
        for label in _INSTANCE_SOURCE_ORDER:
            v = raw[label].get(field)
            if _present(v):
                chosen, src = v, label
                break
            if _is_explicit_empty(v):
                # 实例显式清空：有效值置缺失（不继承器件库旧身份），记录冲突待核实。
                chosen, src = None, label + "_explicit_empty"
                explicit_empty[field] = label
                break
        if chosen is None and field not in explicit_empty:
            v = raw["device_library"].get(field)
            if _present(v):
                chosen, src = v, "device_library"
        effective[field] = chosen
        sources[field + "_source"] = src

    binding = {
        "device_uuid": comp.get("device_uuid"),
        "device_name": dev.get("Name"),
        "value": dev.get("Value"),
        "manufacturer_part": dev.get("Manufacturer Part"),
        "supplier_part": dev.get("Supplier Part"),
    }
    # 器件库是否带固定采购身份（非通用器件）：有制造商型号或供应商编号即视为固定采购器件。
    binding_fixed = _present(binding["manufacturer_part"]) or _present(binding["supplier_part"])

    conflicts: list[dict[str, Any]] = []
    # 1) 实例内部冲突：内嵌 attrs 与独立 ATTR 同时有值且不同（不静默覆盖）。
    for field in _FIELDS:
        e_v, i_v = raw["embedded_attrs"].get(field), raw["instance_attr"].get(field)
        if _present(e_v) and _present(i_v) and str(e_v).strip() != str(i_v).strip():
            conflicts.append({
                "kind": "embedded_vs_instance_attr", "field": field,
                "embedded_attr": e_v, "instance_attr": i_v,
                "resolved": effective[field], "resolved_source": sources[field + "_source"],
            })
        elif _present(e_v) and _is_explicit_empty(i_v):
            # 实例显式空串优先于内嵌快照：effective 为 null（不继承），
            # 但被清空的旧内嵌值必须作为结构化来源冲突保留，不能静默丢弃。
            conflicts.append({
                "kind": "embedded_vs_instance_attr", "field": field,
                "embedded_attr": e_v, "instance_attr": i_v,
                "resolved": effective[field], "resolved_source": sources[field + "_source"],
                "explicit_empty": True,
                "reason": "instance_attr_explicit_empty_overrides_embedded",
            })
    # 2) 器件绑定残留：固定采购身份器件的库采购身份与有效实例采购身份不一致。
    #    仅比较采购身份字段（供应商编号/制造商型号）；纯标称值变化属采购一致性风险（另行标记），
    #    不在此处判绑定冲突，避免把正常参数化与真实残留混淆。
    if binding_fixed:
        for field in ("supplier_part", "manufacturer_part"):
            inst_v, bind_v = effective[field], binding[field]
            if _present(inst_v) and _present(bind_v) and str(inst_v).strip() != str(bind_v).strip():
                conflicts.append({
                    "kind": "device_binding_residue", "field": field,
                    "instance_value": inst_v, "binding_value": bind_v,
                    "instance_source": sources[field + "_source"],
                    "device_uuid": binding["device_uuid"],
                })
    # 3) 实例显式清空（""）而器件库仍有值：官方回读确认 BOM 为空，不继承旧身份。
    for field, label in explicit_empty.items():
        if _present(binding.get(field)):
            conflicts.append({
                "kind": "explicit_empty_clear", "field": field,
                "instance_source": label, "instance_value": "",
                "binding_value": binding.get(field),
                "note": "实例显式清空，官方 PCB BOM 该字段为空（已回读确认）；不继承器件库旧值，有效值按缺失处理",
            })

    present_count = sum(1 for f in _FIELDS if _present(effective[f]))
    resolution_status = "resolved" if present_count == len(_FIELDS) else (
        "partial" if present_count else "missing")

    evidence = [
        {"kind": "identity_source", "side": side, "field": f,
         "resolved": effective[f], "source": sources[f + "_source"],
         "embedded_attr": raw["embedded_attrs"].get(f),
         "instance_attr": raw["instance_attr"].get(f),
         "device_library": raw["device_library"].get(f)}
        for f in _FIELDS
    ]

    return {
        "raw_sources": raw,
        "effective_identity": effective,
        "effective_sources": sources,
        # 逐字段显式清空标记：True 表示实例显式 ""（官方 BOM 为空），不得用另一侧/器件库补值。
        "effective_cleared": {f: (f in explicit_empty) for f in _FIELDS},
        "binding_identity": binding,
        "binding_fixed": binding_fixed,
        "conflicts": conflicts,
        "resolution_status": resolution_status,
        "confidence": "high" if resolution_status == "resolved" and not conflicts else (
            "medium" if resolution_status != "missing" else "low"),
        "evidence": evidence,
        "semantics": "effective=instance_attr>embedded_attr>device_library（官方回读确认独立ATTR权威优先）；"
                     "显式\"\"清空→官方BOM为空不继承，null/缺失→合法继承；binding_identity 单独保留；"
                     "固定采购身份器件库与实例不一致→device_binding_residue；通用器件参数化不判冲突；"
                     "来源冲突显式传递，无法确定有效身份不得PASS",
    }


def binding_residue(identity: dict[str, Any]) -> list[dict[str, Any]]:
    """提取器件绑定残留冲突（固定采购身份器件库 ≠ 有效实例采购身份）。"""
    return [c for c in identity.get("conflicts", []) if c.get("kind") == "device_binding_residue"]


def effective_value(comp: dict | None, devices: dict) -> tuple[Any, str]:
    """兼容旧接口：返回 (有效标称值, 来源标签)。"""
    ident = resolve_component_identity(comp, devices)
    return ident["effective_identity"]["value"], ident["effective_sources"]["value_source"]


def effective_attr(comp: dict | None, devices: dict, field: str) -> Any:
    """兼容旧接口：返回有效采购身份字段值（manufacturer_part / supplier_part）。"""
    ident = resolve_component_identity(comp, devices)
    return ident["effective_identity"].get(field)
