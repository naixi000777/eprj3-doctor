# 板关联与 E005（TD-006）

`rules._check_sch_pcb_consistency` 重构。原则：确定板归属正常核验；关联未知/丢失不伪装确定缺件；
关联丢失保留独立风险；多板不盲配；真实单板安全推断须有可验证证据。

## 判定逻辑
1. **原理图板关联确定**：逐板正常比较 missing_in_pcb / extra_in_pcb（保留历史真实缺件）。
2. **PCB 板关联确定但无对应原理图板关联**：
   - 原理图器件存在但板关联丢失/未知（sch_unassoc 非空）→ 发 `board_association_unknown` 独立诊断；
     - **单板安全推断**：全工程仅一块 PCB 板且 PCB 侧关联确定 → 按工程级位号集合核验，
       保留真实缺件/多余，extra 标 `association_inferred=True`（等价于把唯一 PCB 板作为原理图归属）。
     - **多板或 PCB 侧亦不明**：不得按同名位号盲配 → 仅关联诊断，无无依据确定缺件。
   - 工程无原理图器件 → `schematic_missing` 单列（完整原理图缺失，区别于单对象缺失）。
   - 原理图存在于其它板但该 PCB 板确无对应 → 真实多余元件。
3. **PCB 侧板关联丢失** → `pcb_board_association_unknown` 独立诊断。

## 诊断可追溯
关联诊断以板 uuid 为对象身份（fid `E005:board_association_unknown:<board>`），跨快照稳定，
经 CLI/报告/MCP/验收汇总自然表达。no_new_findings 会把它作为**真实新增风险**计入（不静默通过）。

## 实测
- P02 original：6（missing 3 + extra 3）保持。
- T04/T03-A：45 整板伪缺件 → 7（6 真实 + 1 关联诊断）；仅内存恢复 sch 板关联回到 6（单变量对照一致）。
- T06：45 → 1 关联诊断（工程级位号集合一致，无真实缺件）。
- T03B：板关联确定，6 不变。

## 反例覆盖（tests/test_reliability_board_association.py）
确定板归属正常核验 / 关联丢失无整板伪缺件 / 单板推断保留真实差异 / 真实删除检出 /
多板不盲配 / 多板确定关联隔离 / 顺序无关 / PCB 侧无关联 / 双侧无关联 /
完整原理图缺失区分 / 清空关联不能逃避验收。
