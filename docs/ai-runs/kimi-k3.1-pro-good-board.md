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

## AI 诊断建议（模型：kimi-k3.1-pro）

## 一、体检结论

**本次工程体检通过。** 报告显示：

- 总发现数 `total_findings = 0`，error / warning / info 三级均为 **0** 条；
- `by_rule` 为空，问题明细为空列表 `[]`；
- `passed = true`。

本工程未触发任何规则，**无需进行根因分析和逐条修复**。以下仅作检查覆盖说明与通用 DFM 建议。

## 二、检查覆盖说明（非问题，仅为覆盖范围溯源）

| 规则 | 名称 | 级别 | 执行状态 | 发现数 |
|---|---|---|---|---|
| E001 | 未连接网络 / 悬空引脚 | error | 已启用 | 0 |
| E002 | 位号重复 / 缺失 | error | 已启用 | 0 |
| E003 | 封装缺失 | error | 已启用 | 0 |
| E004 | 走线宽度与电流不匹配 | error | 已启用 | 0 |
| E005 | 原理图与 PCB 位号不一致 | error | 已启用 | 0 |
| E006 | 走线铜边间距预检查 | error | 已启用 | 0 |
| W001 | 丝印压焊盘 / 丝印出板框 | warning | 已启用 | 0 |
| W002 | BOM 汇总与 LCSC C 号缺失 | warning | 已启用 | 0 |
| W003 | PCB 板框缺失 | warning | 已启用 | 0 |
| W004 | 孔环不足 | warning | 已启用 | 0 |
| W005 | 测试点覆盖统计建议 | info | **未启用（`enabled: false`）** | 未评估 |

需要特别指出：**W005（测试点覆盖统计建议）处于禁用状态，本次“通过”不包含测试点覆盖率的评估**，这是本次体检唯一的覆盖盲区。

## 三、通用 DFM 建议（不针对任何具体器件/位号/网络）

以下均为通用性建议，不基于、也不代表本工程存在任何问题：

1. **【建议优先】启用 W005 后复检**：若产品后续需要 ICT、飞针或功能测试，建议在体检配置中启用测试点覆盖统计规则并重新运行，补齐本次检查的唯一盲区。
2. **【投产前必做】补充完整 ERC/DRC 与厂商 DFM 审核**：本体检为确定性静态规则引擎，无法覆盖阻抗控制、叠层设计、厂商特定工艺能力等动态项。投产前建议在嘉立创 EDA 专业版中执行完整电气规则检查与设计规则检查，并提交嘉立创 DFM 可制造性审核。
3. **【投产前确认】变体选择**：工程包含变体文件 `sch\Schematic1\Schematic1.evar`。若使用了变体 BOM，生成生产文件前请确认当前选中的变体正确，避免导出错误变体的 BOM。
4. **【投产前确认】BOM 导出范围**：工程包含两个仿真原理图组（`sch\Simulation1\Simulide1.esch2`、`sch\Simulation2\NGspice1.esch2`）。若仿真页内放置了元件，导出 BOM 时请确认范围仅覆盖正式原理图（Schematic1 的 P1–P3），防止仿真元件混入采购清单。
5. **【投产前确认】拼板参数**：工程包含拼板文件 `panel\Panel1.epan2`。投产前请核对拼板方式、工艺边、基准标记（fiducial）等参数与厂商工艺能力匹配。
6. **【变更管理】改版后复检**：E004、E006、W004 等间距/宽度类规则当前均已通过，但若后续改版涉及高电流路径或关键信号网络，建议保留工艺裕量，并在每次变更后重新运行本体检，确保规则零发现的状态得以维持。

**总结**：本工程当前状态健康，静态规则检查全部通过；唯一需要主动补齐的动作是视测试需求启用 W005 规则，并在投产前完成厂商侧 DFM 审核。
