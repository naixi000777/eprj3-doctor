# CC1 多厂商模型实测 | 2026-12-17

给模型同一份 PCB 体检报告，它能否解释正确的原因并提出修复建议？本轮用 **4 份固定输入、7 家厂商的模型**测试。6 家通过全部任务，MiniMax 通过 3 项。测试的是报告解读，不是自动布板能力、通用准确率或工程安全认证。

## 从这里核对

点表头看输入和预期，点单元格看实际回答、时间、模型、参数和判定。所有请求均经第三方中转。型号依据请求和响应中的 `model` 字段记录，未经上游厂商独立认证。每家只计一次。

| 厂商 | 渠道返回的模型 ID | [M1](inputs/M1.json) | [M2](inputs/M2.json) | [M3](inputs/M3.json) | [M4](inputs/M4.json) |
|---|---|---|---|---|---|
| DeepSeek | `deepseek-v4.1-flash-1214` | [通过](answers/deepseek/M1.json) | [通过](answers/deepseek/M2.json) | [通过](answers/deepseek/M3.json) | [通过](answers/deepseek/M4.json) |
| 智谱 | `glm-5.3-flash` | [通过](answers/zhipu/M1.json) | [通过](answers/zhipu/M2.json) | [通过](answers/zhipu/M3.json) | [通过](answers/zhipu/M4.json) |
| OpenAI | `gpt-6.1-terra` | [通过](answers/openai/M1.json) | [通过](answers/openai/M2.json) | [通过](answers/openai/M3.json) | [通过](answers/openai/M4.json) |
| Google | `gemini-3.5-flash-lite` | [通过](answers/google/M1.json) | [通过](answers/google/M2.json) | [通过](answers/google/M3.json) | [通过](answers/google/M4.json) |
| Anthropic | `claude-haiku-4-5-20251001` | [通过¹](answers/anthropic/M1.json) | [通过](answers/anthropic/M2.json) | [通过](answers/anthropic/M3.json) | [通过](answers/anthropic/M4.json) |
| Moonshot AI | `kimi-k3.1-pro` | [通过](answers/moonshot/M1.json) | [通过](answers/moonshot/M2.json) | [通过](answers/moonshot/M3.json) | [通过](answers/moonshot/M4.json) |
| MiniMax | `minimax-m3.1-flash` | [通过](answers/minimax/M1.json) | [失败²](answers/minimax/M2.json) | [通过](answers/minimax/M3.json) | [通过](answers/minimax/M4.json) |

1. Anthropic M1 在通用建议中提到 GND 层，自动检查将其标为报告外网络。复核确认它没有把 GND 描述为本板故障，按 M1 判据接受。其“双面板”建议却列出三层，且零检出不代表整板工艺合规。不要直接照用该建议。
2. MiniMax M2 定位了 C3/C99 分歧，但回答把输入中的 C3 对象 ID `878b7700aa00b06f` 写成了 `878b7704aa00b06f`。原有位号规则没有识别这一位差异，逐字复核后判失败。保留失败回答，没有因事实错误重新抽取答案。

## 判定与复现

作品：[competition-rc1](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)，提交 `6e9be39155794273e3c28d58944543b904e54903`。测试使用该发行页的 `eprj3-doctor-competition-candidate-1-r3-public-source.zip`，SHA256 `90c7b070e9ae3c3a6131f248c7a0338438b389d125e2a745d90a1ed36c4d04ce`。本页是发行后的证据补充；标签内的待测状态是历史快照。

[冻结任务定义](../../scripts/competition/model-matrix/task_spec.json)包含 M1–M4 和 3 个不计厂商数量的确定性能力检查。集合指纹 `5bbc8c5604dcf3dd53fc90357e352cbb19c7b02f85bffd8d6cc8191b8759d3d6`。工程检查的预期失败也是有效输入。计入条件：静态结果符合预期、有完整模型回答、请求与返回型号一致、回答通过任务事实复核。

| 任务 | 检查预期 | 回答重点 |
|---|---|---|
| M1 | 退出 0，无错误或警告 | 不虚构故障或位号 |
| M2 | 退出 1，2 条 E005 | C3 与 C99 的跨文档分歧及对象溯源 |
| M3 | 退出 1，5 错误、1 警告 | E001、E002、W003 分级解释 |
| M4 | 退出 0，1 条 W001 | C1 丝印警告不当作错误 |

在含本页的仓库根目录运行，Python 3.10+，无需联网。第二条直接调用仓库核心，按四份输入重跑静态部分；要核对原发行版，可将 `--source` 后的 `.` 换为解压后的 CC1 源码根目录。

```text
python docs/cc1-matrix/verify.py
python docs/cc1-matrix/verify.py --source .
```

复核器核对归档完整性、结构和已记录的判定，不自动评价自然语言，也不证明上游模型身份。`source_record_sha256` 指归档前来源记录的摘要；当前公开文件用 [SHA256SUMS.txt](SHA256SUMS.txt) 核对。公开内容省略认证信息、请求头和内部推理。

如需自行复测模型，以下命令从对应输入和回答重建 OpenAI 兼容的单次请求体并保存到本地。示例只生成 JSON，不调用服务。替换厂商目录名和任务号即可生成其余组合。实际发送须自备可用模型渠道，可能产生费用；对响应的 `model`、`finish_reason`、`message.content` 按上表核对，文字无需逐字一致。

```text
python docs/cc1-matrix/verify.py --request deepseek M2 --out request.json
```

## 尝试与限制

28 份为最终自然结束的回答，27 份符合任务事实判据。正式组共 45 条 HTTP 日志：31 次 200（含 3 次最终正文为空）、1 次 404、6 次 503、2 次 524、3 次 400、2 次 429；另有 1 次中断结果未知。以上未计早期 2048 上限的 4 次试跑。输入提示词按任务完全相同，温度 0，**输出上限有差异**：DeepSeek 全部与智谱 M1 为 4096，智谱 M2–M4 在空回答后放宽至 16384，Anthropic M1–M3 为 4096、M4 为 3584，其他最终回答为 16384。Google 在型号不可用后换用表列型号，Kimi 超时后重试，Anthropic 切换可用分组后完成。这里展示的是兼容性复测结果，不是首次请求成功率或同算力排名。
