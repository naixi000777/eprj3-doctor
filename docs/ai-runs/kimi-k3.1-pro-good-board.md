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

## 体检结论

本次静态规则体检**通过（`passed: true`）**。汇总结果为：

- 发现问题总数：0
- Error：0
- Warning：0
- Info：0
- 问题明细：空数组
- `by_rule`：空对象

因此，本报告没有可用于逐条根因分析或引用的具体问题，无需安排针对 Error、Warning、Info 的修复项，也不应虚构器件、位号、网络、封装或 PCB 参数。

## 工程范围说明

报告列出的检查对象包括：

- 原理图页：`Schematic1` 下的 `P1.esch2`、`P2.esch2`、`P3.esch2`
- 仿真原理图：`Simulation1\Simulide1.esch2`、`Simulation2\NGspice1.esch2`
- PCB：`pcb\PCB1.epcb2`
- 拼板文件：`panel\Panel1.epan2`

这些文件名称只能说明本次报告覆盖的工程组成，**不能据此推断其内部设计一定不存在任何制造风险**。`total_findings: 0` 表示启用的确定性静态规则没有产生问题记录，不等同于替代嘉立创 EDA 的完整 ERC、DRC 或板厂 CAM 审核。

尤其需要注意：`W005`（测试点覆盖统计建议）虽然列为 `info`，但其 `enabled` 为 `false`。因此，本次结果**不能证明已经完成测试点覆盖检查**。

## 修复清单

**无报告驱动的必修项。** 不需要为了“清零”而修改原理图、PCB、位号、封装或网络。

建议按以下顺序进行发布前复核，这些属于通用 DFM/EDA 建议，并非本次报告发现的问题：

1. **确认检查版本与工程状态一致**  
   在最终提交生产前，保存原理图和 PCB，确认后续没有未重新体检的修改；若发生原理图、封装、板框、层叠或布线变更，应重新运行检查。

2. **补充执行完整设计验证**  
   在嘉立创 EDA 专业版中另行完成原理图 ERC、PCB DRC，以及原理图与 PCB 的一致性更新检查。重点确认最终生产版本使用的是同一份设计数据，而不是仅依赖本次静态报告。

3. **按需启用测试点相关检查**  
   如果产品需要 ICT、飞针或功能测试，建议启用 `W005` 后重新体检，并结合实际测试流程评估测试点覆盖。若产品无此需求，可保留关闭，但应在验证记录中说明本次未覆盖该项。

4. **进行板厂工艺与生产文件复核**  
   按所选板厂的实际工艺能力复核线宽线距、孔径与孔环、铜到板边距离、阻焊桥、丝印可制造性等；同时检查 Gerber、钻孔、坐标和 BOM 等生产输出是否对应最终版本。由于报告未给出任何具体数值，本报告不能证明这些项目已满足某一工艺等级。

5. **单独确认拼板与装配资料**  
   报告包含 `Panel1.epan2`，建议在投板前核对拼板资料与单板版本的一致性，并由板厂确认拼板、工艺边和分板方式。此处仅是发布流程建议，不表示报告发现了拼板错误。

综上，当前工程可视为**本次静态规则检查无异常**，但仍应完成上述发布前验证后，再将“可投板/可生产”作为最终结论。
