# eprj3-doctor 工程体检报告：eprj3-example

- **结论**：通过 (PASS)
- **总问题数**：0（Error: 0，Warning: 0，Info: 0）

## 问题明细

未发现体检问题。

## BOM 汇总

| 器件型号 | 规格值 | LCSC C 号 | 数量 | 位号 |
| --- | --- | --- | --- | --- |
| CR0201-FW-4701GLF | 4.7kΩ | C2107912 | 6 | R1, R2, R5, R6, R3, R4 |
| UMK105CG181JV-F | 180pF | C2176712 | 3 | C1, C3, C2 |
| SMMS0850-100M | 10uH | C2977795 | 3 | L1, L3, L2 |

## 覆盖率与有效配置

- **覆盖状态**：FULL
- **文档**：解析 68 / 发现 68
- **记录**：识别 2215 / 遇到 2218（head 解析错误 3，删除 163，覆盖 0）
- **解析告警**：0
- **跳过/降级对象**：0
- **未知记录类型**：无

### 有效配置

- **profile**：无
- **来源链**：default
- **sha256**：`287a0c564bd11b8fb7015d7f8331c4e6761eb4f8fccaad631666eecc5b83d647`
- **关闭规则**：testpoint_coverage

### 规则覆盖

| 规则 | ID | 状态 | 检查对象数 | 原因 |
| --- | --- | --- | --- | --- |
| unconnected_net_or_pin | E001 | executed | 49 | 已执行 |
| duplicate_or_missing_designator | E002 | executed | 24 | 已执行 |
| missing_footprint | E003 | executed | 24 | 已执行 |
| silkscreen_clearance | W001 | executed | 12 | 已执行 |
| track_width_current | E004 | executed | 2 | 已执行 |
| bom_and_lcsc_part | W002 | executed | 12 | 已执行 |
| sch_pcb_consistency | E005 | executed | 24 | 已执行 |
| board_outline_missing | W003 | executed | 1 | 已执行 |
| clearance | E006 | executed | 27 | 已执行 |
| annular_ring | W004 | executed | 27 | 已执行 |
| testpoint_coverage | W005 | disabled | 0 | 配置关闭（enabled=false） |

## AI 诊断建议（模型：kimi-k3.1-pro）

# 工程体检结论

本工程体检**通过**：`passed = true`，`total_findings = 0`，error / warning / info 均为 0，`by_rule` 为空，问题明细为空列表。因此**没有可归类的错误根因，也不需要针对具体问题安排修复**。当前没有报告支持的器件、位号、网络或 PCB 对象可供修改，不能凭规则目录推断工程存在隐患。

从工程摘要看，检查范围包含 5 个原理图页面、1 个 PCB 和 1 个拼板文件；但报告只证明本次规则检查未发现问题，**不等同于已完成完整的 SI/PI、热、安规或生产工艺认证**。

## 按优先级的处理清单

### P0 / P1：error、warning
- 无。不要为了让报告“有修改项”而改动原理图、PCB 或封装。

### P2：info 与报告完整性复核
1. **确认 `W005` 未启用的影响**  
   规则目录中 `W005` 为“测试点覆盖统计建议”，`severity = info`，但 `enabled = false`。它本次没有执行，不能据此认定测试点覆盖充分。若该板需要 ICT、飞针或功能测试，建议启用后重新体检；若不需要，可记录为不适用。
2. **复核仿真页的适用范围**  
   摘要同时包含 `Simulation1` 和 `Simulation2` 的页面。建议确认本次检查是否应覆盖这些仿真页，避免把仿真专用符号或网络误当作量产原理图问题，也避免漏检实际投板所依赖的页面。
3. **保存本次通过报告作为基线**  
   后续原理图、PCB、封装或拼板发生变化后重新运行同一套规则，确认 `passed` 仍为 `true`，并重点检查 error / warning 是否新增。

## 通用 DFM 建议（非本次报告发现的问题）

- 投板前按实际板厂工艺能力复核最小线宽线距、孔径与孔环、铜到板边距离、阻焊桥及丝印可制造性；这些属于人工或板厂工艺复核，不代表当前报告存在对应违规。
- 核对生产输出版本与工程版本一致，包括 Gerber、钻孔、坐标、BOM 和拼板资料。
- 若启用 `W005`，根据实际测试方案评估关键电源、地、控制与接口网络的测试可达性，不虚构或指定报告中不存在的测试点。
- 对仿真配置与量产原理图保持明确区分，确保最终 PCB 对应正确的原理图配置和变体。
