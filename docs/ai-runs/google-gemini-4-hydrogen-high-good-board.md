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

**体检结论：通过。**

工程 `eprj3-example`（`format: "folder"`）静态规则体检汇总为 `passed: true`（`total_findings: 0`，`error: 0`、`warning: 0`、`info: 0`，`by_rule: {}`），全部 10 条已启用规则（`E001`–`E006`、`W001`–`W004`）均未检出异常。

---

### 1. 根因分析

- **违规统计**：`【问题明细】` 为空（共 0 条），不存在需要定位根因的规则违例。
- **检查覆盖与未启用项**：
  - 本次已启用并全部通过的规则：`E001`（未连接网络 / 悬空引脚）、`E002`（位号重复 / 缺失）、`E003`（封装缺失）、`E004`（走线宽度与电流不匹配）、`E005`（原理图与 PCB 位号不一致）、`E006`（走线铜边间距预检查）、`W001`（丝印压焊盘 / 丝印出板框）、`W002`（BOM 汇总与 LCSC C 号缺失）、`W003`（PCB 板框缺失）、`W004`（孔环不足）。
  - 未启用规则：`W005`（测试点覆盖统计建议，`severity: "info"`，`enabled: false`），本次未参与扫描，测试点覆盖情况处于未检查状态。

---

### 2. 修复清单（按优先级排序）

- **Error 级（`E001`–`E006`）**：0 项，无需修复。
- **Warning 级（`W001`–`W004`）**：0 项，无需修复。
- **Info 级（`W005`）**：0 项（规则当前为 `enabled: false`）；如需纳入量产可测性评估，建议先启用 `W005` 后重跑体检。

---

### 3. 通用 DFM 建议（投板/贴片前复核）

1. **补跑未启用项**：在规则配置中开启 `W005`（测试点覆盖统计建议），复核量产测试治具（ICT/FCT/飞针）所需测试点是否预留充分及间距合规。
2. **软件原生 ERC / DRC 终检**：静态规则引擎通过不替代 EDA 原生实时 DRC，导出生产资料前在嘉立创 EDA 专业版中对 `pcb\PCB1.epcb2` 运行完整 DRC，核对线宽/线距、孔径、阻焊桥、铜皮孤岛及安全间距与目标板厂工艺能力匹配。
3. **拼板文件专项核对**：工程包含 `panel\Panel1.epan2`，出图前需确认拼板方式（V-CUT 或邮票孔）、工艺边宽度、定位孔与光学定位点（Mark 点）设置，以及分板应力对板边器件和焊盘的影响。
4. **变体与生产 BOM 范围确认**：工程包含 `sch\Schematic1\Schematic1.evar` 以及仿真页（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`），导出 BOM 与坐标文件（Pick & Place）时需确认所选变体配置正确，且仿真用图纸及辅助符号未混入实际生产 BOM。
5. **Gerber / 钻孔 / 钢网层检查**：导出制造包后使用 Gerber 查看器逐层检查阻焊开窗（Solder Mask）、助焊/钢网层（Paste Mask）、丝印清晰度与极性/方向标识，确保可焊性与可装配性。
