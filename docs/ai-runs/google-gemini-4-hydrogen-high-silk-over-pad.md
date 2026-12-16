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

### 体检结论概览

工程 `eprj3-example`（`format: "folder"`）本次体检结果为 `passed: true`，共检出 `total_findings: 1`：
- `error`: 0（已启用的 `E001`–`E006` 均未检出异常）
- `warning`: 1（`by_rule.silkscreen_clearance: 1`；其余已启用的 `W002`、`W003`、`W004` 未检出异常）
- `info`: 0（规则目录中 `W005`“测试点覆盖统计建议”当前状态为 `enabled: false`）

---

### 1. 根因分析（按规则归类）

#### `W001`（`silkscreen_clearance` / 丝印压焊盘 / 丝印出板框）— 1 条（`warning`）
- **问题定位**：
  - 文件与行号：`pcb/PCB1.epcb2` 第 `361` 行
  - 器件与焊盘：位号 `C1`，焊盘 `C1:2`（`pad_id: "af904f310668056e:e15"`），所属网络 `VCC`
  - 坐标：`x = 7.337781 mm`（`288.889 mil`），`y = 7.221982 mm`（`284.33 mil`）
  - 检出内容：`silk_on_pad`，丝印 `'C1'` 压到焊盘 `C1:2`
- **可能的工程成因**：
  1. **封装默认丝印布局冲突**：器件 `C1` 所用封装的位号丝印初始锚点或外框排布靠近焊盘区域，导入 PCB 后未重新摆放位号文本。
  2. **PCB 布局/布线阶段未同步避让**：在 `pcb/PCB1.epcb2` 中旋转、移动 `C1` 或单独拖动位号丝印 `'C1'` 时，文本边界落入了焊盘 `C1:2` 的覆盖范围内。
- **可制造性影响**：
  - 制板时若丝印油墨直接印上 `C1:2` 焊盘，会导致 `VCC` 网络该焊盘可焊性下降（虚焊、润湿不良）；若板厂按阻焊开窗自动削剪重叠丝印，则会造成 `'C1'` 字符缺损，影响贴片检验与维修定位。

---

### 2. 修复清单（按 `error` > `warning` > `info` 排序）

#### Priority 1：`error` 级
- 无待修复项（`error: 0`）。

#### Priority 2：`warning` 级

1. **修复 `W001`：解除丝印 `'C1'` 与焊盘 `C1:2` 的重叠（`silk_on_pad`）**
   - **步骤 1**：在嘉立创 EDA 专业版中打开工程 `eprj3-example` 的 PCB 文件 `pcb/PCB1.epcb2`。
   - **步骤 2**：定位至坐标 `(7.337781 mm, 7.221982 mm)`（即 `(288.889 mil, 284.33 mil)`，对应原文件第 `361` 行记录），选中位号为 `C1` 的器件及其丝印文本 `'C1'`，核对焊盘 `C1:2`（网络 `VCC`，`pad_id: "af904f310668056e:e15"`）与 `'C1'` 的重叠位置。
   - **步骤 3**：将丝印文本 `'C1'` 拖动至器件 `C1` 周边无焊盘占位的丝印空白区域（若布局紧凑，可调整丝印朝向或文本尺寸，确保移动后既不压到 `C1` 自身及相邻器件焊盘，也不超出板框）。
   - **步骤 4**：保存 `pcb/PCB1.epcb2`；由于工程包含拼板文件 `panel/Panel1.epan2`，保存后同步检查并更新拼板引用。
   - **步骤 5**：重新运行本静态规则体检，验证 `silkscreen_clearance` 计数归零（`total_findings: 0`）。

#### Priority 3：`info` 级
- 无待修复项（`info: 0`）。若后续需要统计测试点覆盖情况，可在规则配置中启用 `W005`（`测试点覆盖统计建议`）后重新执行体检。
