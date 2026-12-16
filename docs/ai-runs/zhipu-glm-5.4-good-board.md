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

# 体检结论：✅ 通过

本次对工程 **eprj3-example**（folder 格式）的静态规则体检结果：

- **总问题数：0 条**（error 0 / warning 0 / info 0）
- **体检状态：passed = true**

## 一、根因分析

报告问题明细为空（`[]`），各规则命中统计 `by_rule` 亦为空，说明本次启用的 11 条规则（E001–E006、W001–W004，另 W005 处于关闭状态）在检查范围内均**未发现任何违规项**，因此**不存在需要归因的问题**。本报告无法、也不应推断出任何具体器件、位号、网络或坐标级别的缺陷——工程在已启用规则的覆盖范围内状态健康。

已覆盖并通过的检查面包括（均来自报告规则目录）：

| 规则 | 内容 | 结果 |
|---|---|---|
| E001 | 未连接网络 / 悬空引脚 | 通过 |
| E002 | 位号重复 / 缺失 | 通过 |
| E003 | 封装缺失 | 通过 |
| E004 | 走线宽度与电流不匹配 | 通过 |
| E005 | 原理图与 PCB 位号不一致 | 通过 |
| E006 | 走线铜边间距预检查 | 通过 |
| W001 | 丝印压焊盘 / 丝印出板框 | 通过 |
| W002 | BOM 汇总与 LCSC C 号缺失 | 通过 |
| W003 | PCB 板框缺失 | 通过 |
| W004 | 孔环不足 | 通过 |
| W005 | 测试点覆盖统计建议 | **未启用** |

## 二、修复清单

**无必须修复项。** 无 error、warning 或 info 级别问题需要处理。

### 可选建议（非必改，来自报告可见信息）

1. **【建议】考虑启用 W005（测试点覆盖统计建议）**：该规则当前 `enabled: false`，属于 info 级提示，启用后可获得测试点覆盖率参考，不影响投产判定。
2. **【建议】若需要仿真验证**：工程内包含两个仿真原理图页（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`），可结合仿真结果进一步验证设计功能，这与静态规则体检互为补充。

## 三、通用 DFM 建议（与具体器件无关）

- 投产前在嘉立创 EDA 专业版中执行一次完整的 **DRC** 和**覆铜/间距复查**，静态规则引擎不能替代 EDA 内部完整检查。
- 确认 PCB 制造参数（板材、层数、铜厚、表面处理）与板厂工艺能力匹配。
- 发板前核对 BOM 导出与实物采购清单一致，建议为关键器件预留替代料。
- 保留本次体检报告作为设计归档记录，便于后续版本对比。

**总结：该工程体检通过，无需执行任何针对性修复操作。**
