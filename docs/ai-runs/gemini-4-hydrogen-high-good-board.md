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

**结论：工程 `eprj3-example` 静态体检通过（`passed: true`），`total_findings` 为 `0`（`error: 0`、`warning: 0`、`info: 0`），无待修复缺陷。**

---

### 1. 体检归类与根因分析

1. **已启用规则检出情况（`enabled: true`）**
   - **Error 级别（0 条）**：`E001`（未连接网络 / 悬空引脚）、`E002`（位号重复 / 缺失）、`E003`（封装缺失）、`E004`（走线宽度与电流不匹配）、`E005`（原理图与 PCB 位号不一致）、`E006`（走线铜边间距预检查）均未触发异常。
   - **Warning 级别（0 条）**：`W001`（丝印压焊盘 / 丝印出板框）、`W002`（BOM 汇总与 LCSC C 号缺失）、`W003`（PCB 板框缺失）、`W004`（孔环不足）均未触发异常。
   - **工程成因说明**：当前 `sch\Schematic1\P1.esch2`、`P2.esch2`、`P3.esch2` 与 `pcb\PCB1.epcb2` 在已启用的静态规则维度上保持完整与一致，无需针对特定规则做故障回溯。

2. **规则覆盖盲区说明（`enabled: false`）**
   - `W005`（测试点覆盖统计建议，`severity: info`）当前处于关闭状态（`enabled: false`），因此报告未对该工程的测试点覆盖情况进行统计或告警，不能直接推断测试点已满足量产治具需求。

---

### 2. 修复清单（按优先级排序）与通用 DFM 建议

1. **[P0 / Error]** 无待办项（`error: 0`）。
2. **[P1 / Warning]** 无待办项（`warning: 0`）。
3. **[P2 / Info — 规则覆核]** 建议在工具配置中启用 `W005`（测试点覆盖统计建议）后重新执行一次体检，确认量产可测试性（DFT）状态。
4. **通用 DFM 投板前核查建议**（基于报告中已列出的工程结构，不涉及具体器件参数）：
   - **投产导出与 DRC 复核**：在嘉立创 EDA 专业版中打开 `pcb\PCB1.epcb2` 执行完整在线 DRC 与铺铜重建后，再导出 Gerber、钻孔文件及坐标文件，并在制板厂下单预览端核对各层叠加效果。
   - **拼板工艺边与连接位确认**：工程包含拼板文件 `panel\Panel1.epan2`，投板前建议核对拼板方式（如 V-Cut 或邮票孔）、工艺边留白以及定位孔/光学定位点设置是否符合板厂与 SMT 产线要求。
   - **变体与仿真文件隔离确认**：工程包含变体文件 `sch\Schematic1\Schematic1.evar` 以及仿真目录文件（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`），导出量产 BOM 与贴片坐标时建议确认所选变体配置正确，且仿真页面未误混入最终生产清单。
   - **工艺能力与焊接检查**：在最终输出制造文件前，对照目标板厂的工艺能力表统一复核阻焊桥、丝印清晰度、器件本体与板边/拼板切割线之间的机械安全余量。
