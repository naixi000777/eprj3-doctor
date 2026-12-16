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

- 工程 `eprj3-example`（`format`: `folder`）体检结果为 `passed: true`（`total_findings`: 1，`error`: 0，`warning`: 1，`info`: 0）。
- 已启用的 Error 规则（`E001`~`E006`）及 `W002`~`W004` 均无命中；仅命中 1 条 Warning 规则 `W001`（`silkscreen_clearance`）。
- Info 规则 `W005`（`测试点覆盖统计建议`）在规则目录中处于 `enabled: false` 状态，本次未参与检查。

---

### 1. 根因分析（按规则归类）

#### 规则 `W001`（`silkscreen_clearance` — 丝印压焊盘 / 丝印出板框）
- **命中数量**：1 条（`severity`: `warning`）
- **报告溯源**：
  - 文件位置：`pcb/PCB1.epcb2` 第 `361` 行
  - 问题描述：`丝印 'C1' 压到焊盘 C1:2`（`extra.issue`: `silk_on_pad`）
  - 涉及对象：位号 `C1`，丝印文本 `'C1'`，焊盘 `C1:2`（`pad_id`: `af904f310668056e:e15`），所在网络 `VCC`
  - 坐标位置：`(7.337781 mm, 7.221982 mm)` / `(288.889 mil, 284.33 mil)`
- **可能的工程成因**：
  1. **封装默认位号丝印未随布局同步避让**：从原理图导入 PCB 或旋转/移动器件 `C1` 时，丝印文本 `'C1'` 保留了封装默认相对位置或未随器件周边空间重排，导致与焊盘 `C1:2` 重叠。
  2. **手动调整位号后未复核丝印间距**：在摆放或对齐位号丝印 `'C1'` 时将其拖入了焊盘 `C1:2` 所在区域，且此前未执行或忽略了丝印压焊盘（`silk_on_pad`）的警告检查。
  3. **可制造性（DFM）影响**：丝印油墨若覆盖到焊盘 `C1:2`（`VCC` 网络）的阻焊开窗与焊盘铜皮区域，制板厂按常规工艺处理时会直接削去压盘部分的丝印（造成位号 `'C1'` 残缺，影响贴片与售后定位）；若未被削切干净，油墨残留会降低焊盘可焊性，引发 `C1:2` 虚焊或润湿不良风险。

---

### 2. 修复清单（按优先级排序）

#### 优先级 1：Error 级（`E001`~`E006`）
- **当前无待修复项**（`error`: 0）。

#### 优先级 2：Warning 级（`W001`）
1. **消除 `pcb/PCB1.epcb2` 中丝印 `'C1'` 压焊盘 `C1:2` 的问题（规则 `W001`）**
   - **定位对象**：在嘉立创 EDA 专业版中打开 `pcb\PCB1.epcb2`，跳转到坐标 `(7.337781 mm, 7.221982 mm)` / `(288.889 mil, 284.33 mil)`（对应 `pcb/PCB1.epcb2` 第 `361` 行），选中位号 `C1` 对应的丝印文本 `'C1'`。
   - **调整丝印位置**：将丝印文本 `'C1'` 移动或旋转至器件 `C1` 旁不与焊盘 `C1:2`（`pad_id`: `af904f310668056e:e15`，网络 `VCC`）及其他相邻焊盘/开窗重叠的空闲区域，同时确保调整后丝印不出板框（避免触发同规则下的“丝印出板框”）。
   - **检查关联拼板**：若工程中的 `panel\Panel1.epan2` 引用了 `pcb\PCB1.epcb2`，保存 PCB 修改后在拼板文件中同步更新，确认拼板视图下丝印状态正常。
   - **回归验证**：在嘉立创 EDA 专业版内运行 DRC 检查，并重新执行本次工程体检，确认 `total_findings` 降为 `0`（`by_rule.silkscreen_clearance` 清零）。

#### 优先级 3：Info 级（`W005`）
- **当前无命中项**（`info`: 0）；规则 `W005`（`测试点覆盖统计建议`）当前为 `enabled: false`，若后续需要评估测试点覆盖情况，可在规则配置中启用 `W005` 后重新体检。
