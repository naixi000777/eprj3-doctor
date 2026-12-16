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

## AI 诊断建议（模型：minimax-m4）

# 工程体检结论

该工程体检**通过**，未发现需要修复的问题。

- 问题总数：0
- Error：0
- Warning：0
- Info：0
- 按规则分类的问题：无
- 报告状态：`passed: true`

因此，本报告没有可供定位的未连接网络、位号错误、封装缺失、走线宽度或间距问题，也没有丝印、板框、BOM、孔环、原理图与 PCB 一致性方面的告警。**不应基于本报告虚构任何具体器件、位号、网络、坐标或文件修改。**

## 一、根因分析

### 1. 当前报告不存在待修复根因

由于问题明细为空，无法对某个具体规则命中项进行根因分析。当前可确认的结论是：

| 规则类别 | 严重级别 | 报告中的命中情况 | 当前判断 |
|---|---:|---:|---|
| E001 未连接网络 / 悬空引脚 | error | 0 | 未发现命中 |
| E002 位号重复 / 缺失 | error | 0 | 未发现命中 |
| E003 封装缺失 | error | 0 | 未发现命中 |
| E004 走线宽度与电流不匹配 | error | 0 | 未发现命中 |
| E005 原理图与 PCB 位号不一致 | error | 0 | 未发现命中 |
| E006 走线铜边间距预检查 | error | 0 | 未发现命中 |
| W001 丝印压焊盘 / 丝印出板框 | warning | 0 | 未发现命中 |
| W002 BOM 汇总与 LCSC C 号缺失 | warning | 0 | 未发现命中 |
| W003 PCB 板框缺失 | warning | 0 | 未发现命中 |
| W004 孔环不足 | warning | 0 | 未发现命中 |
| W005 测试点覆盖统计建议 | info | 0 | 未发现命中；该规则本身为禁用状态 |

### 2. 规则启用不等于规则命中

规则目录中的 E、W 规则虽然已启用，但本次检查结果为空，说明这些规则在当前工程数据和检查条件下**没有产生告警**。这属于正常的“体检通过”结果，而不是规则失效或异常现象。

### 3. 工程文件范围

报告包含以下工程内容：

- 原理图页面：
  - `sch\Schematic1\P1.esch2`
  - `sch\Schematic1\P2.esch2`
  - `sch\Schematic1\P3.esch2`
  - `sch\Simulation1\Simulide1.esch2`
  - `sch\Simulation2\NGspice1.esch2`
- 原理图配置：
  - `sch\Schematic1\schematic1.ecfg`
  - `sch\Simulation1\Simulation1.ecfg`
  - `sch\Simulation2\Simulation2.ecfg`
- 原理图变体：
  - `sch\Schematic1\Schematic1.evar`
- PCB：
  - `pcb\PCB1.epcb2`
- 面板：
  - `panel\Panel1.epan2`

报告未指出这些文件中的任何具体问题。

## 二、修复清单

当前没有必须执行的修复项。按优先级可整理为：

### P0：必须修复

**无。**

本次检查没有 Error 级别问题。

### P1：建议在正式生产前复核

**无基于本报告新增的修复项。**

以下内容属于通用 DFM 流程建议，并非报告发现的问题：

1. **保持原理图与 PCB 数据同步**
   - 在正式投板前重新执行原理图与 PCB 一致性检查。
   - 重点确认 E002、E005 规则仍保持无命中。
   - 本次报告未指出任何具体位号差异。

2. **复核电气连接完整性**
   - 在正式投板前重新运行未连接网络、悬空引脚检查。
   - 本次报告未指出任何具体网络或引脚问题。

3. **复核 PCB 制造约束**
   - 重新检查走线宽度、电流匹配及铜边间距规则。
   - 本次报告未指出任何具体走线、网络或坐标问题。

4. **复核装配与制造信息**
   - 检查丝印与焊盘、板框边界、孔环尺寸等制造相关规则。
   - 本次报告未指出具体丝印对象、板框或孔位异常。

5. **复核 BOM 完整性**
   - 在采购或投产前检查 BOM 汇总及 LCSC C 号字段。
   - 本次报告未指出具体物料或料号缺失。

### P2：可选优化

报告中的 W005“测试点覆盖统计建议”当前为禁用状态，且没有产生 Info 告警。若后续需要开展测试点覆盖评估，可在工程流程允许时启用该规则；这属于后续配置建议，不代表当前工程存在缺陷。

## 三、最终结论

**工程体检通过，当前无需针对报告中的规则进行修复。**  
建议在设计冻结、正式投板或生产版本发布前重新运行一次同一套检查，以确认工程在后续修改后仍保持零 Error、零 Warning 的状态。
