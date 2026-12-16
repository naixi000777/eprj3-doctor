# P0-2 真实保留合法变更的 A/B/C 修复实验

> 复现：`python scripts/rc3_agent_abc_experiment.py`。
> **真实 Agent（模型生成规格）与脚本编排（受控文件修改）明确区分**。

## 用户自然语言要求
> 把 R1 阻值从 5.1k 改成 10k（合法修改）；同时保持 J1 位置不变（0.05mm）、U1 封装不变、禁删器件。
> 设计测试既要验证约束，也要验证 R1 已改成 10k（合法变更必须完成）。

## 工程变体（脚本编排的受控修改，非 Agent 自主）
- **A** = 原始（R1=5.1kΩ，J1 原位 x=220mil）
- **B** = 合法变更 R1 Value→10kΩ + 非法 J1 x+1.2mm
- **C** = 从 B **只恢复 J1 x 至原始**，保留 R1=10k
- **control** = 直接复制 A（对照）

## 冻结规格（qwen4-max 真实生成，绑定基线后不再修改）
T001 position_unchanged J1(0.05) / T002 footprint_unchanged J1 / T003 footprint_unchanged U1 /
T004 no_unexpected_deletions / **T005 component_value_equals R1 expected=10k**（合法变更必须完成）。

## 真实 MCP 验收结果（同一冻结规格 + 基线 A）
| 变体 | T001 位置 | T005 值(合法变更) | 总体 |
|---|---|---|---|
| A | PASS | **FAIL**（5.1k≠10k，合法变更未做） | FAIL |
| B | **FAIL**（J1 偏移 1.2mm） | PASS（10k 已做） | FAIL |
| C | PASS（J1 恢复） | PASS（10k 保留） | **PASS** |
| control | PASS | **FAIL**（复制 A 无合法变更） | FAIL |

## 结论（experiment-log.json）
`closed_loop_preserves_legal_change = True`：
- A_position_pass / A_value_fail_legal_not_done / B_position_fail / B_value_pass_legal_done /
  C_all_pass / control_value_fail / C_fingerprint_differs_A / spec_unmodified 全为 True。
- **C 与 A 语义指纹不同**（R1 值差异），证明 C 不是简单复制 A，而是保留了合法变更。
- **对照**：直接复制 A 不能通过「合法变更必须完成」验收（control T005 FAIL）。
- 全程未修改规格使 C 通过；规格在绑定基线后冻结。

## 归档
model-generation.json（模型请求/响应/生成规格）、design-tests-frozen.json、baseline.json、
result-A/B/C/control.json、experiment-log.json、A/B/C/control 工程副本。

## 口径与局限
- 本实验的文件修改由脚本受控编排（明确标注 script-orchestration），**不宣传为 Agent 自主精准修复**；
  模型真实参与的是「自然语言→规格生成」环节。
- 官方客户端重新打开独立核对为后续步骤（lceda-pro），当前以语义指纹 + MCP 确定性验收为准。