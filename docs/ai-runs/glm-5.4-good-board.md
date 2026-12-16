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

# 工程体检报告分析结果

## 一、体检结论

本次对工程 **eprj3-example**（folder 格式）的静态规则体检结果为：**体检通过（passed: true）**。

- 总问题数：0
- error：0 / warning：0 / info：0
- 问题明细为空，`by_rule` 统计亦为空

检查覆盖的文件包括：
- 原理图页：`sch\Schematic1\P1.esch2`、`P2.esch2`、`P3.esch2`，以及仿真图页 `sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`
- PCB：`pcb\PCB1.epcb2`
- 拼板：`panel\Panel1.epan2`
- 相关配置与变体文件：3 个 `.ecfg`、1 个 `.evar`

已启用的规则（E001~E006、W001~W004）均未发现任何违规项，即：无悬空引脚/未连接网络、无位号重复或缺失、无封装缺失、走线载流与铜边间距检查通过、原理图与 PCB 位号一致、无丝印压焊盘/出板框、BOM 汇总正常、板框存在、孔环满足要求。

**由于报告无任何问题条目，无法进行针对具体问题的根因分析，也不存在需要修复的条目。**

## 二、修复清单

**无。** 本次体检 0 error / 0 warning / 0 info，无需执行任何修复步骤。

## 三、通用 DFM 建议（仅供参考，不针对任何具体器件或网络）

1. **补充未覆盖的检查项**：规则 W005（测试点覆盖统计建议，info 级）当前处于关闭状态（enabled: false），如项目有可测试性要求，可考虑在规则引擎中启用。
2. **仿真图与正式图的区分管理**：工程中包含 `Simulation1`、`Simulation2` 两个仿真原理图目录，交付生产前建议确认 BOM 导出与 PCB 同步时只引用正式图纸 `Schematic1`，避免仿真用器件混入采购清单。
3. **下单前常规复核**：
   - 使用嘉立创 EDA 的 DRC/DFT 完整动态检查复核走线间距、泪滴与铺铜（静态规则引擎仅做预检查，不等同于完整 DRC）；
   - 确认拼板文件 `panel\Panel1.epan2` 中的 V 割/邮票孔间距符合板厂工艺能力；
   - 确认 BOM 中关键器件已关联 LCSC C 号（当前检查通过，但新增/替换器件后需重新体检）。
4. **版本迭代后重新体检**：每次修改原理图、封装或 PCB 后，重新运行体检以保持报告与工程版本一致。

如后续设计变更后再次体检出现具体问题条目，可提供新报告，我将按 error → warning → info 的优先级逐条给出可执行的修复步骤。
