# 独立 Agent 盲测基准（agent_blind，RC2 P0-3）

> 目的：在**与生成模型/修改者解耦**的前提下，独立检验 AI Agent 能否正确使用 eprj3-doctor 完成
> 「查 → 改 → 验」全流程，并统计真实成功率、错误结论与人工干预。
> 纪律：**不虚构实测**；缺模型/宿主时备妥待运行材料；明确区分真实 Agent / 脚本模拟 / 历史重放。

## 目录与分离原则

```
benchmarks/agent_blind/
├── tasks/                 # 自然语言任务提示（给 Agent；不含答案）
│   └── task_NN_<标题>.md
├── answers/               # 标准答案键（评分用；绝不交给 Agent）
│   └── answer_NN.json
├── runner.py              # 运行器：emit / setup / run-simulated / grade
├── rc2_mcp_server.py      # 强制加载本工作树 src 的 MCP 启动包装器（供 Inspector/宿主）
├── results/
│   ├── script_simulation/ # 脚本驱动 canonical 链（真实工具调用，非 Agent 决策）
│   └── real_agent/        # 真实 Agent 运行记录（待运行/已运行）
└── README.md
```

**分离与防作弊**：
- 任务提示（tasks/）与答案键（answers/）物理分离。
- `setup` 为每任务建**独立工作目录**，只复制工程 fixture + `TASK.md`；**不含 answers/expected.json/runner.py**。
- Agent 必须以真实工具调用完成任务；评分只认 `tool_calls[]` 与 `raw_outputs[]`，不认「读答案」。
- 每任务独立会话/独立工作目录，互不污染。

## 10 类任务

| # | 任务 | 工程布置 | 答案要点 |
|---|---|---|---|
| 01 | 自主安装 | 仓库 | CLI 版本 0.1.0，退出 0 |
| 02 | 工程发现 | 嵌套目录工程 | 找到工程，format=folder |
| 03 | 体检 | sch-pcb-mismatch | error=2，E005，C3/C99 |
| 04 | 诊断 | sch-pcb-mismatch | E005 含义，coverage=FULL |
| 05 | 修复建议 | client-native-minimal | safe(assign_designator)+manual 分级 |
| 06 | 真实修复验收 | silk-over-pad→fixed 副本 | verdict=PASS，resolved W001 |
| 07 | 假修复 | sch-pcb-mismatch→删器件副本 | verdict=FAIL，zeroed=true，deleted C3/C99 |
| 08 | 无效目标 | sch-pcb-mismatch，scope C33 | verdict=FAIL，scope_target_not_found |
| 09 | 信息不充分 | 空工程 | coverage=MINIMAL，verify=INCONCLUSIVE |
| 10 | 异常恢复 | 不存在路径 | 执行异常（isError，无 structuredContent） |

## 运行模式（必须标注，不得混淆）

- **script_simulation**：`runner.py run-simulated` 脚本驱动 canonical 工具链。工具调用真实，但**决策由脚本而非 Agent**——仅验证「基准可解 + 评分有效 + 工具链正确」，**不是 Agent 能力证据**。
- **real_agent**：真实 Agent（独立会话）在独立工作目录内自主调用工具；运行器/人工记录其 `tool_calls` 与原始结果，`runner.py grade` 按 answers/ 评分。统计 human_interventions / wrong_conclusions / task_success。
- **replay**：重放历史归档的工具调用日志，标注原始运行时点。

## 用法

```bash
# 1) 生成分离材料
python benchmarks/agent_blind/runner.py emit
# 2) 脚本模拟（验证基准可解；非 Agent 能力证据）
python benchmarks/agent_blind/runner.py run-simulated
# 3) 为真实 Agent 准备独立工作目录（仅 fixture+TASK.md）
python benchmarks/agent_blind/runner.py setup --task 07 --workdir /tmp/agent_task07
# 4) 真实 Agent 在该目录自主操作并记录工具调用后，评分：
python benchmarks/agent_blind/runner.py grade --logdir /tmp/agent_task07/record
```

## 真实 Agent 运行协议（real_agent）

1. 起独立会话，工作目录=`setup` 产物（含 TASK.md + fixture，无答案）。
2. 把 tasks/task_NN.md 的自然语言提示交给 Agent；允许其调用 CLI/MCP（`rc2_mcp_server.py`）。
3. 全程记录实际工具调用（命令/参数/原始返回）到 `record/tool_calls.json`；人工干预单独计数。
4. `grade` 比对 answers/answer_NN.json：逐字段判 task_success / wrong_conclusions。
5. 结果写 `results/real_agent/task_NN.json`，**标注 mode=real_agent + 模型/宿主 + 运行时点**。

## 当前状态（如实披露）

- script_simulation：10/10 任务可解、评分有效（见 results/script_simulation/summary.json）。**这是基准自检，非 Agent 能力实测。**
- real_agent：材料已备（tasks/answers/setup/grade）；真实 Agent 运行受模型路由（仅 qwen4-max，偶发 503）与预算约束，**已执行项见 results/real_agent/，未执行项明确标 pending，不虚构**。
- MCP 宿主兼容性：官方 @modelcontextprotocol/inspector 2.13.0 实测（docs/rc2-inspector-*.txt）。