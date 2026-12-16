# eprj3-doctor 工程体检报告：xcheck eprj3-xcheck-1797397237884

- **结论**：未通过 (FAIL)
- **总问题数**：6（Error: 5，Warning: 1，Info: 0）

## 问题明细

| 严重度 | 规则 | 问题描述 | 位号 | 网络 | 坐标 (mm) | 文件与行号 |
| --- | --- | --- | --- | --- | --- | --- |
| ERROR | `E001` 未连接网络 / 悬空引脚 | 单端网络 'GND' 在 PCB 中仅连接 1 个焊盘 | - | GND | (25.400, 25.400) | `pcb/pcb1.epcb2:149` |
| ERROR | `E001` 未连接网络 / 悬空引脚 | 单端网络 'VCC' 在 PCB 中仅连接 1 个焊盘 | - | VCC | (40.640, 25.400) | `pcb/pcb1.epcb2:151` |
| ERROR | `E001` 未连接网络 / 悬空引脚 | 原理图页 P1 器件 None 引脚 1 悬空未连接 | - | - | (96.520, 101.600) | `sch/Schematic1/p1.esch2:157` |
| ERROR | `E001` 未连接网络 / 悬空引脚 | 原理图页 P1 器件 None 引脚 2 悬空未连接 | - | - | (106.680, 101.600) | `sch/Schematic1/p1.esch2:157` |
| ERROR | `E002` 位号重复 / 缺失 | 原理图器件位号缺失或未编号: ''（页 P1） | - | - | (101.600, 101.600) | `sch/Schematic1/p1.esch2:157` |
| WARNING | `W003` PCB 板框缺失 | PCB 'PCB1' 缺少板框（BOARD_OUTLINE），丝印出板框等检查无法执行 | - | - | - | pcb/pcb1.epcb2 |

## BOM 汇总

| 器件型号 | 规格值 | LCSC C 号 | 数量 | 位号 |
| --- | --- | --- | --- | --- |
| 0402 | - | C9900015844 | 1 | 1f43909cc2d0e6f7 |

## 覆盖率与有效配置

- **覆盖状态**：FULL
- **文档**：解析 8 / 发现 8
- **记录**：识别 319 / 遇到 319（head 解析错误 0，删除 5，覆盖 0）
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
| unconnected_net_or_pin | E001 | executed | 4 | 已执行 |
| duplicate_or_missing_designator | E002 | executed | 1 | 已执行 |
| missing_footprint | E003 | executed | 1 | 已执行 |
| silkscreen_clearance | W001 | na | 0 | 无丝印对象 |
| track_width_current | E004 | na | 0 | 无 LINE/ARC 走线 |
| bom_and_lcsc_part | W002 | executed | 1 | 已执行 |
| sch_pcb_consistency | E005 | executed | 1 | 已执行 |
| board_outline_missing | W003 | executed | 1 | 已执行 |
| clearance | E006 | executed | 2 | 已执行 |
| annular_ring | W004 | executed | 2 | 已执行 |
| testpoint_coverage | W005 | disabled | 0 | 配置关闭（enabled=false） |

## AI 诊断建议（模型：gemini-4-hydrogen-high）

## 1. 体检结论

工程 `xcheck eprj3-xcheck-1797397237884`（`folder` 格式）体检未通过（`passed: false`），共检出 `6` 项问题，包含 `5` 项 `error`、`1` 项 `warning`、`0` 项 `info`。当前工程存在未编号且引脚悬空的原理图器件、PCB 单端网络以及 PCB 板框缺失问题，且板框缺失导致部分依赖外形边界的检查无法执行。

---

## 2. 根因分析（按规则归类）

### 2.1 `E001` 未连接网络 / 悬空引脚（`unconnected_net_or_pin`，4 条 `error`）

1. **原理图侧（2 条）**
   - **报告定位**：`sch/Schematic1/p1.esch2` 第 `157` 行，页 `P1` 器件 `None` 的引脚 `1`（坐标 `96.52 mm, 101.6 mm` / `3800.0 mil, 4000.0 mil`）与引脚 `2`（坐标 `106.68 mm, 101.6 mm` / `4200.0 mil, 4000.0 mil`）均处于悬空状态。
   - **工程成因**：该两条记录与 `E002` 共同指向 `sch/Schematic1/p1.esch2` 第 `157` 行的同一器件（`component_id: 1f43909cc2d0e6f7`）。通常是因为在原理图放置器件后未绘制导线（Wire）或网络标签接入电路、导线端点未精确吸附到引脚连接点，或对故意不使用的引脚未放置非连接标识（No Connect）。

2. **PCB 侧（2 条）**
   - **报告定位**：`pcb/pcb1.epcb2` 中存在两个仅连接 `1` 个焊盘的单端网络，且 `designator` 均为 `null`：
     - 网络 `'GND'`：第 `149` 行，`pad_id: 6903525473d2886e`，`pad_count: 1`，坐标 `25.4 mm, 25.4 mm` / `1000.0 mil, 1000.0 mil`。
     - 网络 `'VCC'`：第 `151` 行，`pad_id: 84be143f0136425c`，`pad_count: 1`，坐标 `40.64 mm, 25.4 mm` / `1600.0 mil, 1000.0 mil`。
   - **工程成因**：
     - 原理图中的相关电路尚未完成连线或未执行原理图向 PCB 的同步（Update PCB），导致 `'GND'` 与 `'VCC'` 在 PCB 端仅存在孤立的单个节点，未能形成至少包含 2 个焊盘的完整电气网络；
     - 或在 PCB 编辑器中直接放置了未关联原理图位号（`designator: null`）的独立焊盘并手动指派了 `'GND'` / `'VCC'` 网络，但未连接至其他同网络焊盘或铺铜区。

### 2.2 `E002` 位号重复 / 缺失（`duplicate_or_missing_designator`，1 条 `error`）

- **报告定位**：`sch/Schematic1/p1.esch2` 第 `157` 行，页 `P1`（`scope: schematic`，`component_id: 1f43909cc2d0e6f7`，坐标 `101.6 mm, 101.6 mm` / `4000.0 mil, 4000.0 mil`），器件位号为空 `''`。
- **工程成因**：从符号库放置器件后未执行位号自动/手动编号（Annotate），或人工清空了位号属性。位号缺失会导致无法在原理图与 PCB 之间建立稳定的器件映射（影响 `E005` 原理图与 PCB 位号一致性检查），同时也会使后续 BOM 导出失去定位标识。

### 2.3 `W003` PCB 板框缺失（`board_outline_missing`，1 条 `warning`）

- **报告定位**：`pcb/pcb1.epcb2` 中 `'PCB1'` 缺少 `BOARD_OUTLINE`。
- **工程成因**：新建 PCB 后尚未在板框层绘制闭合外形，或外形图元被误画在非板框层（如丝印层、机械层等），导致静态规则引擎无法识别 `BOARD_OUTLINE`。板框缺失除影响制板外形定义与关联拼板文件 `panel/panel1.epan2` 外，如报告明确指出的，还会使规则目录中的 `W001`（丝印压焊盘 / 丝印出板框）等依赖板框边界的检查无法执行。

---

## 3. 修复清单（按优先级排序）

严格按 `error` > `warning` > `info` 排序，并遵循“先原理图、后 PCB、再复检”的工程依赖顺序执行：

### 优先级 1（`error`）：`E002` 修复原理图器件位号缺失
- **目标文件**：`sch/Schematic1/p1.esch2`（页 `P1`，第 `157` 行，`component_id: 1f43909cc2d0e6f7`）
- **执行步骤**：
  1. 在原理图页 `P1` 定位至坐标 `(101.6 mm, 101.6 mm)` / `(4000.0 mil, 4000.0 mil)` 处的未编号器件。
  2. 判断该器件是否属于有效电路：若为误放置器件，直接删除；若为有效器件，在属性面板中分配唯一位号，或运行原理图自动编号功能补全位号。
  3. 保存 `sch/Schematic1/p1.esch2`。

### 优先级 2（`error`）：`E001` 处理原理图引脚 `1` 与引脚 `2` 悬空
- **目标文件**：`sch/Schematic1/p1.esch2`（页 `P1`，第 `157` 行）
- **执行步骤**：
  1. 若在优先级 1 中保留了 `component_id: 1f43909cc2d0e6f7`，分别定位引脚 `1`（`96.52 mm, 101.6 mm` / `3800.0 mil, 4000.0 mil`）与引脚 `2`（`106.68 mm, 101.6 mm` / `4200.0 mil, 4000.0 mil`）。
  2. 使用导线或网络标签将两引脚接入对应网络，并确认导线端点与引脚电气连接点准确吸附；若某个引脚设计上确需悬空，放置非连接标识（No Connect）。
  3. 保存原理图并执行原理图更新至 PCB（Update PCB），将变更同步至 `pcb/pcb1.epcb2`。

### 优先级 3（`error`）：`E001` 消除 PCB 单端网络 `'GND'` 与 `'VCC'`
- **目标文件**：`pcb/pcb1.epcb2`（第 `149` 行与第 `151` 行）
- **执行步骤**：
  1. 打开 `pcb/pcb1.epcb2`，分别定位以下两处 `designator` 为 `null` 的孤立焊盘：
     - `'GND'` 焊盘（`pad_id: 6903525473d2886e`，坐标 `25.4 mm, 25.4 mm` / `1000.0 mil, 1000.0 mil`）
     - `'VCC'` 焊盘（`pad_id: 84be143f0136425c`，坐标 `40.64 mm, 25.4 mm` / `1600.0 mil, 1000.0 mil`）
  2. 若上述焊盘为接口/电源引入点，确认优先级 2 同步过来的器件焊盘已在 PCB 中就位，并使用走线或对应网络铺铜将其与同网络的其他焊盘连通，确保 `'GND'` 与 `'VCC'` 各自的连接焊盘数不少于 `2` 个。
  3. 若上述焊盘为多余或误放置的独立焊盘，核实后直接删除。
  4. 保存 `pcb/pcb1.epcb2`。

### 优先级 4（`warning`）：`W003` 为 `'PCB1'` 补全闭合板框 `BOARD_OUTLINE`
- **目标文件**：`pcb/pcb1.epcb2`（`'PCB1'`）
- **执行步骤**：
  1. 在 `pcb/pcb1.epcb2` 中切换至板框层（`BOARD_OUTLINE`），围绕所有焊盘与走线区域绘制连续、封闭、无自交的外形轮廓；若工程中已在其他图层绘制外形，将其图层修改为板框层。
  2. 保存 `pcb/pcb1.epcb2` 后，检查关联的拼板文件 `panel/panel1.epan2`，确认拼板引用中的单板外形同步无误。

### 优先级 5（复检与未启用规则提示）：重新执行体检并核查 `W001` 及 `W005`
- **执行步骤**：
  1. 完成上述 4 步修改后重新运行工程体检，确认 `error` 与 `warning` 均清零（`passed: true`）。
  2. 重点查看补全 `BOARD_OUTLINE` 后恢复执行的 `W001`（丝印压焊盘 / 丝印出板框）结果，以及其他已启用规则（`E003`、`E004`、`E005`、`E006`、`W002`、`W004`）是否出现新检出项。
  3. 当前报告无 `info` 项（`info: 0`），规则目录中的 `W005`（测试点覆盖统计建议，`severity: info`）处于 `enabled: false` 状态；若后续有可测性统计需求，可按需启用该规则后复检。
