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

## AI 诊断建议（模型：deepseek-v4.1-flash-1214）

## 一、体检结论

**体检通过，未发现任何问题项。**

依据报告：`total_findings = 0`，`error = 0`，`warning = 0`，`info = 0`，`by_rule` 为空，`passed = true`，问题明细为空数组 `[]`。

按报告给出的规则目录，本次检查覆盖的规则与命中情况如下：

| 规则 | 名称 | 级别 | 是否启用 | 命中 |
|---|---|---|---|---|
| E001 | 未连接网络 / 悬空引脚 | error | 是 | 0 |
| E002 | 位号重复 / 缺失 | error | 是 | 0 |
| E003 | 封装缺失 | error | 是 | 0 |
| E004 | 走线宽度与电流不匹配 | error | 是 | 0 |
| E005 | 原理图与 PCB 位号不一致 | error | 是 | 0 |
| E006 | 走线铜边间距预检查 | error | 是 | 0 |
| W001 | 丝印压焊盘 / 丝印出板框 | warning | 是 | 0 |
| W002 | BOM 汇总与 LCSC C 号缺失 | warning | 是 | 0 |
| W003 | PCB 板框缺失 | warning | 是 | 0 |
| W004 | 孔环不足 | warning | 是 | 0 |
| W005 | 测试点覆盖统计建议 | info | **否** | 未参与检查 |

## 二、根因分析

由于报告的 `by_rule` 为空，且 `total_findings = 0`，当前不存在可归类的失败项，因此没有需要追溯的工程成因。从报告本身可以确认以下几点：

1. **已启用的 10 条规则（E001–E006、W001–W004）全部 0 命中**，说明在这个检查层面内，悬空与未连接网络、位号重复或缺失、封装缺失、原理图与 PCB 位号一致性、走线宽度与电流、铜边间距预检查、丝印与板框、BOM 与 LCSC C 号、孔环等项均未触发告警。
2. **唯一未启用的是 W005（测试点覆盖统计建议，info 级）**，报告明确标记 `enabled: false`。因此，“0 条问题”并不等于“测试点覆盖已评估”，这一项属于检查盲区。
3. **工程包含仿真相关内容**：`sch_pages` 中有 `sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`，并对应 `sch\Simulation1\Simulation1.ecfg`、`sch\Simulation2\Simulation2.ecfg`。报告只说明这些文件存在，未提供其内容或与生产板的关联方式；因此无法从报告判断它们是否参与了可制造性规则的判定范围。
4. **工程具备完整的可制造性检查对象**：具备原理图页（`sch\Schematic1\P1.esch2`、`P2.esch2`、`P3.esch2`）、配置 `schematic1.ecfg`、变体 `Schematic1.evar`、PCB `pcb\PCB1.epcb2` 与拼板 `panel\Panel1.epan2`。也就是说，规则检查并非因缺少 PCB 或板框对象而“无从报错”；W003 板框缺失为 0 命中，即从规则侧未报告板框缺失。

> 说明：以上只依据报告字段，不对任何器件、网络、位号、坐标、线宽或电流数值作推断。

## 三、修复清单（按优先级排序）

**当前无 error / warning / info 待修复项，无需按优先级执行整改。** 下面仅列出与本次检查相关的核对动作；它们不是报告指出的缺陷，而是对检查边界与检查盲区的确认：

| 优先级 | 类型 | 动作 | 依据 |
|---|---|---|---|
| P0 | 确认（无缺陷） | 确认本次体检针对的是最终用于生产的工程版本：`pcb\PCB1.epcb2`、`panel\Panel1.epan2` 及原理图 `sch\Schematic1\P1~P3.esch2` 与变体 `Schematic1.evar` 处于预期状态；确认检查之后未再改动工程文件，否则需要重新体检。 | `files.pcbs`、`files.panels`、`files.sch_pages`、`files.sch_variants`、`passed: true` |
| P1 | 盲区补检 | 规则目录中 **W005（测试点覆盖统计建议）标记为 `enabled: false`**。如果生产阶段需要评估测试点覆盖情况，请在检查配置中启用 W005 后重新运行，或采用其他方式评估；本次结果不包含该维度结论。 | 规则目录 W005 `enabled: false`、`by_rule: {}` |
| P2 | 边界确认 | 确认仿真页与配置（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`、`Simulation1.ecfg`、`Simulation2.ecfg`）是否用于生产投板；如果仅用于仿真验证，建议在投板前另行确认生产用原理图、BOM 的导出范围，避免仿真用图纸混入生产输出。 | `files.sch_pages` 与 `files.sch_configs` 中列出的仿真条目 |
| P3 | 输出前复核 | 在确认工程状态未变化后，直接进入投板流程（下单与打样）；如果需要保留检查留痕，建议保存本次 `passed = true` 的体检报告及对应的工程版本。 | `passed: true`、`total_findings: 0` |

## 四、通用 DFM 建议（不针对本工程任何具体器件）

以下为流程层面建议，报告中不含对应参数，因此不指向任何具体位号、网络或数值：

1. **每次改版后重新体检**：修改原理图、PCB 或拼板后，重新运行同一套规则，避免旧报告覆盖新版本；如果工程使用变体（如报告中的 `.evar`），建议对各变体分别确认体检覆盖范围。
2. **关注“未启用”规则**：规则目录中的 `enabled` 字段决定检查是否覆盖；本轮 W005 未启用，类似禁用项容易被误认为“已通过”。
3. **仿真与生产图纸分离管理**：仿真用图纸和配置尽量与生产用原理图、BOM、PCB 分开管理，投板前确认导出范围。
4. **拼板与 PCB 同步校验**：拼板文件和单板文件分别确认后再下单，避免只检查其中一项。
5. **检查盲区主动补充**：规则引擎未覆盖的项目（如阻抗控制、叠层、工艺边、Mark 点、测试点覆盖等）建议按工艺要求人工复核或让后续规则补充覆盖。
6. **留痕可追溯**：把体检报告与工程版本、下单文件清单一起归档，便于后续批次追溯。

**再次明确：本报告不存在任何 error、warning 或 info 级问题项，本次体检结论为通过。**
