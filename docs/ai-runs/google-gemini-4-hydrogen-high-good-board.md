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

**体检结论：通过**
工程 `eprj3-example`（`format: "folder"`）本次静态体检结果为空（`passed: true`，`total_findings: 0`，其中 `error: 0`、`warning: 0`、`info: 0`，`by_rule: {}`），【问题明细】共 0 条，当前无需修复任何规则违规项。

---

### 1. 根因分析

1. **已启用规则（`error` / `warning`）均无违规**
   规则目录中所有处于启用状态（`"enabled": true`）的 10 条规则均未触发问题：
   - **Error 级（`E001`–`E006`）**：`E001`（未连接网络 / 悬空引脚）、`E002`（位号重复 / 缺失）、`E003`（封装缺失）、`E004`（走线宽度与电流不匹配）、`E005`（原理图与 PCB 位号不一致）、`E006`（走线铜边间距预检查）检出数量均为 0，表明在当前静态规则覆盖范围内，工程的连通性、位号一致性、封装绑定及基础布线预检均符合规则要求。
   - **Warning 级（`W001`–`W004`）**：`W001`（丝印压焊盘 / 丝印出板框）、`W002`（BOM 汇总与 LCSC C 号缺失）、`W003`（PCB 板框缺失）、`W004`（孔环不足）检出数量均为 0。

2. **规则覆盖边界说明（`info` 级未启用项）**
   - 规则目录中的 `W005`（`测试点覆盖统计建议`，`severity: "info"`）当前状态为 `"enabled": false`，未参与本次体检，因此本次报告未统计测试点覆盖情况。

---

### 2. 修复清单（按优先级排序）

- **P0 — Error 级修复项**：无（`error: 0`）。
- **P1 — Warning 级修复项**：无（`warning: 0`）。
- **P2 — Info 级 / 检查补充项**：
  1. **按需启用 `W005`（测试点覆盖统计建议）**
     - **目标**：补全量产可测试性（DFT）静态检查覆盖。
     - **执行步骤**：在静态规则引擎配置中将规则 `W005` 的 `enabled` 设为 `true`，针对工程 `eprj3-example` 重新执行体检，确认是否存在需要补充测试点的提示。

---

### 3. 通用 DFM 建议

1. **在 EDA 内复核实时 DRC 与工艺约束**：打开 `pcb\PCB1.epcb2`，结合目标板厂的实际制造能力，在嘉立创 EDA 专业版中执行完整实时 DRC，核对线宽/线距、阻焊开窗、阻焊桥、孔径与焊盘匹配性及铜皮到板边安全距离。
2. **拼板与分板工艺审查**：工程包含拼板文件 `panel\Panel1.epan2`，投板前建议复核拼板单元间距、工艺边预留、定位结构及分板方式（如连片连接处的机械应力与铜皮避让），避免分板过程损伤邻近走线或器件焊点。
3. **原理图变体与仿真目录隔离确认**：工程中存在变体文件 `sch\Schematic1\Schematic1.evar` 以及仿真文件（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2` 及对应 `.ecfg`）。导出生产资料时，确认选用了目标量产变体，且仿真页内容未混入生产网表或生产 BOM。
4. **生产输出文件交叉核验**：导出 Gerber、钻孔文件（Excellon）、BOM 及贴片坐标文件后，建议使用独立的 Gerber 查看器核查各层叠片对齐、丝印极性标识清晰度及孔表一致性，并核对 BOM 物料清单与贴片库位匹配无误。
