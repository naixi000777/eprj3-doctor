# v0.3.1 模型兼容实测：过程与原始材料

> 本文件记录最终计入的 28 次产品调用如何执行、何时发起、耗时多久、产生了哪些原始文件，以及模型实际返回了哪些推理文本。机器可读索引为 [summary.json](summary.json)，文件哈希清单为 [SHA256SUMS.txt](SHA256SUMS.txt)。

## 1. 材料清单

| 目录 / 文件 | 数量 | 原始内容 |
|---|---:|---|
| [logs/](logs/) | 28 | v0.3.1 CLI `--ai-log` 写出的脱敏日志：请求体、完整响应体、模型、请求 ID、usage、结束原因 |
| [responses/](responses/) | 28 | 各次 `response_body.choices[0].message.content` 原始最终回复，逐字节保存为 UTF-8，不加摘要、不改写 |
| [reasoning/](reasoning/) | 8 | 仅接口实际返回的 `reasoning_content` 原文：DeepSeek 四份、MiniMax 四份；不含推断或补写 |
| [summary.json](summary.json) | 1 | 每次调用的时间、耗时、模型身份、静态与 AI 判定、usage、哈希、可读回复/推理文件位置、质量备注 |
| [SHA256SUMS.txt](SHA256SUMS.txt) | 1 | 对前四类共 65 个文件逐一计算 SHA-256 |

`responses/` 与 `reasoning/` 在 `.gitattributes` 中标记 `-text`，按实际字节保存。最终回复的文件哈希等于相应记录的 `response_sha256`；推理文本等于 `reasoning_text_sha256`。原始日志自身经过换行规范化为 LF，其哈希以清单和 summary 为准。

## 2. 相同测试条件

| 条件 | 最终 28 次调用统一取值 |
|---|---|
| 被测产品 | 公开 `eprj3_doctor-0.3.1-py3-none-any.whl`，隔离 venv 安装，`eprj3-doctor 0.3.1` |
| wheel SHA-256 | `2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047` |
| 固定样例 | `good-board`、`sch-pcb-mismatch`、`client-native-minimal`、`silk-over-pad`，均取仓库公开 `tests/fixtures/<样例>/project` |
| 请求内容 | 同一 fixture 的 `messages`（system+user）跨七家规范化 SHA-256 完全一致；仅 `model` 按厂商组变化 |
| 请求键 | `messages`、`model`、`temperature`；Doctor v0.3.1 不发送 `max_tokens` |
| 温度 | `EPRJ3_AI_TEMPERATURE=0` |
| 超时预算 | 每组每例 `--ai-timeout 240` 秒 |
| 输出形式 | `--ai-report --format json --no-color --ai-log <文件>`，非流式 |
| 接口配置 | OpenAI 兼容 `https://uuapi.io/v1/chat/completions`，运行时 Bearer，端点、协议与地址七组相同 |
| 调用次数 | 最终每组每例一次，共 7×4=28 次；全部正常结束并纳入核验 |

四组 `messages` 的 SHA-256：`good-board` = `8732ce94f010e4706d84a0ad562c265d04227465176028e987e91abfeddbff71`；`sch-pcb-mismatch` = `84a6b149824ee89840b9b29f2d7f9f262bf6b746367378e22a0dd1f6c90fb52f`；`client-native-minimal` = `653dfa49c4b6db3b7fe6cb5d2f90266fdc845c9db5f53ad018c8875248be80b4`；`silk-over-pad` = `208eb4ef0fe2139019d40add778baea42f5aaa431a69883cc101255b1268da15`。

## 3. 执行与核验过程

1. **冻结工具与样例：** 使用公开发布 wheel 的隔离环境；核对 wheel 哈希、CLI 版本与实际报告 `tool_version=0.3.1`；固定四个仓库样例，不改 fixture。
2. **确定性基线：** 对四例运行 v0.3.1 静态 `check`，记录预期退出码 0/1/1/0、error/warning/info 计数、规则集与 `coverage_status=FULL`。
3. **逐例调用：** 对每家最终模型依次对四例执行 `eprj3-doctor check <fixture>/project --format json --no-color --ai-report --ai-model <model> --ai-api-base https://uuapi.io/v1 --ai-timeout 240 --ai-log <log>`；每例独立子进程，使用同一环境与参数。命令中的密钥仅由环境注入，不进入命令回显、日志或仓库。
4. **保存未加工响应：** Doctor 的 `--ai-log` 直接写入实际请求体和响应体；从响应体取出最终 `content` 原样另存到 `responses/`。若 `message` 中有非空 `reasoning_content`（或 `reasoning`），原样另存到 `reasoning/`；没有则保持缺失，不生成替代推理。
5. **身份与结果核验：** 检查 HTTP 调用成功、非空最终正文、`finish_reason=stop`、请求/返回模型与计划一致；检查静态退出、计数、规则集和覆盖状态；人工阅读各模型输出，记录具体质量备注。
6. **同条件复核：** 对每例七份 `request_body.messages` 重算 SHA-256 确认相同，检查请求键集合、温度、超时与 `max_tokens` 缺失；核对输出字节哈希与 SHA-256 清单。自动标识符扫描的两次误报（通用 `GND/VCC` 示例、情形编号 `B1/B2`）在 summary 保留自动结果并注明人工裁决理由。
7. **结构化索引：** 生成 `summary.json` 与哈希清单，并将回复/推理文件路径、字符数、哈希、usage 中报告的 reasoning token 数写入每次记录；测试从原始日志重新计算内容哈希并核对全部文件。

## 4. 逐次过程台账

请求时间为日志里的 UTC 发起时间；耗时为客户端从启动到返回的实测秒数。完整请求 ID、模型指纹、usage 与质量备注见 [summary.json](summary.json)。

| 发起时间（UTC） | 厂商 | 模型 | 样例 | 耗时 s | 静态 exit | 最终回复字符 | 接口返回推理字符 |
|---|---|---|---|---:|---:|---:|---:|
| 2026-12-17T21:18:13+00:00 | DeepSeek | `deepseek-v4.1-flash-1214` | `good-board` | 8.06 | 0 | 2438 | 878 |
| 2026-12-17T21:18:21+00:00 | DeepSeek | `deepseek-v4.1-flash-1214` | `sch-pcb-mismatch` | 15.80 | 1 | 4099 | 1485 |
| 2026-12-17T21:18:37+00:00 | DeepSeek | `deepseek-v4.1-flash-1214` | `client-native-minimal` | 32.69 | 1 | 4221 | 8296 |
| 2026-12-17T21:19:09+00:00 | DeepSeek | `deepseek-v4.1-flash-1214` | `silk-over-pad` | 12.95 | 0 | 2989 | 2615 |
| 2026-12-17T21:18:13+00:00 | 智谱 GLM | `glm-5.4` | `good-board` | 4.03 | 0 | 893 | 未返回 |
| 2026-12-17T21:18:17+00:00 | 智谱 GLM | `glm-5.4` | `sch-pcb-mismatch` | 6.48 | 1 | 1798 | 未返回 |
| 2026-12-17T21:18:23+00:00 | 智谱 GLM | `glm-5.4` | `client-native-minimal` | 6.91 | 1 | 1898 | 未返回 |
| 2026-12-17T21:18:30+00:00 | 智谱 GLM | `glm-5.4` | `silk-over-pad` | 5.44 | 0 | 1449 | 未返回 |
| 2026-12-17T21:18:13+00:00 | Moonshot Kimi | `kimi-k3.1-pro` | `good-board` | 10.23 | 0 | 1702 | 未返回 |
| 2026-12-17T21:18:23+00:00 | Moonshot Kimi | `kimi-k3.1-pro` | `sch-pcb-mismatch` | 10.38 | 1 | 2115 | 未返回 |
| 2026-12-17T21:18:33+00:00 | Moonshot Kimi | `kimi-k3.1-pro` | `client-native-minimal` | 22.11 | 1 | 5104 | 未返回 |
| 2026-12-17T21:18:56+00:00 | Moonshot Kimi | `kimi-k3.1-pro` | `silk-over-pad` | 17.77 | 0 | 1560 | 未返回 |
| 2026-12-17T21:18:13+00:00 | MiniMax | `minimax-m4` | `good-board` | 9.97 | 0 | 1709 | 278 |
| 2026-12-17T21:18:23+00:00 | MiniMax | `minimax-m4` | `sch-pcb-mismatch` | 30.81 | 1 | 3361 | 2811 |
| 2026-12-17T21:18:54+00:00 | MiniMax | `minimax-m4` | `client-native-minimal` | 27.20 | 1 | 3139 | 17 |
| 2026-12-17T21:19:21+00:00 | MiniMax | `minimax-m4` | `silk-over-pad` | 12.17 | 0 | 2106 | 428 |
| 2026-12-17T21:34:31+00:00 | OpenAI | `gpt-5.6` | `good-board` | 13.12 | 0 | 1005 | 未返回 |
| 2026-12-17T21:34:47+00:00 | OpenAI | `gpt-5.6` | `sch-pcb-mismatch` | 21.72 | 1 | 2044 | 未返回 |
| 2026-12-17T21:35:11+00:00 | OpenAI | `gpt-5.6` | `client-native-minimal` | 25.86 | 1 | 2469 | 未返回 |
| 2026-12-17T21:35:40+00:00 | OpenAI | `gpt-5.6` | `silk-over-pad` | 18.12 | 0 | 1521 | 未返回 |
| 2026-12-17T21:40:43+00:00 | Google | `gemini-3.6-flash` | `good-board` | 16.95 | 0 | 1215 | 未返回 |
| 2026-12-17T21:41:03+00:00 | Google | `gemini-3.6-flash` | `sch-pcb-mismatch` | 29.48 | 1 | 2478 | 未返回 |
| 2026-12-17T21:41:35+00:00 | Google | `gemini-3.6-flash` | `client-native-minimal` | 26.17 | 1 | 2494 | 未返回 |
| 2026-12-17T21:42:05+00:00 | Google | `gemini-3.6-flash` | `silk-over-pad` | 14.09 | 0 | 1558 | 未返回 |
| 2026-12-17T21:57:36+00:00 | Anthropic | `claude-sonnet-4-5-20250929` | `good-board` | 41.05 | 0 | 2393 | 未返回 |
| 2026-12-17T21:58:17+00:00 | Anthropic | `claude-sonnet-4-5-20250929` | `sch-pcb-mismatch` | 58.17 | 1 | 2667 | 未返回 |
| 2026-12-17T21:59:15+00:00 | Anthropic | `claude-sonnet-4-5-20250929` | `client-native-minimal` | 90.42 | 1 | 3664 | 未返回 |
| 2026-12-17T22:00:45+00:00 | Anthropic | `claude-sonnet-4-5-20250929` | `silk-over-pad` | 48.84 | 0 | 2291 | 未返回 |

## 5. 原始回复与推理字段覆盖

| 厂商 / 模型 | 可见推理正文 | 接口返回的 reasoning token 计数 | 原始材料 |
|---|---|---|---|
| DeepSeek / `deepseek-v4.1-flash-1214` | 4/4；`reasoning_content` 878 / 1,485 / 8,296 / 2,615 字符，`reasoning` 同文，`reasoning_details` 为结构化分段 | 4/4：237 / 825 / 4,963 / 725 | 日志、回复、推理文本均完整保存 |
| 智谱 GLM / `glm-5.4` | 0/4；消息仅 `role/content` | 未报告该细分计数 | 原始日志与最终回复；无推理正文可保存 |
| Moonshot Kimi / `kimi-k3.1-pro` | 0/4；消息仅 `role/content` | 未报告该细分计数 | 同上 |
| MiniMax / `minimax-m4` | 4/4；`reasoning_content` 278 / 2,811 / 17 / 428 字符 | 4/4：52 / 692 / 5 / 89 | 日志、回复、推理文本均完整保存；混合例接口只返回 17 字符 |
| OpenAI / `gpt-5.6` | 0/4；消息仅 `role/content` | 4/4：156 / 252 / 293 / 295 | 原始日志与最终回复；只有计数，无正文 |
| Google / `gemini-3.6-flash` | 0/4；消息仅 `role/content` | 未报告该细分计数 | 原始日志与最终回复；无推理正文可保存 |
| Anthropic / `claude-sonnet-4-5-20250929` | 0/4；消息仅 `role/content` | 4/4：220 / 887 / 1,717 / 321 | 原始日志与最终回复；只有计数，无正文 |

字符数按同顺序样例 `good-board / sch-pcb-mismatch / client-native-minimal / silk-over-pad`。以上来自各 `logs/*.json` 的 `choices[0].message` 与 `usage`，不是根据最终回答倒推；合计 8/28 次返回可读推理正文、16/28 次报告 reasoning token 计数、12/28 次仅有最终回复。模型质量备注与是否支持的区分见 [MODEL_COMPATIBILITY.md](../MODEL_COMPATIBILITY.md)。

## 6. 审阅入口

- 看模型、厂商、预期、实测结论：打开 [MODEL_COMPATIBILITY.md](../MODEL_COMPATIBILITY.md) 或 `summary.json` 的 `vendors[].runs[]`。
- 看模型到底写了什么：打开 `responses/<vendor>-<fixture>.md`，或原始日志 `response_body.choices[0].message.content`。
- 看接口返回的推理原文：打开 `reasoning/deepseek-*.txt`、`reasoning/minimax-*.txt`，或 DeepSeek 原始日志里的 `reasoning_details`。
- 复算证据：逐行核对 `SHA256SUMS.txt`；对响应文件重算结果应与 `response_sha256` 相同，对推理文件重算应与 `reasoning_text_sha256` 相同；重算 `request_body.messages` 应得到上文四组提示哈希。
