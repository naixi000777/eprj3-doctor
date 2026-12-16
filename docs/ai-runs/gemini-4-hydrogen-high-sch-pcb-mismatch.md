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

**体检结论**：工程 `eprj3-example`（`folder` 格式）体检未通过（`passed: false`）。共检出 `2` 项问题，全部为 `error` 级别（规则 `E005` / `sch_pcb_consistency`），`warning` 为 `0` 项，`info` 为 `0` 项（规则 `W005`“测试点覆盖统计建议”当前 `enabled: false`）。

---

### 一、根因分析（按规则归类）

#### 1. `E005`（`sch_pcb_consistency` — 原理图与 PCB 位号不一致，`error` × 2）

报告中两条 `error` 均指向同一块 PCB（`board: b928e3404d112d89`）的原理图-PCB 映射失配：

* **PCB 侧多余元件（`scope: extra_in_pcb`）**：`pcb/PCB1.epcb2` 第 `371` 行，位号 `C99`，`component_id: 28ce0dbf19655c97`，坐标 `x_mm: 16.211697, y_mm: 3.010225`（`x_mil: 638.2558, y_mil: 118.5128`），报告中 `net_name` 为 `null`。
* **原理图侧漏同步元件（`scope: missing_in_pcb`）**：`sch/Schematic1/P2.esch2` 第 `374` 行，位号 `C3`，`component_id: 878b7700aa00b06f`，坐标 `x_mm: 147.32, y_mm: -102.87`（`x_mil: 5800.0, y_mil: -4050.0`），报告中 `net_name` 为 `null`。

**可能的工程成因**：
1. **单侧修改位号后未双向同步**：在原理图或 PCB 任一侧将同一器件改名为 `C3` 或 `C99`，但未执行原理图到 PCB 的同步更新或 PCB 到原理图的反标，导致两侧位号脱节。
2. **单侧增删元件漏同步**：在 `sch/Schematic1/P2.esch2` 新增了 `C3` 但未同步导入 `pcb/PCB1.epcb2`；或在原理图删除了 `C99` 但更新 PCB 时未清理 PCB 残留元件；亦或在 PCB 编辑器内直接手工放置了未在原理图建档的 `C99`。
3. **器件唯一标识（`component_id`）断裂或重建**：`C99`（`28ce0dbf19655c97`）与 `C3`（`878b7700aa00b06f`）具有不同的 `component_id`，常见于复制/替换器件、删旧建新或跨页迁移后未保留原绑定关系，导致同步工具无法自动关联。
4. **变体配置或多文档管理干扰**：工程包含变体文件 `sch\Schematic1\Schematic1.evar` 以及独立仿真目录（`sch\Simulation1`、`sch\Simulation2`），若存在变体筛选差异或原理图页归属混乱，也易引发同步遗漏。

**DFM/制造风险**：原理图 BOM 与 PCB 贴片/丝印数据不一致，会导致 `C3` 缺件或漏布线、`C99` 成为无对应 BOM 物料的多余焊盘/丝印，直接造成贴片错料或打样返工。

---

### 二、修复清单（按优先级排序：`error` > `warning` > `info`）

#### 优先级 P0（`error`）：消除 `E005`（`sch_pcb_consistency`）不一致

由于报告中 `C3` 与 `C99` 的 `net_name` 均为 `null` 且 `component_id` 不同，需先判定二者是否为同一器件，再按对应分支处理：

1. **定位并核对两侧器件信息**
   1. 在嘉立创 EDA 专业版中打开 `eprj3-example`，定位 `sch/Schematic1/P2.esch2`（坐标 `147.32 mm, -102.87 mm` / `5800.0 mil, -4050.0 mil`，对应源码第 `374` 行）中的 `C3`，核实其封装、器件参数与连接网络。
   2. 打开 `pcb/PCB1.epcb2`（坐标 `16.211697 mm, 3.010225 mm` / `638.2558 mil, 118.5128 mil`，对应源码第 `371` 行）中的 `C99`，核实其封装焊盘、所属网络及周围走线状态。
   3. 若工程启用了 `sch\Schematic1\Schematic1.evar`，同步检查 `C3` 在变体配置中的装配状态。

2. **分支 A：若核实 `C3` 与 `C99` 实为同一器件（位号改名或 `component_id` 失配）**
   1. 以原理图 `sch/Schematic1/P2.esch2` 的设计意图为准确定最终位号（例如保留 `C3`）。
   2. 若需保留 `C99` 在 `pcb/PCB1.epcb2` 中的当前位置，先记录其坐标（`16.211697 mm, 3.010225 mm`），再从原理图向 PCB 执行更新同步（若因 `component_id` 不同导致同步工具新建 `C3` 并移除 `C99`，则将新导入的 `C3` 移回该坐标并连接原网络；若能通过位号反标/重新关联修复绑定，则直接统一位号）。

3. **分支 B：若核实 `C3` 与 `C99` 为两个独立问题（漏同步 `C3` 且 `C99` 为多余元件）**
   1. **处理 `C99`（`pcb/PCB1.epcb2` 第 `371` 行）**：若属于废弃元件，在 `pcb/PCB1.epcb2` 中删除 `C99` 并清理其关联的无用走线/铜皮/过孔；若电路确需保留该元件，则在原理图对应位置补齐该器件、连线并赋予位号 `C99`。
   2. **处理 `C3`（`sch/Schematic1/P2.esch2` 第 `374` 行）**：若确需上板实现，执行原理图到 `pcb/PCB1.epcb2` 的更新同步，将 `C3` 导入 PCB 并完成布局布线与 DRC 检查；若该器件仅用于仿真而非实际制板，应移至仿真原理图目录（工程已有 `sch\Simulation1` / `sch\Simulation2`）或按变体/不装配规则规范管理。

4. **刷新拼板并复检**
   1. 工程包含拼板文件 `panel\Panel1.epan2`，修改并保存 `pcb/PCB1.epcb2` 后，更新/刷新拼板中引用的单板数据。
   2. 保存工程全部文件，重新运行工程体检，确认 `E005`（`sch_pcb_consistency`）条数降为 `0` 且 `passed` 变为 `true`。

#### 优先级 P1（`warning`）
* 无待处理项（本次体检 `warning: 0`）。

#### 优先级 P2（`info`）
* 无待处理项（本次体检 `info: 0`；规则 `W005` 当前为 `enabled: false`，未参与检查）。
