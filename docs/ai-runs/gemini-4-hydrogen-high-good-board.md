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

**体检结论：体检通过。**
工程 `eprj3-example`（`format: folder`）的体检汇总结果为 `passed: true`，`total_findings: 0`（`error: 0`、`warning: 0`、`info: 0`），问题明细为空（`[]`）。

---

### 1) 根因分析与规则覆盖说明

1. **已启用规则均未检出异常**
   - 规则目录中共有 10 条规则处于 `enabled: true` 状态，全部通过且无命中的规则（`by_rule: {}`）：
     - `error` 级（6 条）：`E001`（未连接网络 / 悬空引脚）、`E002`（位号重复 / 缺失）、`E003`（封装缺失）、`E004`（走线宽度与电流不匹配）、`E005`（原理图与 PCB 位号不一致）、`E006`（走线铜边间距预检查）。
     - `warning` 级（4 条）：`W001`（丝印压焊盘 / 丝印出板框）、`W002`（BOM 汇总与 LCSC C 号缺失）、`W003`（PCB 板框缺失）、`W004`（孔环不足）。
   - 上述检查针对报告所列设计文件（包括 `sch\Schematic1\P1.esch2`、`sch\Schematic1\P2.esch2`、`sch\Schematic1\P3.esch2`、`pcb\PCB1.epcb2` 等）未发现静态规则违规。

2. **未启用规则带来的覆盖盲区**
   - `W005`（`测试点覆盖统计建议`，`severity: info`）处于 `enabled: false` 状态，未参与本次体检，因此本次结果不能代表测试点覆盖率已满足可测试性（DFT）要求。

3. **多模块工程结构注意点**
   - 报告中的工程文件同时包含原理图主设计（`sch\Schematic1\P1.esch2`~`P3.esch2`、`sch\Schematic1\schematic1.ecfg`）、仿真文件（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2` 及其 `.ecfg`）、变体配置（`sch\Schematic1\Schematic1.evar`）、PCB（`pcb\PCB1.epcb2`）与拼板（`panel\Panel1.epan2`），投板前需关注主设计、变体与拼板文件之间的同步关系。

---

### 2) 优先级修复清单

当前 `error`（0 条）、`warning`（0 条）、`info`（0 条）均无待修复问题，修复清单为空。

- **可选补充项（按需执行）**：若需要评估生产测试覆盖率，可在静态规则配置中将 `W005`（`测试点覆盖统计建议`）设为 `enabled: true` 后重跑一次体检，并按结果决定是否补充测试点。

---

### 3) 通用 DFM 建议

1. **软件原生规则全量复核**
   - 在嘉立创 EDA 专业版中分别打开 `sch\Schematic1\P1.esch2`~`P3.esch2` 与 `pcb\PCB1.epcb2`，运行内置 ERC 与 DRC（含铜皮间距、阻焊桥、孔到孔/孔到线等实时检查），确保静态预检之外的几何规则同样通过。
   - 使用嘉立创下单/DFM 分析工具对导出的生产文件做二次工艺匹配核对，确认与目标板厂当前工艺能力一致。

2. **变体与仿真文件隔离确认**
   - 核对 `sch\Schematic1\Schematic1.evar` 对应的各装配变体，确认导出 BOM、坐标文件（Pick & Place）及贴片不贴装（DNP）状态与目标生产版本一致。
   - 确认仿真页（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`）未混入用于生产网表、BOM 汇总或采购清单。

3. **拼板与制板输出检查**
   - 打开 `panel\Panel1.epan2`，确认引用的是最新版本的 `pcb\PCB1.epcb2`，并检查拼板工艺边、定位孔、光学定位点（Mark 点）、V-Cut 或邮票孔分板结构的完整性。
   - 导出 Gerber、钻孔文件（Excellon）与钢网文件后，使用独立的 Gerber 查看器核对各铜层、阻焊层、丝印层、钻孔层及板框层，确认无偏位、漏层或反相问题。
