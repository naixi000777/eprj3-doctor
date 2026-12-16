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

**体检结论**：工程 `xcheck eprj3-xcheck-1797397237884`（`folder` 格式）体检未通过（`passed: false`），共检出 `6` 项问题，包含 `5` 项 `error`（`E001` 占 `4` 项、`E002` 占 `1` 项）与 `1` 项 `warning`（`W003`），`info` 为 `0` 项。

---

### 一、根因分析（按规则归类）

#### 1. `E002`（`duplicate_or_missing_designator` — 位号重复 / 缺失，`error`，共 1 条）
- **定位溯源**：`sch/Schematic1/p1.esch2` 第 `157` 行，页 `P1`，坐标 `(101.6 mm, 101.6 mm)` / `(4000.0 mil, 4000.0 mil)`，`component_id` 为 `1f43909cc2d0e6f7`，`designator` 为 `null`（位号为空字符串 `''`）。
- **工程成因**：
  - 在原理图页 `P1` 放置器件 `1f43909cc2d0e6f7` 后，未执行原理图编号或手动清空了位号属性。
  - **连锁影响**：该记录与两条原理图悬空引脚记录（`E001`）同处于 `sch/Schematic1/p1.esch2` 第 `157` 行，且引脚坐标 `(96.52 mm, 101.6 mm)` 与 `(106.68 mm, 101.6 mm)` 恰好对称分布在该器件中心 `(101.6 mm, 101.6 mm)` 左右两侧各 `5.08 mm`（`200.0 mil`）处，报错信息均显示 `器件 None`。说明该缺失位号的器件尚未完成命名与电气连接，也会阻断后续正常的原理图-PCB 同步与位号一致性校验。

#### 2. `E001`（`unconnected_net_or_pin` — 未连接网络 / 悬空引脚，`error`，共 4 条）
该规则下存在原理图侧与 PCB 侧两类成因：

1. **原理图侧悬空引脚（2 条）**
   - **定位溯源**：
     - `sch/Schematic1/p1.esch2` 第 `157` 行，页 `P1`，`pin_number: "1"`，坐标 `(96.52 mm, 101.6 mm)` / `(3800.0 mil, 4000.0 mil)`，`designator: null`，`net_name: null`。
     - `sch/Schematic1/p1.esch2` 第 `157` 行，页 `P1`，`pin_number: "2"`，坐标 `(106.68 mm, 101.6 mm)` / `(4200.0 mil, 4000.0 mil)`，`designator: null`，`net_name: null`。
   - **工程成因**：器件 `1f43909cc2d0e6f7` 放置到 `P1` 页后，引脚 `1` 和引脚 `2` 未连接导线或网络标签（或导线未真正吸附到引脚电气端点、偏离栅格），且未放置非连接标识，导致两个引脚均处于 `net_name: null` 的悬空状态。

2. **PCB 侧单端网络（2 条）**
   - **定位溯源**：
     - `pcb/pcb1.epcb2` 第 `149` 行，网络 `GND`，坐标 `(25.4 mm, 25.4 mm)` / `(1000.0 mil, 1000.0 mil)`，`pad_count: 1`，`pad_id: "6903525473d2886e"`，`designator: null`。
     - `pcb/pcb1.epcb2` 第 `151` 行，网络 `VCC`，坐标 `(40.64 mm, 25.4 mm)` / `(1600.0 mil, 1000.0 mil)`，`pad_count: 1`，`pad_id: "84be143f0136425c"`，`designator: null`。
   - **工程成因**：
     - `PCB1` 中存在 `designator: null` 的孤立焊盘，或原理图尚未与 PCB 完成同步（例如原理图中未连线的器件 `1f43909cc2d0e6f7` 与 `VCC`/`GND` 回路尚未建立并更新至 `pcb/pcb1.epcb2`），导致 `GND` 和 `VCC` 各自仅挂载了 `1` 个焊盘。
     - 单端网络意味着供电或接地无法形成闭环回路，属于开路缺陷。

#### 3. `W003`（`board_outline_missing` — PCB 板框缺失，`warning`，共 1 条）
- **定位溯源**：`pcb/pcb1.epcb2`（`line: null`），PCB 名称 `PCB1`，缺失 `BOARD_OUTLINE`。
- **工程成因**：
  - 在 `pcb/pcb1.epcb2` 中未绘制 `BOARD_OUTLINE`（或轮廓画在非板框层、轮廓首尾未闭合，导致无法识别为有效板框）。
  - **连锁影响**：
    1. 报告明确指出因缺少 `BOARD_OUTLINE`，导致“丝印出板框等检查无法执行”（影响已启用的 `W001` `丝印压焊盘 / 丝印出板框` 检查完整性）；
    2. 工程摘要中包含拼板文件 `panel\panel1.epan2`，单板缺少板框将导致板厂无法确定单板外形切割边界与拼板定位依据。

> **规则覆盖说明**：规则目录中 `W005`（`测试点覆盖统计建议`，`info`）处于 `enabled: false` 未启用状态；其余已启用规则（`E003`、`E004`、`E005`、`E006`、`W002`、`W004`）本次未触发告警，其中 `W001` 的丝印出板框部分需待 `W003` 修复后方可执行。

---

### 二、按优先级排序的修复清单

按 **`error` 优先于 `warning`**，并遵循“先修原理图位号与连接 → 同步更新 PCB 消除单端网络 → 补全 PCB 板框 → 全量复检”的顺序执行：

#### 优先级 1（`error` / `E002`）：补全或清理原理图缺失位号
1. 打开原理图文件 `sch/Schematic1/p1.esch2`（页 `P1`），定位坐标 `(101.6 mm, 101.6 mm)` / `(4000.0 mil, 4000.0 mil)` 处、`component_id` 为 `1f43909cc2d0e6f7`（对应源文件第 `157` 行）的器件。
2. 核对设计意图：
   - 若该器件为有效电路器件：在属性面板中为其指定唯一位号，或使用原理图编号功能为其分配有效位号，确保位号不再为空字符串 `''`。
   - 若该器件为误放置的多余器件：直接删除该器件，并在后续步骤中同步清理 PCB。

#### 优先级 2（`error` / `E001` 原理图侧）：处理引脚 `1`、`2` 悬空
1. 在 `sch/Schematic1/p1.esch2` 页 `P1` 定位引脚 `1`（`(96.52 mm, 101.6 mm)` / `(3800.0 mil, 4000.0 mil)`）和引脚 `2`（`(106.68 mm, 101.6 mm)` / `(4200.0 mil, 4000.0 mil)`）（第 `157` 行）。
2. 若器件保留：
   - 对需要接入电路的引脚，对齐栅格从引脚端点拉出导线并连接到目标网络或放置对应的网络标签（如 `VCC`、`GND` 或信号网络），确认引脚端点电气吸合无未连接标记；
   - 对设计上明确不连接的引脚，放置非连接（No Connect / NC）标识。
3. 保存 `sch/Schematic1/p1.esch2` 并执行原理图电气规则检查（ERC），确认无 `E001` 与 `E002` 报错。

#### 优先级 3（`error` / `E001` PCB 侧）：消除 `GND` 与 `VCC` 单端网络
1. 在完成原理图修改后，执行原理图向 `pcb/pcb1.epcb2`（`PCB1`）的更新同步（Update PCB）。
2. 在 `pcb/pcb1.epcb2` 中定位以下两处焊盘（均显示 `designator: null`、`pad_count: 1`）：
   - `GND` 网络焊盘：`pad_id` 为 `6903525473d2886e`，坐标 `(25.4 mm, 25.4 mm)` / `(1000.0 mil, 1000.0 mil)`（第 `149` 行）；
   - `VCC` 网络焊盘：`pad_id` 为 `84be143f0136425c`，坐标 `(40.64 mm, 25.4 mm)` / `(1600.0 mil, 1000.0 mil)`（第 `151` 行）。
3. 核对两处焊盘来源并处理：
   - 若由未同步器件引起：待步骤 1、2 同步至 PCB 后，确认 `GND` 与 `VCC` 各自连接至至少 `2` 个及以上焊盘并完成走线或敷铜连接；
   - 若为误放置的孤立焊盘：核对不需要后直接删除该孤立焊盘（或纠正其误分配的网络并接入对应完整网络）。

#### 优先级 4（`warning` / `W003`）：补全 `PCB1` 板框（`BOARD_OUTLINE`）
1. 打开 `pcb/pcb1.epcb2`（`PCB1`），将当前编辑层切换至板框层（BoardOutline 层）。
2. 围绕有效电路区域绘制闭合的 `BOARD_OUTLINE` 轮廓（确保 `(25.4 mm, 25.4 mm)` 与 `(40.64 mm, 25.4 mm)` 等保留的焊盘及器件均处于板框内部并留有满足制造要求的板边安全间距，且轮廓闭合无断点）。
3. 保存 `pcb/pcb1.epcb2`；若工程继续使用 `panel\panel1.epan2`，同步刷新并核对拼板文件中的单板外形边界。

#### 优先级 5（回归复检）：重新执行工程体检
1. 全部修改并保存后，重新运行一次完整的工程静态体检。
2. 确认汇总中 `E001`、`E002`、`W003` 均归零且 `passed` 为 `true`；同时重点复查补全 `BOARD_OUTLINE` 后新解锁执行的 `W001`（`丝印压焊盘 / 丝印出板框`）是否产生新的告警并按需修正。
