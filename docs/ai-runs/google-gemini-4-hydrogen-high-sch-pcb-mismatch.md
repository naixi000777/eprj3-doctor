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

**结论**：工程 `eprj3-example`（`format: "folder"`）体检未通过（`passed: false`），共检出 2 条 `error`（`warning: 0`，`info: 0`），全部集中在规则 `E005`（`sch_pcb_consistency` / 原理图与 PCB 位号不一致）。

---

### 一、根因分析

#### 规则 `E005`（`sch_pcb_consistency` — 原理图与 PCB 位号不一致，共 2 条 `error`）

两条问题均关联同一块板卡 `board: "b928e3404d112d89"`，且 `net_name` 均为 `null`：
1. **PCB 侧多余元件（`scope: "extra_in_pcb"`）**：`pcb/PCB1.epcb2` 第 `371` 行存在位号 `C99`（`component_id: "28ce0dbf19655c97"`），位于 `(16.211697 mm, 3.010225 mm)` / `(638.2558 mil, 118.5128 mil)`，在原理图中无对应器件。
2. **PCB 侧缺失元件（`scope: "missing_in_pcb"`）**：`sch/Schematic1/P2.esch2` 第 `374` 行存在位号 `C3`（`component_id: "878b7700aa00b06f"`），位于 `(147.32 mm, -102.87 mm)` / `(5800.0 mil, -4050.0 mil)`，未出现在 `pcb/PCB1.epcb2` 中。

**可能的工程成因**：
- **原理图或 PCB 单侧改动后未执行双向同步**：在 `sch/Schematic1/P2.esch2` 中新增、替换或重命名了 `C3` 后，未执行「更新到 PCB」；或者在 `pcb/PCB1.epcb2` 中直接手动放置/修改了 `C99` 的位号，未反向同步至原理图。
- **器件被删除重放导致内部 ID 失配**：`C99`（`28ce0dbf19655c97`）与 `C3`（`878b7700aa00b06f`）的 `component_id` 不同。若原计划为同一颗电容，可能是在原理图中删除旧器件并重新放置（生成新 `component_id` 并编号为 `C3`），或对原理图执行了重新编号，而 PCB 端仍保留旧器件 `C99`。
- **多页原理图或变体配置同步遗漏**：工程包含 `sch\Schematic1\P1.esch2`、`P2.esch2`、`P3.esch2` 及变体文件 `sch\Schematic1\Schematic1.evar`，若仅针对部分上下文做过变更或未全量导入变更，容易导致 `P2.esch2` 中的 `C3` 漏同步。
- **DFM / 制造风险**：位号与实物焊盘不匹配会导致 BOM 清单与坐标文件（CPL）/ PCB 丝印冲突，SMT 贴片或手工焊接时会出现 `C3` 无处贴装、`C99` 无 BOM 物料对应的装配错误；若 `panel\Panel1.epan2` 引用了该 PCB，问题会进一步带入拼板投产文件。

*(注：规则目录中已启用的 `E001`–`E004`、`E006`、`W001`–`W004` 均未检出问题；`W005`「测试点覆盖统计建议」当前 `enabled: false`。)*

---

### 二、修复清单（按优先级排序）

#### 优先级 1：`error`（必须修复，共 2 条）

1. **核对并处理 `E005`（`C99` 多余与 `C3` 缺失 — `board: "b928e3404d112d89"`）**
   - **步骤 1（定位核实）**：
     - 在嘉立创 EDA 专业版中打开 `sch/Schematic1/P2.esch2`，定位坐标 `(147.32 mm, -102.87 mm)`（对应 `5800.0 mil, -4050.0 mil`，第 `374` 行）处的 `C3`（`component_id: "878b7700aa00b06f"`），确认其器件属性、所在子电路及设计意图。
     - 打开 `pcb/PCB1.epcb2`，定位坐标 `(16.211697 mm, 3.010225 mm)`（对应 `638.2558 mil, 118.5128 mil`，第 `371` 行）处的 `C99`（`component_id: "28ce0dbf19655c97"`），检查其当前连接状态、布局位置与 `net_name` 为 `null` 的原因。
   - **步骤 2（按实际设计意图二选一修复）**：
     - **情况 A：`C99` 与 `C3` 实为同一器件（位号或 ID 漂移）**
       1. 若以原理图 `C3` 为准：先记录 `pcb/PCB1.epcb2` 中 `C99` 的精确坐标 `(16.211697 mm, 3.010225 mm)` 与角度，删除 `pcb/PCB1.epcb2` 中多余的 `C99`，在原理图 `Schematic1` 中执行「设计 → 更新/转换原理图到 PCB」，将 `C3` 导入 `pcb/PCB1.epcb2` 后移回原位并重新连线覆铜。
       2. 若以 PCB 位号 `C99` 为准：先检查原理图是否存在重名冲突，在 `sch/Schematic1/P2.esch2` 将 `C3` 改为 `C99`（或通过 PCB 反标 / 重新关联唯一 ID 同步），确认两者 `component_id` 与位号完全一致。
     - **情况 B：`C99` 为废弃/误放元件，`C3` 为新增漏同步元件**
       1. 在 `pcb/PCB1.epcb2` 中删除冗余元件 `C99`（坐标 `16.211697 mm, 3.010225 mm`）。
       2. 在 `Schematic1` 执行「更新/转换原理图到 PCB」，将 `sch/Schematic1/P2.esch2` 的 `C3` 同步导入 `pcb/PCB1.epcb2`，完成布局、布线及丝印调整。
   - **步骤 3（变体与拼板联动刷新）**：
     - 若工程使用 `sch\Schematic1\Schematic1.evar` 装配变体，检查 `C3` 在变体中的贴装/位号状态是否一致。
     - 保存原理图与 `pcb/PCB1.epcb2` 后，同步刷新 `panel\Panel1.epan2`（避免拼板引用旧版 PCB 数据）。
   - **步骤 4（复检验证）**：
     - 重新运行工程体检工具，确认 `E005` 清零且 `total_findings: 0`、`passed: true`。

#### 优先级 2：`warning`（0 条）

- 当前报告无 `warning` 级别问题，无需操作。

#### 优先级 3：`info`（0 条）

- 当前报告无 `info` 级别问题；`W005`（测试点覆盖统计建议，`severity: "info"`）当前为 `enabled: false`，如后续进入量产测试/治具评估阶段，可按需开启该规则以补充测试点覆盖率统计。
