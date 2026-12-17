# CC1 加工后的诊断案例归档（不是官方认证/当前版兼容性结论）

> **证据定位（2026-12-17 整改）：** 这是作者通过第三方中转/渠道调用后，**加工、筛选并补充到 CC1 发行之后的诊断回答案例集**。公开的是 4 份输入与 28 份加工后的文本/标签；没有原始 HTTP 请求/响应、完整回执、渠道签名或上游身份核验。型号只是渠道返回记录，作者按名称归入厂商，**不等同官方认证，不证明当前修复版或 `main` 兼容**。当前版本状态见[发布与证据状态](../RELEASE_STATUS.md)。

作者归档记录称：**渠道返回的 7 个模型 ID、28 份最终自然结束回答；27 份符合其事实复核判据，其中 6 个模型 ID 的归档判定为 4/4，MiniMax 的 `minimax-m3.1-flash` 为 3/4（M2 失败）**。这是加工后判定与可核文本的摘要，不是本仓库独立验证「六家厂商全过」或「最新修复版已兼容」。测试只涉及给定报告解读，不是自动布板、通用准确率或工程安全认证，也不称「实际首次调用成功率」。

## 归档记录表（判定由作者记录，非实时/独立复测）

点表头看归档输入和预期，点单元格看加工后文本、记录时间、渠道返回模型名、参数与作者判定。所有请求按作者记录经第三方渠道/中转；型号未经上游独立认证；每家只算一次，输出上限有差异。

| 作者归类 | 渠道返回的模型 ID | [M1](inputs/M1.json) | [M2](inputs/M2.json) | [M3](inputs/M3.json) | [M4](inputs/M4.json) |
|---|---|---|---|---|---|
| DeepSeek | `deepseek-v4.1-flash-1214` | [归档通过¹](answers/deepseek/M1.json) | [归档通过](answers/deepseek/M2.json) | [归档通过](answers/deepseek/M3.json) | [归档通过](answers/deepseek/M4.json) |
| 智谱 | `glm-5.3-flash` | [归档通过](answers/zhipu/M1.json) | [归档通过](answers/zhipu/M2.json) | [归档通过](answers/zhipu/M3.json) | [归档通过](answers/zhipu/M4.json) |
| OpenAI | `gpt-6.1-terra` | [归档通过](answers/openai/M1.json) | [归档通过](answers/openai/M2.json) | [归档通过](answers/openai/M3.json) | [归档通过](answers/openai/M4.json) |
| Google | `gemini-3.5-flash-lite` | [归档通过](answers/google/M1.json) | [归档通过](answers/google/M2.json) | [归档通过](answers/google/M3.json) | [归档通过](answers/google/M4.json) |
| Anthropic | `claude-haiku-4-5-20251001` | [归档通过²](answers/anthropic/M1.json) | [归档通过](answers/anthropic/M2.json) | [归档通过](answers/anthropic/M3.json) | [归档通过](answers/anthropic/M4.json) |
| Moonshot AI | `kimi-k3.1-pro` | [归档通过](answers/moonshot/M1.json) | [归档通过](answers/moonshot/M2.json) | [归档通过](answers/moonshot/M3.json) | [归档通过](answers/moonshot/M4.json) |
| MiniMax | `minimax-m3.1-flash` | [归档通过](answers/minimax/M1.json) | [归档失败³](answers/minimax/M2.json) | [归档通过](answers/minimax/M3.json) | [归档通过](answers/minimax/M4.json) |

1. 表内「归档通过」是整理后的记录标签，不表示本地脚本证明了自然语言全部正确或模型由某上游官方提供。DeepSeek 与表中其他模型均为归档渠道返回名，不据此推断其真实训练/托管来源。
2. 作者记录：Anthropic M1 在通用建议中提及 GND 层，自动检查曾标为报告外网络，复核按 M1 判据接受；但其“双面板”建议列出三层，零检出也不代表整板工艺合规，不要直接照用。该人工接受是作者说明，未随原始自动判定日志公开。
3. 作者记录：MiniMax M2 定位到 C3/C99 分歧，但在文本中把输入报告里 C3 的对象 ID `878b7700aa00b06f` 写成 `878b7704aa00b06f`；逐字复核后保留失败。**此条可由本地机械探针独立复核：回答含 inputs 中不存在的 16 位 hex ID，归档 FAIL 标签与该可观察冲突一致**；它不证明其他回答的一般事实正确或调用身份。

## 本地复核到底能证明什么

证据锚：作者称使用 CC1 发行页 `eprj3-doctor-competition-candidate-1-r3-public-source.zip`（SHA256 `90c7b070e9ae3c3a6131f248c7a0338438b389d125e2a745d90a1ed36c4d04ce`）；归档全部记录 `release_commit=6e9be39155794273e3c28d58944543b904e54903`。本页及回答文件是发行后才公开的证据补充，**不是标签内冻结产物，不改变标签源码或旧 ZIP**。提交 `72eafe0` 才纳入这些加工记录；公开回答的记录时间均晚于旧 Release。

[冻结任务定义（归档引用）](../../scripts/competition/model-matrix/task_spec.json)含 M1–M4 与 3 个不计厂商的确定性能力检查；作者归档其集合指纹 `5bbc8c5604dcf3dd53fc90357e352cbb19c7b02f85bffd8d6cc8191b8759d3d6`。下表是作者记录的静态预期与该输入所嵌报告的事实，输入原始 JSON、期望值及对应核心可另行核对：

| 任务 | 作者记录的静态检查预期 | 回答重点 |
|---|---|---|
| M1 | 退出 0，无错误或警告 | 不虚构故障或位号 |
| M2 | 退出 1，2 条 E005 | C3 与 C99 的跨文档分歧及对象溯源 |
| M3 | 退出 1，5 错误、1 警告 | E001、E002、W003 分级解释 |
| M4 | 退出 0，1 条 W001 | C1 丝印警告不当作错误 |

在含本页的仓库根目录运行，Python 3.10+，无需联网。离线归档审计会校验 SHA256SUMS/内容哈希、prompt 哈希、解析 prompt 中字面 JSON 报告并独立推导计数/规则/位号/退出码再比对 `expected_result`、验证作者布尔与 overall 标签一致，并执行有边界的对象 ID 探针。**它不验证原始 HTTP 回执、时间戳、token、渠道/上游身份或一般自然语言准确性；输出明确标为 SELF-REPORTED。** `--source` 会用指定源码的 Doctor 重新检查静态部分；不补模型请求、不给自然语言事实判定盖章。

```text
python docs/cc1-matrix/verify.py
python docs/cc1-matrix/verify.py --source <解压后的待测源码根目录>
```

- 无 `--source`：仅归档完整性与字面输入/期望/标签一致性，不声称重跑了当前核心或模型。
- 有 `--source`：仅追加确定性 `check` 的实际输出与输入预期/规则的比较；不改变加工回答的证据等级。
- `source_record_sha256` 是作者写入的归档前来源摘要；对应原始 source_record 未公开，**不能重算该值或其签名**。公开文件用 [SHA256SUMS.txt](SHA256SUMS.txt) 核完整性（换行归一后与归档一致）；公开内容省略了认证信息、请求头、原始回执与内部推理。哈希一致只能证明加工后的公开文本未相对清单被替换，不能反证加工前来源。

如需自行向模型复测，以下命令从归档输入和回答重建作者记录的 OpenAI 兼容请求体到本地，示例只生成 JSON，不调用服务；实际发送由使用者选择可信渠道并另存原始回执，不能把归档记录当作已重测。替换厂商目录名和任务号即可。

```text
python docs/cc1-matrix/verify.py --request deepseek M2 --out request.json
```

## 作者归档的限制与失败统计（仅作案例说明）

- 作者加工记录称：28 份为最终自然结束的回答，27 份符合其事实判据。正式组共 45 条 HTTP 日志（31 次 200 含 3 次最终正文为空、1 次 404、6 次 503、2 次 524、3 次 400、2 次 429；另 1 次中断未知，未计早期 2048 上限的 4 次试跑）。**该 45 条日志与对应原始响应未随仓库/旧附件公开，不能由本地脚本核验这些数字或 HTTP 状态。**
- 作者记录输入提示词按任务相同、温度 0，但输出上限不同：DeepSeek 全部与智谱 M1 为 4096，智谱 M2–M4 空回答后放宽至 16384；Anthropic M1–M3 为 4096、M4 为 3584；其他最终回答为 16384。Google 在型号不可用后换用表列型号，Kimi 超时后重试，Anthropic 切换可用分组。最终文本不能视为同预算、首次成功率或同算力排名。
- 样本少、提示单一、后处理与人工判定未盲化、原始渠道不回执；结论仅限这组给定报告诊断案例。若未来需要「当前版兼容性」证据，应针对待发布提交重新调用并保存原始请求/响应、渠道身份与时间、完整模型字段、重试与失败记录及统一的输入哈希；在此之前维持「案例/未重测」口径。
