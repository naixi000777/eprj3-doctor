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

### 1. 根因分析

本次工程 `eprj3-example`（`format: folder`）共检出 `2` 项问题（`error: 2`、`warning: 0`、`info: 0`，`passed: false`），全部集中在规则 `E005`（`sch_pcb_consistency`：原理图与 PCB 位号不一致）；其余已启用的规则（`E001`~`E004`、`E006`、`W001`~`W004`）均未触发问题，`W005`（`info`）处于 `enabled: false` 未启用状态。

#### 规则 `E005`（`sch_pcb_consistency` / 原理图与 PCB 位号不一致）— 2 项 `error`

1. **涉事对象与位置**：
   - PCB 侧多出元件：`C99`（`component_id: 28ce0dbf19655c97`），位于 `pcb/PCB1.epcb2` 第 `371` 行，坐标 `(16.211697 mm, 3.010225 mm)` / `(638.2558 mil, 118.5128 mil)`，`net_name: null`，判定范围为 `scope: extra_in_pcb`。
   - 原理图侧缺失对应 PCB 元件：`C3`（`component_id: 878b7700aa00b06f`），位于 `sch/Schematic1/P2.esch2` 第 `374` 行，坐标 `(147.32 mm, -102.87 mm)` / `(5800.0 mil, -4050.0 mil)`，`net_name: null`，判定范围为 `scope: missing_in_pcb`。

2. **可能的工程成因**：
   - **单侧改位号未执行 ECO 同步**：在 `pcb/PCB1.epcb2` 中直接将原器件手动重命名为 `C99`，或在 `sch/Schematic1/P2.esch2` 中将原器件重新编号/修改为 `C3` 后，未执行“更新/转换原理图到 PCB”或“从 PCB 更新到原理图”，导致 `C3` 与 `C99` 失配（两者 `component_id` 不同，分别为 `878b7700aa00b06f` 与 `28ce0dbf19655c97`，提示可能是各自独立修改或替换器件所致）。
   - **单侧增删器件**：在原理图 `sch/Schematic1/P2.esch2` 新增或保留了 `C3` 但未同步导入 `pcb/PCB1.epcb2`；同时在 `pcb/PCB1.epcb2` 中直接放置了无原理图来源的 `C99`（或从原理图删除了原器件后未同步删除 PCB 上对应元件）。
   - **变体或子图范围差异**：工程包含 `sch\Schematic1\Schematic1.evar`（`sch_variants`）以及 `Simulation1`、`Simulation2` 等仿真原理图文件，若在修改位号或筛选同步对象时未以 `Schematic1` 主原理图与 `PCB1.epcb2` 完整双向校验，也会产生单侧孤立位号。

---

### 2. 修复清单（按优先级排序）

当前仅存在 `error` 级别问题（`warning: 0`，`info: 0`）。

#### 优先级 P0（`error`）

1. **修复 `E005` — 处理 PCB 多余元件 `C99`（`scope: extra_in_pcb`）**
   - **定位**：打开 `pcb/PCB1.epcb2`，跳转至坐标 `(16.211697 mm, 3.010225 mm)` / `(638.2558 mil, 118.5128 mil)`（对应文件第 `371` 行，`component_id: 28ce0dbf19655c97`），选中位号 `C99`。
   - **核对与修改**：
     - 情况 A（`C99` 实际对应原理图中的 `C3`）：若确认两者为同一颗物料的位号错位，先在嘉立创 EDA 专业版中统一目标位号（例如将 PCB 中 `C99` 改为 `C3`，或以原理图为准通过元件关联/重新匹配 `component_id` 后执行同步）。
     - 情况 B（`C99` 为 PCB 侧误放或已废弃的元件）：确认其所属网络与焊盘连接关系（报告中 `net_name` 为 `null`），在 `pcb/PCB1.epcb2` 中直接删除 `C99`。
     - 情况 C（`C99` 确需保留在板级设计中，如测试/预留器件）：在 `sch/Schematic1/` 对应原理图页补画该器件并赋予位号 `C99`，使其纳入原理图网表与 BOM 管理。

2. **修复 `E005` — 处理原理图漏同步元件 `C3`（`scope: missing_in_pcb`）**
   - **定位**：打开 `sch/Schematic1/P2.esch2`，跳转至坐标 `(147.32 mm, -102.87 mm)` / `(5800.0 mil, -4050.0 mil)`（对应文件第 `374` 行，`component_id: 878b7700aa00b06f`），选中位号 `C3`。
   - **核对与修改**：
     - 若上一步未将 `C99` 合并为 `C3`，且 `C3` 属于需要投板焊接的原理图器件：确认 `C3` 已正确分配封装与网络后，在原理图界面执行“设计 -> 更新/转换原理图到 PCB”，将其导入 `pcb/PCB1.epcb2` 并完成布局布线。
     - 若 `C3` 为冗余或已取消器件：从 `sch/Schematic1/P2.esch2` 中删除 `C3`（若该器件仅用于仿真且不应进 PCB，应将其移至仿真工程页或按工程规范处理，避免留在主原理图 `Schematic1` 中），随后保存工程。

3. **全量复检与后续关联文件确认**
   - 执行一次“原理图更新到 PCB”的差异预览，确认 `C3` 与 `C99` 的差异项完全消失，且未引入 `E001`（未连接网络 / 悬空引脚）、`E002`（位号重复 / 缺失）或 `E003`（封装缺失）等新错误。
   - 由于工程包含拼板文件 `panel\Panel1.epan2`，在 `pcb/PCB1.epcb2` 修改完成后，同步刷新/更新 `panel\Panel1.epan2` 并重新运行静态规则体检，确认 `total_findings` 降为 `0`、`passed: true`。

> 补充说明：规则 `W005`（`测试点覆盖统计建议`，`severity: info`）当前处于 `enabled: false` 状态，若量产阶段需要评估测试点覆盖率，可在体检配置中启用该规则后再做一轮检查。
