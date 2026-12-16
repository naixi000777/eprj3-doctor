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

## AI 诊断建议（模型：deepseek-v4.1-flash-1214）

## 一、体检结论

**本次静态规则引擎体检通过，无问题项。**

依据报告原文：
- `total_findings: 0`，`error: 0`，`warning: 0`，`info: 0`
- `by_rule: {}`（无任何规则命中记录）
- `findings: []`（问题明细为空）
- `passed: true`

由于问题明细为 0 条，`error / warning / info` 三类均无条目，**不存在可归类的根因，也不存在可排序的修复动作**。本节不虚构任何器件、位号、网络、坐标或文件。

## 二、根因分析

### 1. 报告内可溯源的事实
- 工程 `eprj3-example`，格式 `folder`。
- 原理图页 5 个：`sch\Schematic1\P1.esch2`、`P2.esch2`、`P3.esch2`，以及 `sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`。
- 配置 3 个：`schematic1.ecfg`、`Simulation1.ecfg`、`Simulation2.ecfg`；变体 1 个：`Schematic1.evar`。
- PCB 1 个：`pcb\PCB1.epcb2`；拼板 1 个：`panel\Panel1.epan2`。

### 2. 对“0 命中”的工程解释（以下为分析与提醒，并非报告判定的缺陷）
- **规则命中为空**：说明在本次引擎已启用的规则集下，未检出违规。已启用规则含 `E001`（未连接网络/悬空引脚）、`E002`（位号重复/缺失）、`E003`（封装缺失）、`W001`（丝印压焊盘/出板框）、`E004`（走线宽度与电流不匹配）、`W002`（BOM 汇总与 LCSC C 号缺失）、`E005`（原理图与 PCB 位号一致）、`W003`（PCB 板框缺失）、`E006`（走线铜边间距预检查）、`W004`（孔环不足）。
- **注意一处覆盖边界**：规则目录中 `W005 测试点覆盖统计建议` 的 `enabled` 为 `false`。因为该信息级规则未启用，所以不能据此认为测试点覆盖已经评估；“0 命中”仅代表已启用规则的范围。
- **与文件结构有关的分析提示**：工程除 `Schematic1` 外还包含 `Simulation1/Simulide1.esch2` 与 `Simulation2/NGspice1.esch2` 两类仿真页，以及 `Schematic1.evar` 变体与 `Panel1.epan2` 拼板文件。静态规则是否将仿真页、变体、拼板纳入同一检查范围，取决于引擎实现；报告中未提供该作用域信息，因此**不能断言这些文件已被充分检查，也不能断言它们存在问题**。建议在后续体检时确认规则作用域是否覆盖上述文件。
- **规则引擎的定位**：`E004`（走线宽度与电流）、`E006`（铜边间距）属“预检查”，规则目录本身即标注为预检查；因此零命中不等于载流、温升、阻抗、热设计等需要仿真或计算的项已被验证。

## 三、修复清单（按优先级排序）

| 优先级 | 规则 | 结论 | 可执行修改步骤 |
|---|---|---|---|
| error | `E001`–`E006` | 无条目 | 无需修改。报告中无对应命中记录。 |
| warning | `W001`、`W002`、`W003`、`W004` | 无条目 | 无需修改。报告中无对应命中记录。 |
| info | `W005`（未启用） | 无条目 | 无需修复。若需评估测试点覆盖，可在后续复检中启用该规则；本次不作为缺陷处理。 |

> 说明：因 `total_findings` 为 0，无法按“error 优先于 warning，其次 info”对具体条目排序；上述表格仅用于确认各等级均无待办项。

## 四、通用 DFM 建议（不作为本次缺陷，也不对应报告中的任何具体器件）

1. **复检与规则启用**：如需要测试点覆盖信息，启用 `W005` 后重跑体检；同时确认仿真页、`Schematic1.evar` 变体、`Panel1.epan2` 拼板是否在规则作用域内。
2. **位号与一致性**：保持原理图与 PCB 位号完全一致（`E002`/`E005` 方向），尤其在使用变体文件 `Schematic1.evar` 导出时，先确认变体差异不会引入位号增减。
3. **载流与线宽**：`E004` 仅作预检查，实际应按各网络的电流、允许温升与铜厚核算线宽并留裕量，大电流路径优先加宽或采用铺铜。
4. **间距与孔环**：`E006` 预检查之外，结合板厂能力设定铜边间距、孔环与最小孔径，避免临界值导致良率问题。
5. **丝印与板框**：保持丝印不压焊盘、不出板框（`W001`），板框闭合且与拼板 `Panel1.epan2` 的工艺边、V-CUT/邮票孔布局协调（`W003`）。
6. **BOM 与可采购性**：为物料补齐 LCSC C 号与关键参数（`W002`），并在下单前核对封装与钢网、焊盘的匹配（`E003`）。
7. **投产前最终校验**：以工程原生 DRC 及板厂工艺规则做一次复核；仿真页（Simulide1/NGspice1）与生产文件分离，避免将其误纳入生产输出。
