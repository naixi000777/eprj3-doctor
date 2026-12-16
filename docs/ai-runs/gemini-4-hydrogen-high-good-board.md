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

**体检通过**。根据提供的体检汇总报告，工程 `eprj3-example`（`format: folder`）共检测出 `total_findings: 0`（`error: 0`、`warning: 0`、`info: 0`），`passed` 为 `true`。所有已启用的静态规则均未发现违规项。

---

### 1. 根因分析（按规则归类）

- **已启用规则（`E001`–`E006`、`W001`–`W004`，共 10 条）**：`by_rule` 为 `{}`，问题明细为空（`[]`）。表明当前工程在静态规则覆盖范围内不存在未连接网络/悬空引脚、位号重复或缺失、封装缺失、线宽电流不匹配、原理图与 PCB 位号不一致、走线铜边间距异常、丝印压焊盘/出板框、LCSC C 号缺失、板框缺失及孔环不足等问题。
- **未启用规则（`W005`，共 1 条）**：规则 `W005`（测试点覆盖统计建议，`severity: info`）在规则目录中为 `"enabled": false`，本次体检未执行该项评估，测试点覆盖情况尚未经该规则验证。

---

### 2. 修复清单与通用 DFM 建议（按优先级排序）

当前工程无待修复的违规明细：
- **Error 级修复项**：无（0 条）。
- **Warning 级修复项**：无（0 条）。
- **Info 级 / 通用 DFM 核查建议**（基于报告内工程文件结构提供通用可制造性核对步骤）：

1. **开启并复核测试点覆盖（对应 `W005`，`info` 级）**
   - 若量产阶段涉及 ICT/飞针测试或上电调试，建议在静态检查配置中将 `W005` 置为 `enabled: true` 重新运行体检，并在 `pcb\PCB1.epcb2` 中核查关键信号与电源网络是否已预留可探测的测试焊盘或过孔。
2. **核对拼版（`panel\Panel1.epan2`）与单板（`pcb\PCB1.epcb2`）的制造规范**
   - 静态规则主要面向单板基础电气与工艺预检；导出 Gerber 前，请在嘉立创 EDA 专业版中对 `pcb\PCB1.epcb2` 和 `panel\Panel1.epan2` 分别执行内置完整 DRC，重点确认工艺边、光学定位点（Mark 点）、定位孔、V-CUT/邮票孔连接位及拼版后板边净距是否符合板厂制程能力。
3. **确认变体配置（`sch\Schematic1\Schematic1.evar`）与生产 BOM 一致性**
   - 工程存在变体文件，导出生产 BOM、贴片坐标文件及下单前，需在 EDA 软件中切换至目标量产变体再生成输出物，确保贴装/不贴装（DNP）状态与实际打样或贴片需求一致。
4. **隔离仿真原理图与生产输出**
   - 工程包含主原理图（`sch\Schematic1\P1.esch2`、`P2.esch2`、`P3.esch2`）及仿真页（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`），导出网表、BOM 及投板资料时请核对范围仅包含 `Schematic1`，防止仿真专用配置（`Simulation1.ecfg`、`Simulation2.ecfg`）或辅助器件进入生产文件。
5. **投板前 Gerber 与钻孔图形复检**
   - 生成 Gerber 及钻孔文件后，建议通过独立 Gerber 查看器或板厂 DFM 工具核对阻焊开窗、外框闭合线型、槽孔/金属化孔属性及丝印与焊盘间距的实际出图效果，确认无误后再提交制板与 SMT。
