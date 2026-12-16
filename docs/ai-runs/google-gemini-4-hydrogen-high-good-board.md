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

## AI 诊断建议（模型：gemini-4-hydrogen-high）

### 体检结论
工程 `eprj3-example`（`format: "folder"`）**体检通过**（`passed: true`）。`total_findings` 为 `0`（`error: 0`、`warning: 0`、`info: 0`），`by_rule` 与问题明细均为 `[]`。

---

### 1) 根因分析（按规则归类）

本次报告无检出问题，不存在需要按规则归类的故障成因。基于【规则目录简表】与【工程摘要】的覆盖情况如下：

1. **已通过的 `error` 规则（共 6 项，检出 0 条）**
   - `E001`（未连接网络 / 悬空引脚）、`E002`（位号重复 / 缺失）、`E003`（封装缺失）、`E004`（走线宽度与电流不匹配）、`E005`（原理图与 PCB 位号不一致）、`E006`（走线铜边间距预检查）均未在当前工程文件集（`sch\Schematic1\P1.esch2`、`P2.esch2`、`P3.esch2`、`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`、`pcb\PCB1.epcb2` 等）中发现违规。
2. **已通过的 `warning` 规则（共 4 项，检出 0 条）**
   - `W001`（丝印压焊盘 / 丝印出板框）、`W002`（BOM 汇总与 LCSC C 号缺失）、`W003`（PCB 板框缺失）、`W004`（孔环不足）均未触发告警。
3. **未启用的 `info` 规则（共 1 项，存在检查盲区）**
   - `W005`（测试点覆盖统计建议，级别 `info`）的 `enabled` 为 `false`，本次体检未对该项执行静态检查。

---

### 2) 修复清单（按优先级排序）

当前各优先级待修复条目均为 **0 条**：

1. **`error` 级（0 条）**：无需修复。
2. **`warning` 级（0 条）**：无需修复。
3. **`info` 级（0 条，含未启用规则项）**：
   - 如需补充量产测试点评估，可开启规则 `W005`（`测试点覆盖统计建议`）后重新执行工程体检并查看输出建议。

---

### 3) 通用 DFM 建议

1. **拼板制造复核**：工程包含拼板文件 `panel\Panel1.epan2`，投板前建议在嘉立创 EDA 专业版中复核工艺边、定位孔/光学定位点（Mark 点）及拼板连接方式（V-Cut/邮票孔）是否满足板厂工艺规范。
2. **变体与生产文件核对**：工程包含变体文件 `sch\Schematic1\Schematic1.evar`，导出生产资料时需确认目标变体下的贴片/不贴片状态与导出的 BOM、坐标文件一致，并核对多页原理图与 `pcb\PCB1.epcb2` 已完成最新同步。
3. **仿真页隔离检查**：工程目录同时包含原理图页（`sch\Schematic1\*.esch2`）与仿真页（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`），导出量产 BOM 时需确认仅包含实际投产原理图配置（`sch\Schematic1\schematic1.ecfg`），避免误带入仅用于仿真的虚拟符号或激励源。
4. **投产前二次光绘检查**：静态规则引擎通过后，建议导出 Gerber、钻孔及坐标文件并导入嘉立创 DFM 客户端，针对实际层叠、阻焊桥、最小线宽/线距及拼板铣槽做投产前最终图形校验。
