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

### 体检结论

工程 `eprj3-example`（`format: "folder"`）本次体检汇总为 `passed: true`，`total_findings: 1`（`error: 0`、`warning: 1`、`info: 0`）。已启用的 `E001`–`E006` 及 `W002`–`W004` 均未检出问题；唯一告警命中 `W001`（`silkscreen_clearance`）。此外，规则目录中的 `W005`（测试点覆盖统计建议，`severity: info`）为 `enabled: false`，本次未参与检查。

---

### 1. 根因分析（按规则归类）

#### `W001` / `silkscreen_clearance`（丝印压焊盘 / 丝印出板框）— 共 1 处（`warning`）
* **命中明细**：文件 `pcb/PCB1.epcb2` 第 `361` 行，问题类型为 `extra.issue: "silk_on_pad"`，具体信息为 `丝印 'C1' 压到焊盘 C1:2`。
* **定位信息**：位号 `C1`，关联网络 `VCC`，焊盘标识 `pad_id: "af904f310668056e:e15"`，坐标 `(7.337781 mm, 7.221982 mm)`（即 `(288.889 mil, 284.33 mil)`）。
* **工程成因**：
  1. **封装默认丝印或布局旋转/紧凑排布**：器件 `C1` 所用封装默认的位号丝印文本 `'C1'` 初始位置邻近焊盘 `C1:2`，或在 `pcb/PCB1.epcb2` 中完成器件布局、旋转后未同步微调位号文本位置，导致丝印图元落入焊盘 `C1:2`（`af904f310668056e:e15`）区域。
  2. **丝印避让检查未前置**：布局布线阶段未启用或未及时处理丝印与焊盘间距（`silkscreen_clearance`）约束，使得压焊盘现象保留至规则检查阶段。
* **可制造性影响**：丝印油墨若覆盖到焊盘表面，可能降低焊锡润湿性并引发虚焊风险；若板厂在 CAM 处理阶段自动削切焊盘区域丝印，则会造成 `'C1'` 字符残缺，影响后续装配定位与返修辨识。

---

### 2. 修复清单（按优先级排序）

#### 优先级 1：`Error` 级别
* 当前 `error: 0`，无待修复项。

#### 优先级 2：`Warning` 级别
1. **修复 `W001`：消除 `pcb/PCB1.epcb2` 中丝印 `'C1'` 压焊盘 `C1:2` 问题**
   * **目标对象**：`pcb/PCB1.epcb2` 第 `361` 行，位号 `C1`，网络 `VCC`，丝印文本 `'C1'`，焊盘 `C1:2`（`pad_id: "af904f310668056e:e15"`）。
   * **执行步骤**：
     1. 在嘉立创 EDA 专业版中打开工程 `eprj3-example` 下的 PCB 文件 `pcb\PCB1.epcb2`。
     2. 定位至坐标 `(7.337781 mm, 7.221982 mm)`（或 `(288.889 mil, 284.33 mil)`），核对位号 `C1` 与网络 `VCC` 对应的焊盘 `C1:2`（`af904f310668056e:e15`）及丝印文本 `'C1'` 的重叠位置。
     3. 单独选中丝印文本 `'C1'`（避免连带移动器件 `C1` 本体），将其平移或旋转至周边无焊盘覆盖的丝印可印区域，确保丝印外框与焊盘 `C1:2` 保持清晰分离，且仍能明确指示器件 `C1` 的归属关系。
     4. 若工程中的拼版文件 `panel\Panel1.epan2` 引用了 `pcb\PCB1.epcb2`，在保存 PCB 修改后同步更新/刷新拼版文件，确保拼版层面的丝印位置同步生效。
     5. 保存 `pcb\PCB1.epcb2`，重新运行静态体检与软件内置 DRC 检查，确认 `silkscreen_clearance`（`W001`）告警清零。

#### 优先级 3：`Info` 级别
* 当前 `info: 0`，无已报出项。
* **补充说明**：规则 `W005`（测试点覆盖统计建议，`severity: info`）在规则目录中处于 `enabled: false` 状态；若后续需要评估产测可测试性，可在规则配置中开启 `W005` 后复检。
