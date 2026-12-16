# 可选 AI 诊断层（AI Report）

## 功能定位：静态内核零幻觉 + 可选 AI 解读

eprj3-doctor 的 8 项体检规则是**确定性静态引擎**：结论可复现、可溯源，每条 finding 都带位号 / 网络 / 坐标 / 文件 / 行号。AI 层只做「解读」，不做「判定」：

- 把静态体检报告交给 **OpenAI 兼容**大模型，输出根因分析与按优先级排序的修复清单（error 优先于 warning）；
- system prompt 明确**严禁编造报告中不存在的参数、器件、位号、网络、坐标或文件**，所有引用必须来自报告原文；
- 问题明细最多上传 50 条，超出部分在 prompt 中注明截断，避免模型臆测未展示内容；
- **失败降级**：AI 调用失败（网络 / HTTP / 超时 / 响应异常）只在 stderr 警告，并在报告中写入 `ai_analysis.error`，静态体检结论与退出码**完全不受影响**；
- **零第三方依赖**：HTTP 只用标准库 `urllib.request`，与本项目「纯标准库」承诺一致。

不加 `--ai-report` 时，工具行为与输出和原来完全一致（报告中不会出现 `ai_analysis` 键）。

## 配置

| 环境变量 | CLI 覆盖 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `EPRJ3_AI_API_KEY` | 无（仅环境变量） | 是 | — | API 密钥，**只从环境变量读取**，不落仓库、不进日志 |
| `EPRJ3_AI_MODEL` | `--ai-model` | 是 | 无默认 | 厂商与模型版本（赛事要求注明，如 `deepseek-chat`） |
| `EPRJ3_AI_API_BASE` | `--ai-api-base` | 否 | `https://api.openai.com/v1` | OpenAI 兼容 base url |
| — | `--ai-report` | 开关 | 关 | 启用可选 AI 诊断 |
| — | `--ai-timeout` | 否 | `60` | AI 请求超时秒数 |
| — | `--ai-log PATH` | 否 | 无 | 把请求/响应归档为 UTF-8 JSON（赛事复现用） |

退出码约定：

- `--ai-report` 且**配置缺失**（缺 key 或 model）→ stderr 清晰报错并返回 `2`，不产出半成品报告；
- AI **调用失败** → stderr 警告 + `ai_analysis.error`，退出码仍按静态体检结果（`error > 0` 或 `--strict` 且 `warning > 0` → `1`，否则 `0`）；
- 非 `localhost` / `127.0.0.1` 的 `http://` base url 一律拒绝（要求 `https`），按调用失败降级处理。

## 多厂商兼容（同一 OpenAI 协议，换 base url 与模型即可）

| 厂商 | base url | 模型版本示例 |
| --- | --- | --- |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` / `deepseek-reasoner` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` / `qwen-max` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-plus` / `glm-4-air` |
| Kimi（月之暗面） | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` / `kimi-latest` |
| OpenAI（默认） | `https://api.openai.com/v1` | `gpt-4o` 等 |

> 模型版本以厂商当期文档为准；赛事归档必须写明**实际所用厂商与模型版本**（`--ai-model` 无默认值正是为此）。

## 完整示例命令

PowerShell（Windows）：

```powershell
$env:EPRJ3_AI_API_KEY = "sk-你的密钥"
eprj3-doctor check tests/fixtures/good-board/project `
  --ai-report --ai-model deepseek-chat `
  --ai-api-base https://api.deepseek.com/v1 `
  --format markdown --md-out report.md `
  --ai-log docs/ai-runs/deepseek-deepseek-chat.json
```

bash（Linux / macOS / Git Bash）：

```bash
export EPRJ3_AI_API_KEY="sk-你的密钥"
eprj3-doctor check tests/fixtures/good-board/project \
  --ai-report --ai-model deepseek-chat \
  --ai-api-base https://api.deepseek.com/v1 \
  --format markdown --md-out report.md \
  --ai-log docs/ai-runs/deepseek-deepseek-chat.json
```

输出：JSON 报告自然携带 `ai_analysis`；Markdown 追加「## AI 诊断建议（模型：xxx）」节；终端报告尾部打印该节（`--no-color` 时纯文本）。

无密钥本地冒烟（全部本地 mock，无外网）：

```bash
python -m unittest tests.test_ai_report -v
```

## 赛事复现归档约定

- 归档目录：`docs/ai-runs/`，文件名 `<vendor>-<model>.json`（如 `deepseek-deepseek-chat.json`、`qwen-qwen-plus.json`）。
- **同一 fixture + 同一 prompt 模板** → 请求体逐字节一致（`temperature=0.2`，findings 截断阈值 50），评委可据此复现。
- `--ai-log` 写出的 UTF-8 JSON 字段：

| 字段 | 内容 |
| --- | --- |
| `request_body` | 完整 `/chat/completions` 请求体（model / messages / temperature） |
| `response_body` | 成功时为完整响应 JSON（choices / usage 等）；HTTP 错误时为原始响应正文 |
| `error` | 仅失败时出现：中文可读错误信息 |
| `model` / `api_base` | 实际所用模型版本与接口地址 |
| `requested_at` | ISO8601 UTC 时间戳 |
| `project_name` / `summary` | 被体检工程名与静态体检汇总（复现锚点） |

- 复现步骤：设置同厂商 key / model / base → 对同一 fixture 重跑同一命令 → 对比 `request_body` 一致即可确认 prompt 未漂移。
- 本地测试归档可用 `127.0.0.1` mock 服务器（`http` 仅允许 `localhost` / `127.0.0.1`，供测试）。

## 安全说明

- API key **只从环境变量 `EPRJ3_AI_API_KEY` 读取**，不写入报告、归档日志或命令行参数；`--ai-log` 文件不含任何密钥。
- 非 loopback 的 `http://` 接口地址一律拒绝，强制 `https`，防止密钥明文传输。
- 上传内容仅工程摘要、体检汇总、问题明细与规则目录简表；工程本身可能含敏感信息，公开归档前请自行脱敏。
- AI 输出仅供参考与叙事补充，**静态规则引擎结论才是验收依据**。

## 真实厂商运行记录（已归档）

| 厂商 / 模型 | 样例 | 归档 |
| --- | --- | --- |
| DeepSeek `deepseek-v4.1-flash-1214`（2026-12-14 快照，经 uuapi.io OpenAI 兼容端点 `https://uuapi.io/v1`） | `tests/fixtures/sch-pcb-mismatch/project`（2 条 E005） | [`ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.json`](ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.json) + 同名 `.md` 诊断报告 |
| 同上 | `tests/fixtures/client-native-minimal/project`（5 error + 1 warning） | [`ai-runs/deepseek-v4.1-flash-1214-client-native-minimal.json`](ai-runs/deepseek-v4.1-flash-1214-client-native-minimal.json) + 同名 `.md` |

复现命令（key 自行经环境变量注入，勿写入仓库）：

```powershell
$env:EPRJ3_AI_API_KEY = "<你的密钥>"
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project --ai-report `
  --ai-model deepseek-v4.1-flash-1214 --ai-api-base https://uuapi.io/v1 `
  --ai-log docs/ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.json `
  --format markdown --md-out report.md
```

两次运行均退出码 1（静态 error 存在，语义不变）；诊断输出精确引用报告中的位号/文件/行号/坐标，并明确声明不推断报告未提供的信息（反幻觉 prompt 生效）；归档日志经检查不含密钥。
