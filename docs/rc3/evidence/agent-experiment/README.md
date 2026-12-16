# RC3 真实 Agent 端到端实验

> 真实模型（本地反代 qwen4-max，免钥已授权无新增费用）+ 真实 MCP stdio 工具调用 + 真实工程副本。
> 复现：`python scripts/rc3_agent_experiment.py`。核心判定不依赖模型。

## 用户自然语言要求
> 这块板子我要交给 AI 改。要求：J1 USB 连接器的位置必须保持不变（允许误差不超过 0.05 毫米），U1 主控的封装不能换，任何器件都不允许被偷偷删除，而且不能引入新的错误级问题。请把这些要求写成声明式设计测试。

## 闭环（PASS → FAIL → PASS）
| 步 | 动作 | 结果 |
|---|---|---|
| 1 | qwen4-max 从自然语言生成规格 | source=local-model，6 条测试（见 design-tests.json） |
| 2 | MCP validate_test_spec | ok=true，errors=[] |
| 3 | 冻结基线 | semantic_sha256=5bb7c1d2… |
| 4 | MCP run_design_tests（before） | **PASS 6/6** |
| 5 | MCP run_design_tests（after-moved，J1 +1.2mm） | **FAIL 5/6**（T003 position_out_of_tolerance） |
| 6 | MCP explain_test_failure | reason=position_out_of_tolerance → 器件位移超过允许容差 |
| 7 | 修正副本（恢复 J1）→ MCP run_design_tests | **PASS 6/6** |

结论：closed_loop = **True**。

## 模型生成的规格（真实输出，非手写）
T001 component_exists J1 / T002 component_exists U1 / T003 position_unchanged J1 tolerance_mm=0.05 /
T004 footprint_unchanged U1 / T005 no_unexpected_deletions allow_deletions=[] / T006 no_new_findings severity=["error"]。
模型准确映射了全部四条要求，并主动补充存在性检查；规格经 schema+语义校验后绑定基线 sha256。

## 归档文件
- model-generation.json：模型请求体 + 原始响应 + 生成规格（source=local-model）
- design-tests.json：校验后绑定基线的最终规格
- baseline.json：冻结基线
- result-before.json / result-after-moved.json / result-fixed.json：三次真实 MCP 验收结果
- explanation.json：失败结构化解释
- experiment-log.json：逐步工具调用与结论

## 意义
证明 AI Agent 能通过自然语言独立使用本框架：生成可执行设计测试 → 调用确定性验收 → 读取结构化失败原因 → 修正 → 复验。
模型只负责生成候选规格，最终 PASS/FAIL 完全由确定性引擎对真实工程数据判定。