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

## AI 诊断建议（模型：glm-5.4）

## 体检结论：通过 ✅

根据报告原文，本工程 `eprj3-example` 的体检结果为：

- **问题总数**：`total_findings: 0`（error 0 / warning 0 / info 0）
- **体检状态**：`passed: true`
- **问题明细**：空列表，无任何规则命中

## 一、根因分析

由于报告未产生任何问题项，**无根因可分析**。所有已启用的规则（E001~E006、W001~W004）均未命中，说明在本次静态规则引擎覆盖的检查范围内：

- 原理图（含 `sch\Schematic1\P1~P3.esch2` 及两个仿真页）未发现悬空网络/引脚（E001）
- 位号无重复/缺失（E002），且原理图与 PCB 位号一致（E005）
- 无封装缺失（E003）
- `pcb\PCB1.epcb2` 中走线宽度/铜边间距检查（E004、E006）及板框（W003）、孔环（W004）、丝印（W001）均无告警
- BOM 汇总与 LCSC C 号（W002）无告警

注：W005（测试点覆盖统计建议）在规则目录中为 `enabled: false` 且为 info 级别，未参与检查，属配置行为而非问题。

## 二、修复清单

**无需任何修复项**——报告中不存在 error、warning 或 info 级别的具体问题，无可执行的整改任务。

## 三、通用 DFM 建议（非报告指出的具体问题）

以下建议不针对任何具体器件或网络，仅为常规设计流程参考：

1. **制造前复检**：投板前在嘉立创 EDA 专业版中重新执行一次 DRC，并确认 PCB 板框、原点设置与工艺参数（板材、层数、铜厚）和实际需求一致。
2. **Gerber 输出核对**：导出 Gerber/钻孔文件后预览各层，确认层对齐与板框完整。
3. **BOM 与贴片**：如需 SMT 贴片服务，下单前在 JLC 平台核对 BOM 匹配与封装可贴装性。
4. **可选增强检查**：若关注测试点覆盖情况，可考虑启用当前已关闭的规则 W005（info 级“测试点覆盖统计建议”）。
5. **版本管理**：确认工程中 `sch\Schematic1\Schematic1.evar` 变体设置与预期投产配置一致。

综上，本次工程体检通过，无需整改。
