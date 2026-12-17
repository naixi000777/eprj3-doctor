# 引脚网络证据（TD-004）

`pin_topology.sch_pcb_pin_net_consistency` 聚合改为证据感知。

## 判定优先级
1. 无 sch 引脚 / 歧义焊盘 → INCONCLUSIVE。
2. **逐引脚确证冲突**（已知 sch_net ≠ 已知 pcb_net）且连通多重集不一致 → **mismatch**（真实接错 FAIL）。
3. **数学确定集合矛盾**：已知 sch 网络在 PCB 焊盘中缺失/数量不足（Counter 比较）→ **mismatch**，
   即使存在未知引脚（未知项不掩盖已确证错误）。
4. 存在未知引脚且无确证冲突 → **INCONCLUSIVE**（证据不足，不得判确认接错）。
5. 连通多重集相同但号映射不符 → INCONCLUSIVE（pin-pad 映射未证实，既有语义）。
6. 全已知且一致 → consistent。

## 结构化输出（新增）
reason / confirmed_mismatches / inconclusive_pins / set_contradiction / coverage_status(full|partial|unknown) /
evidence_sources。既有字段（overall/pins/mismatch_count/inconclusive_count/connectivity_consistent）保持。

## 语义区分
- 缺失网络来源（no_net_source）≠ 已知空网络；已知 NC（status=nc）≠ 未知。
- 仅名称不同 ≠ 完整拓扑不同；缺少可靠 pin-pad 映射不盲目假设。
- 有可靠证据的连接冲突仍 FAIL；部分未知但数学确定集合矛盾不机械降级。

## 实测
P01 original 与 R02-T02 的 J2：mismatch（0 确证）→ **inconclusive**（insufficient_pin_net_evidence，coverage=partial）。

## 反例覆盖（tests/test_reliability_pin_net.py）
全未知 / 部分未知无矛盾 / 全已知一致 / 全已知真实错接 / 已知 sch 网络缺失数学矛盾 /
确证冲突不被未知掩盖 / 已知 NC / 重复焊盘歧义 / 多板同位号 / 一侧缺失 / 顺序无关。
