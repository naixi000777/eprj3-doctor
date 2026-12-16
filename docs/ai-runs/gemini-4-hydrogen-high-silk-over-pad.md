# eprj3-doctor 工程体检报告：eprj3-example

- **结论**：通过 (PASS)
- **总问题数**：1（Error: 0，Warning: 1，Info: 0）

## 问题明细

| 严重度 | 规则 | 问题描述 | 位号 | 网络 | 坐标 (mm) | 文件与行号 |
| --- | --- | --- | --- | --- | --- | --- |
| WARNING | `W001` 丝印压焊盘 / 丝印出板框 | 丝印 'C1' 压到焊盘 C1:2 | C1 | VCC | (7.338, 7.222) | `pcb/PCB1.epcb2:361` |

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

**体检状态**：`eprj3-example` 工程通过检查（`passed: true`），`total_findings: 1`（`error: 0`、`warning: 1`、`info: 0`）。已启用的 `error` 级规则（`E001`–`E006`）与其余已启用 `warning` 级规则（`W002`–`W004`）均未报出异常；`W005`（`测试点覆盖统计建议`，`severity: info`）当前配置为 `enabled: false`。

---

### 1. 根因分析（按规则归类）

#### 规则 `W001`（`silkscreen_clearance`：丝印压焊盘 / 丝印出板框）
- **命中统计**：1 条（`severity: warning`）
- **问题溯源**：
  - 位置文件：`pcb/PCB1.epcb2` 第 `361` 行
  - 坐标：`(7.337781 mm, 7.221982 mm)` / `(288.889 mil, 284.33 mil)`
  - 关联对象：位号 `C1`、网络 `VCC`、焊盘 `C1:2`（`pad_id: af904f310668056e:e15`）
  - 详情字段：`issue: "silk_on_pad"`、`silk_text: "C1"`、`message: "丝印 'C1' 压到焊盘 C1:2"`
- **工程成因**：
  1. **封装默认丝印布局或摆件旋转未重排**：器件 `C1` 在 `pcb/PCB1.epcb2` 中放置或旋转后，位号丝印 `'C1'` 仍停留在焊盘附近区域，导致文本边界侵入焊盘 `C1:2` 范围。
  2. **字符尺寸与局部空间不匹配**：位号文本 `'C1'` 的字高、线宽或外框占位相对 `C1:2` 周边间隙偏大，或高密度布线阶段未预留独立丝印避让区。
  3. **可制造性影响**：丝印油墨若覆盖焊盘金属表面或进入阻焊开窗，会干扰焊接润湿并增加虚焊风险；若在制板 CAM 处理中被自动切掉重叠部分，则会导致位号 `'C1'` 字符残缺、影响后续贴片核对与维修返修。

---

### 2. 修复清单（按优先级排序）

#### Error 级（优先级最高）
- 当前 `error: 0`，无待修复的阻断性错误。

#### Warning 级（次高优先级）
1. **`[W001]` 修复 `pcb/PCB1.epcb2` 中丝印 `'C1'` 压到焊盘 `C1:2`（`pad_id: af904f310668056e:e15`）**
   1. 在嘉立创 EDA 专业版中打开工程 `eprj3-example` 内的 PCB 文件 `pcb/PCB1.epcb2`。
   2. 定位到坐标 `(7.337781 mm, 7.221982 mm)`（即 `(288.889 mil, 284.33 mil)`）处的器件 `C1`，确认网络 `VCC` 所属焊盘 `C1:2` 与丝印 `'C1'` 的重叠区域（对应源文件第 `361` 行记录）。
   3. 单独选中位号文本 `'C1'`，将其移动至器件外侧无焊盘、无过孔且不越出板框的丝印空白区；若周边空间受限，可同步调整文本旋转角度或适当减小字符尺寸/线宽，确保丝印外框完全避开 `C1:2` 及邻近焊盘阻焊区。
   4. 保存 `pcb/PCB1.epcb2`，在软件内执行 DRC 检查确认丝印与焊盘间距告警消除。
   5. 因工程文件清单包含拼板文件 `panel\Panel1.epan2`，修改并保存 `pcb/PCB1.epcb2` 后需同步更新拼板内关联的 PCB 数据，随后重新运行体检确认 `by_rule.silkscreen_clearance` 归零。

#### Info 级（建议项）
- 当前 `info: 0`，无已触发的提示项。若后续需要统计测试点覆盖率，可在规则配置中启用 `W005`（`测试点覆盖统计建议`，当前 `enabled: false`）后重新执行体检。

---

**补充说明**：本工程在 `pcb/PCB1.epcb2` 修复 `W001` 并同步至 `panel\Panel1.epan2` 后，建议在导出制造文件前例行复核常规 DFM 项（如阻焊桥、丝印可读性及拼板工艺边/定位孔完整性）。
