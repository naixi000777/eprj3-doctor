# 多厂商兼容实测矩阵（AI 诊断层）

- **日期**：2026-12-16
- **冻结版本**：commit `184bad7`（CI 五 job 全绿后冻结）；**全部 10 组归档均在该 commit 重跑**（含 v4-pro 补跑），满足「同一作品版本 + 同一组测试样例」计数口径
- **测试样例（同一组）**：`tests/fixtures/sch-pcb-mismatch/project`（2×E005）、`tests/fixtures/client-native-minimal/project`（5 error+1 warning）
- **固定参数**：OpenAI 兼容通道 `temperature=0`（`EPRJ3_AI_TEMPERATURE=0`）；同一 system+user prompt 模板（`build_request_body` 确定性构造）
- **结论**：**2 家厂商 / 3 个模型实测通过**（DeepSeek、Google），6 组运行全部成功降级语义正确（静态 error 存在 → 退出码 1，AI 解读不改变结论）；归档不含任何密钥。

## 实测对照表

| 厂商 | 模型（快照） | 通道 | 样例 | temperature | request_id | tokens | 输出字数 | 状态 | 归档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DeepSeek | deepseek-v4.1-flash-1214 | OpenAI 兼容（uuapi.io/v1） | sch-pcb-mismatch | 0 | e99d8c98-6404-44b5-9761-552711aa5a9c | 5311 | 2261 | 成功 | [json](ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.json) / [md](ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.md) |
| DeepSeek | deepseek-v4.1-flash-1214 | 同上 | client-native-minimal | 0 | 060c1e68-63b9-48f7-a2ea-95bb49e6ae48 | 8022 | 4939 | 成功 | [json](ai-runs/deepseek-v4.1-flash-1214-client-native-minimal.json) / [md](ai-runs/deepseek-v4.1-flash-1214-client-native-minimal.md) |
| DeepSeek | deepseek-v4-pro-0813 | 同上 | sch-pcb-mismatch | 0 | 021797398614521ab536ac757ac87e581a3dec3853327174539dd | 8284 | 2634 | 成功 | [json](ai-runs/deepseek-v4-pro-0813-sch-pcb-mismatch.json) / [md](ai-runs/deepseek-v4-pro-0813-sch-pcb-mismatch.md) |
| DeepSeek | deepseek-v4-pro-0813 | 同上 | client-native-minimal | 0 | 0217973987212067ff1d47f6d01f5c641c440c63128335f858380 | 9454 | 3734 | 成功 | [json](ai-runs/deepseek-v4-pro-0813-client-native-minimal.json) / [md](ai-runs/deepseek-v4-pro-0813-client-native-minimal.md) |
| Google | gemini-4-hydrogen-high | 本机 Antigravity CLI（agy，`EPRJ3_AI_PROVIDER=agy`） | sch-pcb-mismatch | n/a（CLI 无温度参数，已注明） | —（CLI 通道无 request_id，归档 returncode=0） | — | 3472 | 成功 | [json](ai-runs/google-gemini-4-hydrogen-high-sch-pcb-mismatch.json) / [md](ai-runs/google-gemini-4-hydrogen-high-sch-pcb-mismatch.md) |
| Google | gemini-4-hydrogen-high | 同上 | client-native-minimal | n/a | — | — | 5050 | 成功 | [json](ai-runs/google-gemini-4-hydrogen-high-client-native-minimal.json) / [md](ai-runs/google-gemini-4-hydrogen-high-client-native-minimal.md) |
| DeepSeek | deepseek-v4.1-flash-1214 | OpenAI 兼容（uuapi.io/v1） | good-board | 0 | 见归档 json | 见归档 | 见归档 | 成功（无虚构错误） | [json](ai-runs/deepseek-v4.1-flash-1214-good-board.json) / [md](ai-runs/deepseek-v4.1-flash-1214-good-board.md) |
| DeepSeek | deepseek-v4.1-flash-1214 | 同上 | silk-over-pad | 0 | 见归档 json | 见归档 | 见归档 | 成功（warning/error 不混淆） | [json](ai-runs/deepseek-v4.1-flash-1214-silk-over-pad.json) / [md](ai-runs/deepseek-v4.1-flash-1214-silk-over-pad.md) |
| Google | gemini-4-hydrogen-high | 本机 agy CLI | good-board | n/a | — | — | 见归档 | 成功（无虚构错误） | [json](ai-runs/google-gemini-4-hydrogen-high-good-board.json) / [md](ai-runs/google-gemini-4-hydrogen-high-good-board.md) |
| Google | gemini-4-hydrogen-high | 同上 | silk-over-pad | n/a | — | — | 见归档 | 成功（warning/error 不混淆） | [json](ai-runs/google-gemini-4-hydrogen-high-silk-over-pad.json) / [md](ai-runs/google-gemini-4-hydrogen-high-silk-over-pad.md) |

> 厂商计数规则：同一家厂商只计一次 → 当前 **DeepSeek + Google = 2 家**。通义千问 / Kimi / 智谱 GLM 待密钥后按同一命令补跑（见下）。

## Prompt 漂移校验（同模板跨厂商字节一致）

对每组归档的 `request_body.messages` 做 SHA-256（ensure_ascii=False + sort_keys），冻结 commit 184bad7 实测：

| 样例 | prompt SHA-256 前 12 位 | 覆盖运行（跨厂商一致） |
| --- | --- | --- |
| good-board | `9fd7ba74902e` | flash-1214 + gemini 一致 |
| sch-pcb-mismatch | `cbc8e33302a6` | v4-pro-0813 + flash-1214 + gemini 一致 |
| client-native-minimal | `4bc64f7d8a6b` | v4-pro-0813 + flash-1214 + gemini 一致 |
| silk-over-pad | `bec1fa4d61f3` | flash-1214 + gemini 一致 |

即「同一作品版本 + 同一组测试样例 + 同一 prompt」成立，满足赛事复现计数口径。
冻结前预跑归档已被冻结重跑覆盖；历史 SHA（2d9a2f111ee7 / 5d2dd081fb3a）仅具历史参考意义。

## 归档字段约定（统一）

`provider`（openai-compatible / agy-cli）、`model`（快照 ID）、`api_base`、`requested_at`（ISO8601 UTC）、`request_body`（完整 messages/temperature）、`response_body`（OpenAI 通道为完整响应含 id/usage；agy 通道为 returncode+raw）、`error`（仅失败时）、`project_name`、`summary`（静态体检汇总，复现锚点）。**密钥绝不入档**（已用全文扫描断言）。

## 复现命令

```powershell
# OpenAI 兼容通道（任一厂商：换 base/model/key 即可）
$env:EPRJ3_AI_API_KEY = "<密钥，仅环境变量>"
$env:EPRJ3_AI_TEMPERATURE = "0"
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project --ai-report `
  --ai-model deepseek-v4.1-flash-1214 --ai-api-base https://uuapi.io/v1 `
  --ai-log docs/ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.json `
  --format markdown --md-out report.md

# Google Gemini 通道（本机已装 Antigravity CLI，无需密钥）
$env:EPRJ3_AI_PROVIDER = "agy"
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project --ai-report `
  --ai-model gemini-4-hydrogen-high --ai-timeout 240 `
  --ai-log docs/ai-runs/google-gemini-4-hydrogen-high-sch-pcb-mismatch.json
```

零密钥本地回归（CI 同款，无外网）：`python -m unittest tests.test_ai_report tests.test_ai_providers -v`

## 降级与失败语义

- 配置缺失（key/model）→ 退出码 2，不产出半成品报告；
- 调用失败（HTTP/网络/超时/CLI 缺失）→ stderr 警告 + `ai_analysis.error`，**静态结论与退出码不变**；
- 矩阵 6 组均成功，无降级触发；降级路径由 10+6 项本地 mock 测试覆盖。

## 待补厂商

### 事实校验与模型身份（评审 §4.4）

- `scripts/validate_ai_runs.py`：对全部归档输出做位号/网络越界检查（示例性引用如「例如填写 U1/R1」单独标注允许）；8 组运行全过。
- agy 适配器升级 `--output-format json`：归档 conversation_id/status/usage/duration；CLI 返回不含模型 id，身份链 = requested `--model` + 本机 `agy models` 清单 + conversation_id + CLI 路径，见 [ai-runs/google-adapter-identity.txt](ai-runs/google-adapter-identity.txt)。
- **冻结候选 commit 后需重跑全部厂商矩阵**（同版本同样例证据链）；本表当前为冻结前预跑记录。

通义千问（dashscope compatible-mode）、Kimi（api.moonshot.cn）、智谱 GLM（open.bigmodel.cn）——需用户提供对应密钥后按同一命令与样例补跑并追加本表；每家计一次。
