# eprj3-doctor 工程体检报告：eprj3-example

- **结论**：未通过 (FAIL)
- **总问题数**：2（Error: 2，Warning: 0，Info: 0）

## 问题明细

| 严重度 | 规则 | 问题描述 | 位号 | 网络 | 坐标 (mm) | 文件与行号 |
| --- | --- | --- | --- | --- | --- | --- |
| ERROR | `E005` 原理图与 PCB 位号不一致 | PCB 元件 C99 在原理图中没有对应器件（多余元件或位号不一致） | C99 | - | (16.212, 3.010) | `pcb/PCB1.epcb2:371` |
| ERROR | `E005` 原理图与 PCB 位号不一致 | 原理图器件 C3 未出现在 PCB 中（漏同步或位号不一致） | C3 | - | (147.320, -102.870) | `sch/Schematic1/P2.esch2:374` |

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

## AI 诊断建议（模型：gemini-4-hydrogen-high）

**工程体检未通过**：工程 `eprj3-example`（`format`: `folder`）共检出 `2` 条问题（`error`: `2`，`warning`: `0`，`info`: `0`，`passed`: `false`），全部集中于规则 `E005`（`sch_pcb_consistency`）。

---

### 1) 根因分析（按规则归类）

#### 规则 `E005`（`sch_pcb_consistency` / 原理图与 PCB 位号不一致）— 共 2 条 `error`

* **问题 1（`scope`: `extra_in_pcb`）**
  * **报告位置与标识**：`pcb/PCB1.epcb2` 第 `371` 行，位号 `C99`，坐标 `(16.211697 mm, 3.010225 mm)` / `(638.2558 mil, 118.5128 mil)`，`net_name`: `null`，`component_id`: `28ce0dbf19655c97`，`board`: `b928e3404d112d89`。
  * **现象**：PCB 元件 `C99` 在原理图中无对应器件。
* **问题 2（`scope`: `missing_in_pcb`）**
  * **报告位置与标识**：`sch/Schematic1/P2.esch2` 第 `374` 行，位号 `C3`，坐标 `(147.32 mm, -102.87 mm)` / `(5800.0 mil, -4050.0 mil)`，`net_name`: `null`，`component_id`: `878b7700aa00b06f`，`board`: `b928e3404d112d89`。
  * **现象**：原理图器件 `C3` 未出现在目标 PCB（`board`: `b928e3404d112d89`）中。

**可能的工程成因：**
1. **单侧修改位号或替换器件未同步**：在 `pcb/PCB1.epcb2` 中将原元件手动改名为 `C99`（或在 `sch/Schematic1/P2.esch2` 中将对应器件改名为 `C3`、删除重建导致 `component_id` 不一致：`28ce0dbf19655c97` 与 `878b7700aa00b06f`），且未执行正向更新（原理图更新到 PCB）或反向标注（PCB 同步回原理图），致使同一板卡 `b928e3404d112d89` 上出现一侧多出 `C99`、一侧缺失 `C3` 的对称错位。
2. **原理图编辑后漏导入变更**：在 `sch/Schematic1/P2.esch2` 新增 `C3` 后未向 `pcb/PCB1.epcb2` 执行同步更新（产生 `missing_in_pcb`）；或原理图侧已删除原 `C99` 但未把删除变更同步到 PCB（产生 `extra_in_pcb`）。
3. **PCB 侧直接放置/复制元件**：在 `pcb/PCB1.epcb2` 中直接放置或复制生成了 `C99`，未在 `sch\Schematic1` 图页中建立对应器件。
4. **变体配置或图页属性阻断同步**：工程存在变体文件 `sch\Schematic1\Schematic1.evar`，若 `C3` 在当前配置中被设为不参与转入 PCB，或器件属性中设置了跳过 PCB 同步，也会导致其在 `pcb/PCB1.epcb2` 中缺失。

---

### 2) 修复清单（按优先级排序）

> 当前报告中 `error`: `2`、`warning`: `0`、`info`: `0`；规则目录中其余已启用规则（`E001`、`E002`、`E003`、`E004`、`E006`、`W001`、`W002`、`W003`、`W004`）均未报出问题，`W005`（`info`）处于 `enabled: false` 未启用状态。

#### 优先级 1（`error`）：消除 `E005` 原理图与 PCB 位号及网表映射不一致

1. **定位核对两处目标元件的对应关系**
   * 在嘉立创 EDA 专业版中打开 `sch/Schematic1/P2.esch2`，定位到坐标 `(147.32 mm, -102.87 mm)` / `(5800.0 mil, -4050.0 mil)` 处的 `C3`（`component_id`: `878b7700aa00b06f`），核对其设计意图与在电路中的连接状态。
   * 打开 `pcb/PCB1.epcb2`，定位到坐标 `(16.211697 mm, 3.010225 mm)` / `(638.2558 mil, 118.5128 mil)` 处的 `C99`（`component_id`: `28ce0dbf19655c97`），核对其实际连接网络与封装是否本应对应原理图中的 `C3`。
2. **按核对结果二选一执行修正**
   * **分支 A（`C99` 与 `C3` 实际为同一器件，仅位号/关联错位）**：
     1. 确定需要保留的规范位号（以 `sch/Schematic1/P2.esch2` 的 `C3` 或 `pcb/PCB1.epcb2` 的 `C99` 为准）。
     2. 若以原理图 `C3` 为准：在 `pcb/PCB1.epcb2` 中选中 `C99`，修改位号并恢复原理图与 PCB 的元件关联（或删除 `C99` 后由原理图重新导入），再从原理图执行“更新/导入变更到 PCB”。
     3. 若以 PCB `C99` 为准：在 `sch/Schematic1/P2.esch2` 中将 `C3` 位号改为 `C99`（或通过 PCB 反标到原理图），确保不与 `sch\Schematic1` 其余图页（`P1.esch2`、`P3.esch2`）现有位号冲突。
   * **分支 B（`C99` 与 `C3` 属于两个独立变更）**：
     1. 处理 `extra_in_pcb`（`C99`）：若为废除元件，直接在 `pcb/PCB1.epcb2` 中删除 `C99`；若为有效元件，在 `sch\Schematic1` 对应原理图中补画该器件并赋予位号 `C99` 后建立关联。
     2. 处理 `missing_in_pcb`（`C3`）：检查 `sch/Schematic1/P2.esch2` 中 `C3` 的属性及 `sch\Schematic1\Schematic1.evar` 中的变体装配状态，确认未被排除转入 PCB 后，在原理图界面执行“导入变更 / 更新到 PCB”，将 `C3` 导入 `pcb/PCB1.epcb2` 并完成布局布线。
3. **同步拼板与复查验证**
   * 若 `panel\Panel1.epan2` 引用了 `pcb/PCB1.epcb2`，在修改完成后于拼板文件中刷新关联的 PCB 数据。
   * 重新运行工程体检与设计规则检查（DRC），确认 `E005` 两条 `error` 清零、`passed` 变为 `true`，且未因新增/修改器件连带引入 `E001`–`E004`、`E006` 或 `W001`–`W004` 问题。

#### 优先级 2（`warning`）与 优先级 3（`info`）

* 本次体检报告中 `warning`: `0`、`info`: `0`，无待修复的 `warning` 或 `info` 项。如需在修复后补充测试点覆盖统计，可在规则配置中开启 `W005`（当前 `enabled: false`）后再复检。
