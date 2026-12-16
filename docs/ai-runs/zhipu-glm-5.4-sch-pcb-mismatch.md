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

## AI 诊断建议（模型：glm-5.4）

# 根因分析

本次体检共发现 **2 个 error**，全部属于同一规则 **E005（原理图与 PCB 位号不一致）**，其余规则（E001–E004、E006、W001–W004）均未触发。两条问题方向相反、成对出现，属于典型的**原理图-PCB 不同步**问题：

## 问题 1（error / E005）：PCB 多余元件 C99
- 位置：`pcb/PCB1.epcb2`，坐标约 (16.21 mm, 3.01 mm)，即 (638.26, 118.51) mil，文件行 371
- scope：`extra_in_pcb`，元件 ID：`28ce0dbf19655c97`
- **可能成因**：
  1. 原理图中该器件被删除或位号被修改后，未执行“更新 PCB”，PCB 上残留旧元件；
  2. 原理图中对位号做过重新标注（Annotation），而 PCB 未同步，导致两端位号对不上（例如原理图侧改名为 C3，PCB 侧仍为 C99——两条问题存在关联的可能性较高）。

## 问题 2（error / E005）：原理图器件 C3 未同步到 PCB
- 位置：`sch/Schematic1/P2.esch2`，坐标 (147.32 mm, -102.87 mm)，即 (5800, -4050) mil，文件行 374
- scope：`missing_in_pcb`，元件 ID：`878b7700aa00b06f`
- **可能成因**：
  1. 新增/修改器件后未执行“原理图 → 更新到 PCB”；
  2. 原理图侧存在多页/变体（本工程含 P1–P3 三页及变体文件 `Schematic1.evar`），C3 可能位于当前未导入 PCB 的页面/变体中；
  3. C3 与 C99 可能是同一器件改名后产生的“一多一漏”，需核对确认。

# 修复清单（按优先级排序）

**P0-1【error · E005 · 处理 PCB 多余元件 C99】**
1. 打开 `pcb/PCB1.epcb2`，定位坐标 (16.21 mm, 3.01 mm) 附近的元件 C99；
2. 核对它是否正是原理图中 C3 改名后的残留（对比封装、网络连接）：
   - 若是同一器件：在原理图中统一位号后执行“更新 PCB”同步，勿直接删除；
   - 若确属多余/废弃元件：在 PCB 中删除 C99，或回到原理图中补回该器件后重新同步。

**P0-2【error · E005 · 将原理图 C3 同步至 PCB】**
1. 打开原理图页 `sch/Schematic1/P2.esch2`，确认器件 C3（位置 (147.32 mm, -102.87 mm)，行 374）封装信息完整、未处于被排除的变体（检查 `Schematic1.evar` 变体配置中该器件是否被裁剪）；
2. 在嘉立创 EDA 专业版中对 `Schematic1` 执行“设计 → 更新/同步到 PCB”，勾选 PCB1，导入 C3；
3. 为新导入的 C3 完成布局、布线及相应 DRC 检查。

**修复后验证**
- 重新运行体检或使用 EDA 内置的“原理图与 PCB 一致性检查”，确认 E005 不再触发，两条记录（C99 多余 / C3 缺失）均消失；
- 全部为 error 级问题，修复前不建议投板生产。

> 注：本报告未提供 C3 的具体封装、网络或所属变体的裁剪状态，修复时请在 EDA 内自行核实，勿依据本清单假设其他参数。
