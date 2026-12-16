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

# 体检报告分析结论

## 一、根因分析

本次报告显示：**体检通过（passed: true），未发现任何问题**。

- `total_findings: 0`，其中 error = 0、warning = 0、info = 0；
- `by_rule` 为空，即已启用的全部规则（E001~E006、W001~W004）均无违规记录；
- 问题明细为空数组 `[]`，无任何可溯源的问题条目。

因此**不存在需要做根因分析的具体问题**，也**无法且不应虚构**任何器件、位号、网络或坐标。工程当前在已启用的规则范围内处于合规状态。

补充说明（仅基于报告原文的结构性观察，非问题）：
- 工程包含 3 页原理图（P1/P2/P3.esch2）、仿真页（Simulide1、NGspice1）、1 个 PCB（PCB1.epcb2）及 1 个拼板（Panel1.epan2）；
- 规则 W005（测试点覆盖统计建议，info 级）处于**未启用**状态（enabled: false），该项不参与本次体检，故“0 条问题”不代表测试点覆盖已检查。

## 二、修复清单

**本次无需任何修复项。** 按优先级排序的修复清单为空。

## 三、通用 DFM 建议（不针对具体器件，仅供参考）

1. **确认覆盖范围**：W005 测试点覆盖统计未启用，如需评估可测性，可在规则引擎中启用后重新体检。
2. **下单前复查**：即使体检通过，建议在投板前通过嘉立创 EDA 专业版的 DRC（设计规则检查）和Gerber 预览再人工确认一遍，静态规则引擎不覆盖全部制造工艺项（如阻抗、铜厚、层间对位）。
3. **版本变更后复检**：任何原理图/PCB 修改后，建议重新运行体检，确保合规状态持续有效。
4. **仿真页管理**：工程包含 Simulation1/Simulation2 两个仿真原理图目录，建议确认其不参与 BOM 与 PCB 同步，避免导出物料时混入仿真元件（若 EDA 设置已区分则无需处理）。

以上建议均为通用流程建议，未引用任何报告中不存在的具体设计对象。
