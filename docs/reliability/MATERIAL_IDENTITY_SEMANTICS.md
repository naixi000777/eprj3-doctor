# 多来源采购身份语义（TD-007 / TD-003）

新增 `src/eprj3_doctor/material_identity.py`，统一组件审查/设计断言/MCP/报告的取值路径。

## 来源分层（含义不同，不可混淆）
- **A 独立实例 ATTR**：parentId=器件 id 的 ATTR 记录（解析为 comp.value/manufacturer_part/supplier_part）。
- **B COMPONENT 内嵌 attrs**：comp.embedded_attrs（新增字段）；**官方 PCB BOM 实际导出的实例快照**。
- **C DeviceName**：名称与 UUID（绑定指针）。
- **D Device 库绑定**：devices[uuid].attributes（器件级采购身份/默认参数）。
- **E/F 原理图/PCB 实例**：同一器件不同文档侧。
- **G BOM 有效采购身份**：官方客户端重开导出。
- **H 制造商型号↔可信供应商编号映射**：本地可信物料快照。
- **I 官方网表 PARTTYPE**：器件绑定级型号，可与 BOM 实例型号分歧。

## 取值策略（与官方导出行为对齐，经两轮 Project REAL 官方回读验证）
```
effective_identity = 独立实例 ATTR(A) > 内嵌 attrs(B) > 器件库(D)
```
- **第二轮官方回读（conflict/inverse）确认独立 ATTR 权威优先**：独立=C21190/内嵌=C23162 → 官方 BOM=C21190；
  独立=C23162/内嵌=C21190 → 官方 BOM=C23162。两方向均独立 ATTR 胜出。
- **第一轮 control-order**：独立 ATTR 无 Supplier Part 键（缺失）、仅改内嵌 → 官方 BOM 采用内嵌值。
  即独立 ATTR 缺失时回退内嵌；两者均缺失回退器件库（继承）。第一轮「内嵌优先」假设已纠正（P0-1）。
- **显式清空 vs 缺失（第二轮 emptySP/MP/Val/nullSP 官方确认）**：实例字段显式 ""→官方 BOM 该字段为空，
  **不继承**（有效值置缺失，采购判 INCONCLUSIVE）；JSON null/键缺失→合法继承（内嵌或器件库）。
- **器件绑定身份 binding_identity 单独保留**：器件库带固定采购身份（非空 MP 或 SP）且与有效实例
  SP/MP 不一致 → `device_binding_residue`（真实绑定残留，T03/T06 首轮）。
- **通用器件**（库无固定 SP/MP）实例参数化覆盖属正常，不判绑定冲突。
- **来源冲突显式传递**：独立 ATTR vs 内嵌冲突（embedded_vs_instance_attr）保留并传递给采购身份断言/
  可信规格断言/组件审查/MCP；有效身份按证据规则确定，无法确定有效身份不得 PASS。

## 结构化输出
`resolve_component_identity` 返回：raw_sources / effective_identity / effective_sources /
binding_identity / binding_fixed / conflicts / resolution_status / confidence / evidence / semantics。
冲突类型：`embedded_vs_instance_attr`、`device_binding_residue`、`explicit_empty_clear`。

## 关键边界
- **空字符串 vs 缺失 vs 0**：None/键缺失=未设置（可继承）；""=显式清空（有效值置缺失，不继承旧身份，
  记 explicit_empty_clear，采购判 INCONCLUSIVE）；"0"/0Ω=真实值保留。
  > 已知限制：官方是否把 "" 视为权威清空尚需回读确认；按可靠性原则取保守 INCONCLUSIVE，避免错误 PASS。
- **纯标称值变化**（采购身份未变）属采购一致性风险（procurement_risk），不判绑定残留。
- **identity PASS ≠ SP↔MP 对应已核实**：对应关系需可信物料快照（procurement_spec_matches_design）。
- **SP/MP 大小写敏感**：保守精确比较，不同即冲突。
- **多板同位号**：未指定 board → ambiguous_designator INCONCLUSIVE。

## 断言判定
- `procurement_identity_consistent`：实例 SP/MP 跨文档不一致 → FAIL(procurement_identity_inconsistent)；
  绑定残留 → FAIL(device_binding_residue)；缺失 → INCONCLUSIVE；否则 PASS。
- `procurement_spec_matches_design`：改用 effective_attr/effective_value 统一解析（TD-003），
  与身份断言同路径；快照哈希校验保持。

## 兼容性
- IR 仅**新增** embedded_attrs 附加字段；baseline._project_component 投影未含该字段 →
  semantic_sha256 与冻结 RC3 逐字不变（独立审查 7 真实工程核实）。
- 公开接口（review_component 返回）仅增字段，既有字段语义保持。
