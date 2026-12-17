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

工程 `eprj3-example`（`format: "folder"`）体检未通过（`passed: false`）：共检出 `2` 条问题，均为 `error` 级（`warning: 0`，`info: 0`），全部命中规则 `E005`（`sch_pcb_consistency` / 原理图与 PCB 位号不一致）。

---

### 1) 根因分析

#### 规则 `E005`（`sch_pcb_consistency` — 原理图与 PCB 位号不一致，`severity: error`，共 2 条）

- **问题事实溯源**：
  1. **PCB 侧多余元件（`extra_in_pcb`）**：`pcb/PCB1.epcb2`（第 `371` 行，`board: b928e3404d112d89`）中存在元件 `C99`（`component_id: 28ce0dbf19655c97`，坐标 `x_mm: 16.211697, y_mm: 3.010225` / `x_mil: 638.2558, y_mil: 118.5128`，`net_name: null`），在原理图中无对应器件。
  2. **原理图侧漏同步器件（`missing_in_pcb`）**：`sch/Schematic1/P2.esch2`（第 `374` 行，对应目标板 `board: b928e3404d112d89`）中存在器件 `C3`（`component_id: 878b7700aa00b06f`，坐标 `x_mm: 147.32, y_mm: -102.87` / `x_mil: 5800.0, y_mil: -4050.0`，`net_name: null`），未出现在 PCB 中。

- **可能的工程成因**：
  1. **单边手动改号且未执行正向/反向更新**：在 `pcb/PCB1.epcb2` 中直接修改位号（或将原理图 `sch/Schematic1/P2.esch2` 中的位号改为了 `C3`），但未执行原理图与 PCB 之间的同步更新（Update/Import Changes），导致两边出现一对孤立位号 `C99` 与 `C3`。
  2. **器件被删除重放导致 `component_id` 绑定断开**：两条记录的 `component_id` 不同（`28ce0dbf19655c97` 与 `878b7700aa00b06f`）。如果在原理图或 PCB 任一侧删改器件后从库重新放置，或直接在 PCB 放置了 `C99`，会导致底层唯一标识脱钩，引擎无法自动识别为同一器件。
  3. **原理图新增/删除后未全量同步至 PCB**：在 `sch/Schematic1/P2.esch2` 新增了 `C3`、删除了原 `C99`，但在更新到 `pcb/PCB1.epcb2` 时未操作同步或未在更新差异中清理 PCB 端多余元件。
  4. **变体或仿真目录混用导致的认知偏差（待核实）**：工程包含 `sch\Schematic1\Schematic1.evar` 以及仿真原理图目录（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`），需确认是否因变体设置或误操作未将 `Schematic1` 最新变更同步至 `pcb/PCB1.epcb2`。

- **可制造性（DFM/PCBA）影响**：
  - 原理图 BOM 与 `pcb/PCB1.epcb2` 坐标/丝印位号无法一一对应，发板与 SMT 贴片时会导致 `C3` 漏贴/无焊盘对应、`C99` 无 BOM 物料清单（或错贴未知物料），同时影响后续通过 `panel\Panel1.epan2` 进行拼板生产与测试返修定位。

- **其余规则说明**：
  - 规则目录中其余已启用规则（`E001`、`E002`、`E003`、`E004`、`E006`、`W001`、`W002`、`W003`、`W004`）本次均未报告异常；`W005`（`测试点覆盖统计建议`，`severity: info`）当前为关闭状态（`enabled: false`）。

---

### 2) 修复清单（按优先级排序）

#### 优先级 1：`error` 级（共 2 条，阻断发板与贴片，必须修复）

1. **在原理图与 PCB 中分别定位 `C3` 与 `C99` 并核对设计意图**
   - 打开 `sch/Schematic1/P2.esch2`，定位坐标 `(147.32 mm, -102.87 mm)` / `(5800.0 mil, -4050.0 mil)`（文件第 `374` 行，`component_id: 878b7700aa00b06f`）处的器件 `C3`；同时核查 `sch\Schematic1\Schematic1.evar` 变体中是否对该器件有特殊状态配置。
   - 打开 `pcb/PCB1.epcb2`，定位坐标 `(16.211697 mm, 3.010225 mm)` / `(638.2558 mil, 118.5128 mil)`（文件第 `371` 行，`component_id: 28ce0dbf19655c97`）处的元件 `C99`。
   - 判断 `C99` 与 `C3` 是**同一器件改号/失配**，还是**两个独立器件（`C99` 应删、`C3` 应补）**。

2. **根据核对结论执行对应修复步骤（二选一）**
   - **分支 A：若 `C99` 与 `C3` 本为同一器件**
     1. **以原理图 `C3` 为准（推荐，确保原理图主导 BOM）**：先在 `pcb/PCB1.epcb2` 记录 `C99` 的当前摆放坐标与角度，将 `C99` 的位号修改为 `C3`（或删除 `C99`），然后在 `sch/Schematic1/P2.esch2` 所在工程执行 **「设计 → 更新/转换原理图到 PCB」**，将 `C3` 重新同步至 `pcb/PCB1.epcb2`（`board: b928e3404d112d89`）并复原布局与连线，使两边重新绑定。
     2. **以 PCB `C99` 为准**：在 `sch/Schematic1/P2.esch2` 中将 `C3` 修改为 `C99`（或从 `pcb/PCB1.epcb2` 执行 **「设计 → 更新到原理图」**），确保修改后的位号不与原理图既有位号冲突（避免触发 `E002`）。
   - **分支 B：若 `C99` 为冗余残留、`C3` 为新增漏同步器件**
     1. 在 `pcb/PCB1.epcb2`（第 `371` 行位置，坐标 `16.211697 mm, 3.010225 mm`）直接删除多余元件 `C99`。
     2. 在原理图 `Schematic1` 中执行 **「设计 → 更新/转换原理图到 PCB」**，将 `sch/Schematic1/P2.esch2` 中的 `C3` 导入 `pcb/PCB1.epcb2`（`board: b928e3404d112d89`），完成该器件的布局、布线与丝印整理。

3. **同步拼板文件并复检**
   - 保存 `sch/Schematic1/P2.esch2` 与 `pcb/PCB1.epcb2` 后，打开 `panel\Panel1.epan2` 刷新/更新其引用的 `pcb/PCB1.epcb2` 板卡数据，防止拼板文件保留旧版本元件状态。
   - 重新运行本静态规则体检与嘉立创 EDA 专业版 DRC，确认 `E005`（`sch_pcb_consistency`）清零、`passed` 变为 `true`，且未因新增 `C3` 的布局布线引入 `E001`~`E006` 或 `W001`~`W004` 新告警。

#### 优先级 2：`warning` 级
- 本次体检结果中 `warning` 为 `0` 条，无待办修复项。

#### 优先级 3：`info` 级
- 本次体检结果中 `info` 为 `0` 条。规则目录中的 `W005`（`测试点覆盖统计建议`，`severity: info`）当前配置为 `enabled: false`；若后续有测试点统计需求，可在规则配置中启用后复测。
