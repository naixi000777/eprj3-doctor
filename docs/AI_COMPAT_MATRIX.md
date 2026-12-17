# 多厂商兼容实测矩阵（AI 诊断层，RC2 历史版本）

- **历史版本（RC2）｜不作为当前兼容性证据。** 本页的 6 厂商 / 7 模型 / 26 组（24 组共同基准 + 2 组额外模型补充）是 **RC2 机器清单历史锚点**；作者记录 6 家厂商、7 个模型、26 组运行、24 组共同基准、2 组额外模型补充，仅保留追溯，不代表当前 `main` 或独立核验。`docs/ai-runs` 部分文件曾因重跑被原位覆盖，归档能否完整复核按证据对账说明；`docs/compat-manifest.json` 由证据代理归档/重建，不由本页声称现状已验证。
- **CC1 补充案例：** 见 [CC1 加工后诊断案例归档](cc1-matrix/README.md) 与[当前发布状态](RELEASE_STATUS.md)：作者记录渠道返回的 7 个模型 ID、28 份加工后回答，其中 6 个归档判定为 4/4、MiniMax 归档 3/4。**这是作者经第三方渠道调用后整理的诊断案例，不等同官方认证或上游身份核验；当前修复版未重测，不再称「6 家全部兼容/7 家官方实测」。** CC1 的 M1–M4 是给定报告解读，与 RC2 的旧 AI 诊断矩阵不是同一组实验。

以下为 RC2 历史原文：

- **日期**：2026-12-16
- **本轮冻结版本**：**RC2 候选 commit `c287c768936e2ba87a3ec150c8842e5104a4fb48`**（rc2-dev）；全部 26 组归档均在该候选源码版本本轮重跑，满足「同一作品版本 + 同一组测试样例」计数口径。
- **历史区分**：RC1 冻结基线 `rc1=0aef1b5`（曾锚 c17ba74）为历史版本；本表为 **RC2 本轮实测**，不与 RC1 历史归档混同。RC1 历史 prompt SHA（如 sch-pcb-mismatch `cbc8e33302a6`）仅具历史参考意义；RC2 因规则集扩充改变报告内容，sch-pcb-mismatch prompt SHA 更新为 `3e322f0f11c1`。
- **测试样例（同一组 4 个）**：`good-board`（0 问题，验无中生有）、`sch-pcb-mismatch`（2×E005）、`client-native-minimal`（5 error+1 warning）、`silk-over-pad`（W001 warning，验 severity 不混淆）
- **固定参数**：OpenAI 兼容通道 `temperature=0`（`EPRJ3_AI_TEMPERATURE=0`）；同一 system+user prompt 模板（`build_request_body` 确定性构造）
- **RC2 历史结论（作者归档记录，不是当前认证）**：6 家厂商 / 7 个模型 / 26 组运行在 RC2 机器清单中记为通过——计数口径：**24 组共同基准（6 厂商 × 4 fixture）+ 2 组额外模型补充（deepseek-v4-pro-0813）= 26**（DeepSeek、Google、智谱 GLM、Moonshot Kimi、MiniMax、Qwen）。这些是作者通过第三方/本机渠道记录的诊断结果，不等同官方认证或上游身份核验；原始回执未公开，且部分原始归档被重跑覆盖，不能把本表当作完整可复核的当前实测。机器可读清单见 [compat-manifest.json](compat-manifest.json)（历史 freeze_code_commit=c287c768936e2ba87a3ec150c8842e5104a4fb48；证据代理负责归档/重建口径）。
- **结果语义（RC2 整改）**：`run_compat_matrix.py` 分离 `static_check_pass`（静态退出码）与 `ai_call_pass`（AI 真实成功）；AI 失败/降级/空响应/模型不匹配/无本轮有效归档 → FAIL，绝不因静态退出码正确而假 PASS；每轮独立临时目录隔离，失败调用不覆盖正式归档，正式清单仅在本轮有效结果通过下游核验后更新。

## 实测对照表（RC2 本轮，26 组）

| 厂商 | 模型（快照） | 通道 | 样例 | temperature | request_id | tokens | 输出字数 | 状态 | 归档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DeepSeek | deepseek-v4-pro-0813 | OpenAI 兼容（uuapi.io/v1） | client-native-minimal | 0 | 02179742536582039f35c71c8ce3e4a3f933a145650ead9756bb1 | 8235 | 3801 | 成功 | [json](ai-runs/deepseek-v4-pro-0813-client-native-minimal.json) / [md](ai-runs/deepseek-v4-pro-0813-client-native-minimal.md) |
| DeepSeek | deepseek-v4-pro-0813 | OpenAI 兼容（uuapi.io/v1） | sch-pcb-mismatch | 0 | 021797425239383c768a416e836e3325baa1ba4dc7f03ab232365 | 5389 | 2563 | 成功 | [json](ai-runs/deepseek-v4-pro-0813-sch-pcb-mismatch.json) / [md](ai-runs/deepseek-v4-pro-0813-sch-pcb-mismatch.md) |
| DeepSeek | deepseek-v4.1-flash-1214 | OpenAI 兼容（uuapi.io/v1） | client-native-minimal | 0 | e5a3f309-5186-464f-832b-9cac685027c0 | 6847 | 5244 | 成功 | [json](ai-runs/deepseek-v4.1-flash-1214-client-native-minimal.json) / [md](ai-runs/deepseek-v4.1-flash-1214-client-native-minimal.md) |
| DeepSeek | deepseek-v4.1-flash-1214 | OpenAI 兼容（uuapi.io/v1） | good-board | 0 | 48ce0ec9-95fd-44d8-8878-8a87e6c6d611 | 2856 | 2555 | 成功 | [json](ai-runs/deepseek-v4.1-flash-1214-good-board.json) / [md](ai-runs/deepseek-v4.1-flash-1214-good-board.md) |
| DeepSeek | deepseek-v4.1-flash-1214 | OpenAI 兼容（uuapi.io/v1） | sch-pcb-mismatch | 0 | 469e7083-1780-4524-bb15-d07c9ae4b89e | 5505 | 5348 | 成功 | [json](ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.json) / [md](ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.md) |
| DeepSeek | deepseek-v4.1-flash-1214 | OpenAI 兼容（uuapi.io/v1） | silk-over-pad | 0 | 31d39bdd-1ec3-4604-b523-15b53944a00a | 3510 | 1735 | 成功 | [json](ai-runs/deepseek-v4.1-flash-1214-silk-over-pad.json) / [md](ai-runs/deepseek-v4.1-flash-1214-silk-over-pad.md) |
| Google | gemini-4-hydrogen-high | 本机 agy CLI | client-native-minimal | n/a（CLI 无温度参数） | eb0e3441-f4be-410d-a5c1-a8b5fa9ee8f9（conversation_id） | — | 4631 | 成功 | [json](ai-runs/gemini-4-hydrogen-high-client-native-minimal.json) / [md](ai-runs/gemini-4-hydrogen-high-client-native-minimal.md) |
| Google | gemini-4-hydrogen-high | 本机 agy CLI | good-board | n/a（CLI 无温度参数） | 78d75d42-80c4-4ae5-91db-e05706e1094b（conversation_id） | — | 1916 | 成功 | [json](ai-runs/gemini-4-hydrogen-high-good-board.json) / [md](ai-runs/gemini-4-hydrogen-high-good-board.md) |
| Google | gemini-4-hydrogen-high | 本机 agy CLI | sch-pcb-mismatch | n/a（CLI 无温度参数） | 4b5de519-e62c-4bd9-9a4c-368f8dba1357（conversation_id） | — | 3560 | 成功 | [json](ai-runs/gemini-4-hydrogen-high-sch-pcb-mismatch.json) / [md](ai-runs/gemini-4-hydrogen-high-sch-pcb-mismatch.md) |
| Google | gemini-4-hydrogen-high | 本机 agy CLI | silk-over-pad | n/a（CLI 无温度参数） | 4d46a725-37d4-449d-ab79-59c4fddbc101（conversation_id） | — | 1852 | 成功 | [json](ai-runs/gemini-4-hydrogen-high-silk-over-pad.json) / [md](ai-runs/gemini-4-hydrogen-high-silk-over-pad.md) |
| MiniMax | minimax-m4 | OpenAI 兼容（uuapi.io/v1） | client-native-minimal | 0 | b5c580dee4dd45679c3ad721f4b9014e | 5390 | 5488 | 成功 | [json](ai-runs/minimax-m4-client-native-minimal.json) / [md](ai-runs/minimax-m4-client-native-minimal.md) |
| MiniMax | minimax-m4 | OpenAI 兼容（uuapi.io/v1） | good-board | 0 | 7500a4c70d9444dc9ab192cfb32dbd4f | 2339 | 2192 | 成功 | [json](ai-runs/minimax-m4-good-board.json) / [md](ai-runs/minimax-m4-good-board.md) |
| MiniMax | minimax-m4 | OpenAI 兼容（uuapi.io/v1） | sch-pcb-mismatch | 0 | cb9da4d5aaa44247bcf2d2ee0af4f5a6 | 3847 | 2615 | 成功 | [json](ai-runs/minimax-m4-sch-pcb-mismatch.json) / [md](ai-runs/minimax-m4-sch-pcb-mismatch.md) |
| MiniMax | minimax-m4 | OpenAI 兼容（uuapi.io/v1） | silk-over-pad | 0 | 1f7b1f421c8c4f4fa65d987a90c08b90 | 2585 | 2026 | 成功 | [json](ai-runs/minimax-m4-silk-over-pad.json) / [md](ai-runs/minimax-m4-silk-over-pad.md) |
| Moonshot Kimi | kimi-k3.1-pro | OpenAI 兼容（uuapi.io/v1） | client-native-minimal | 0 | chatcmpl-6bcbc9e0523f4bf2ade1aa52 | 3784 | 3009 | 成功 | [json](ai-runs/kimi-k3.1-pro-client-native-minimal.json) / [md](ai-runs/kimi-k3.1-pro-client-native-minimal.md) |
| Moonshot Kimi | kimi-k3.1-pro | OpenAI 兼容（uuapi.io/v1） | good-board | 0 | chatcmpl-0a3de75ce0b741378fb66f86 | 1638 | 1174 | 成功 | [json](ai-runs/kimi-k3.1-pro-good-board.json) / [md](ai-runs/kimi-k3.1-pro-good-board.md) |
| Moonshot Kimi | kimi-k3.1-pro | OpenAI 兼容（uuapi.io/v1） | sch-pcb-mismatch | 0 | chatcmpl-aacfce8a45d141d5b5e04ef2 | 3494 | 3531 | 成功 | [json](ai-runs/kimi-k3.1-pro-sch-pcb-mismatch.json) / [md](ai-runs/kimi-k3.1-pro-sch-pcb-mismatch.md) |
| Moonshot Kimi | kimi-k3.1-pro | OpenAI 兼容（uuapi.io/v1） | silk-over-pad | 0 | chatcmpl-2d31fce87ef248dcb4fd18b4 | 2657 | 2420 | 成功 | [json](ai-runs/kimi-k3.1-pro-silk-over-pad.json) / [md](ai-runs/kimi-k3.1-pro-silk-over-pad.md) |
| Qwen (Alibaba) | qwen4-max | 本地反代 127.0.0.1:8787（免钥） | client-native-minimal | 0 | chatcmpl-1e5ec856-132c-95c4-b1a8-d745429e8bc9 | 7423 | 5312 | 成功 | [json](ai-runs/qwen4-max-client-native-minimal.json) / [md](ai-runs/qwen4-max-client-native-minimal.md) |
| Qwen (Alibaba) | qwen4-max | 本地反代 127.0.0.1:8787（免钥） | good-board | 0 | chatcmpl-2a685c64-08e7-9786-bdac-4672a9b750a2 | 3447 | 3382 | 成功 | [json](ai-runs/qwen4-max-good-board.json) / [md](ai-runs/qwen4-max-good-board.md) |
| Qwen (Alibaba) | qwen4-max | 本地反代 127.0.0.1:8787（免钥） | sch-pcb-mismatch | 0 | chatcmpl-f3168d4d-4910-905d-bddf-8139a7e44e7c | 6494 | 5797 | 成功 | [json](ai-runs/qwen4-max-sch-pcb-mismatch.json) / [md](ai-runs/qwen4-max-sch-pcb-mismatch.md) |
| Qwen (Alibaba) | qwen4-max | 本地反代 127.0.0.1:8787（免钥） | silk-over-pad | 0 | chatcmpl-c021083a-4946-953e-8743-defd9c48374f | 5137 | 4245 | 成功 | [json](ai-runs/qwen4-max-silk-over-pad.json) / [md](ai-runs/qwen4-max-silk-over-pad.md) |
| 智谱 GLM | glm-5.4 | OpenAI 兼容（uuapi.io/v1） | client-native-minimal | 0 | chatcmpl-25fb343a937f49159b97d394 | 3099 | 1782 | 成功 | [json](ai-runs/glm-5.4-client-native-minimal.json) / [md](ai-runs/glm-5.4-client-native-minimal.md) |
| 智谱 GLM | glm-5.4 | OpenAI 兼容（uuapi.io/v1） | good-board | 0 | chatcmpl-2a3607e48a7f471fb3ccf847 | 1523 | 1003 | 成功 | [json](ai-runs/glm-5.4-good-board.json) / [md](ai-runs/glm-5.4-good-board.md) |
| 智谱 GLM | glm-5.4 | OpenAI 兼容（uuapi.io/v1） | sch-pcb-mismatch | 0 | chatcmpl-854c49a2f5594df4b829ae60 | 2436 | 1772 | 成功 | [json](ai-runs/glm-5.4-sch-pcb-mismatch.json) / [md](ai-runs/glm-5.4-sch-pcb-mismatch.md) |
| 智谱 GLM | glm-5.4 | OpenAI 兼容（uuapi.io/v1） | silk-over-pad | 0 | chatcmpl-781f90944c8e4b8b8c584a58 | 1869 | 1131 | 成功 | [json](ai-runs/glm-5.4-silk-over-pad.json) / [md](ai-runs/glm-5.4-silk-over-pad.md) |

> 厂商计数规则：同一家厂商只计一次 → **DeepSeek + Google + 智谱 + Moonshot + MiniMax + Qwen = 6 家**。
> 历史通道披露（按重建后的实际当前字节）：DeepSeek、智谱 GLM、MiniMax 的 14 组仍是 RC2 原件，记录为经 uuapi.io OpenAI 兼容代理；Gemini 4 组与 Kimi 4 组是 `9b35fe5` 以 RC3 同版本重跑后**原位覆盖**的记录，其中 Kimi 通道已为本地反代；Qwen 4 组同为 RC3 重跑本地反代，合计本地反代 8 组。`docs/ai-runs/` 不是纯 RC2 原稿；RC2 旧字节另存 `evidence/archive/rc2-pre-rc3/`，7 个脱敏文件旧件另存 `evidence/archive/pre-publication/`，逐项解释见[证据对账记录](../evidence/RECONCILIATION.md)。归档中的 model/request_id 等仍是作者记录，不是本仓库独立核验的官方身份回执。

## 通道类型披露（如实，计数取自 compat-manifest.json）

| 通道类型 | 厂商 | 端点 / 适配器 | 运行组数 |
| --- | --- | --- | --- |
| 第三方 OpenAI 兼容代理 | DeepSeek、智谱 GLM、MiniMax | uuapi.io/v1（历史 RC2 记录；各厂商独立通道密钥） | 14 |
| 本机 CLI 适配器 | Google | Antigravity CLI（agy，`EPRJ3_AI_PROVIDER=agy`） | 4 |
| 本地反向代理 | Qwen (Alibaba)、Moonshot Kimi（RC3 重跑） | http://127.0.0.1:8787/v1（免钥；模型身份仅按归档返回 model 字段记录） | 8 |
| 官方直连 | —（无） | 厂商官方 API（本矩阵未使用） | 0 |

> **官方直连 = 0**：本历史清单的运行经第三方代理、本机 CLI 适配器或本地反代记录，无官方 API 直连；渠道/上游身份未由本次独立认证。agy 通道无 request_id 的说明为历史记录。旧 RC2 归档混入 RC3 重跑、旧件保全与重建口径只以 [evidence/RECONCILIATION.md](../evidence/RECONCILIATION.md) 与 `evidence/reconciliation.json` 为准；当前加工案例定位见 [CC1 诊断案例归档](cc1-matrix/README.md)。

## Prompt 漂移校验（同模板跨厂商字节一致，RC2 本轮）

对每组归档的 `request_body.messages` 做 SHA-256（ensure_ascii=False + sort_keys），**RC2 候选 commit c287c768936e2ba87a3ec150c8842e5104a4fb48 本轮实测**：

| 样例 | prompt SHA-256 前 12 位 | 覆盖运行（跨厂商一致） |
| --- | --- | --- |
| good-board | `9fd7ba74902e` | 6 厂商全一致 |
| sch-pcb-mismatch | `3e322f0f11c1` | 6 厂商 7 模型全一致 |
| client-native-minimal | `4bc64f7d8a6b` | 6 厂商 7 模型全一致 |
| silk-over-pad | `bec1fa4d61f3` | 6 厂商全一致 |

即「同一作品版本 + 同一组测试样例 + 同一 prompt」成立。**RC1 历史 SHA（sch-pcb-mismatch `cbc8e33302a6` 等）与本轮 RC2 区分**：RC2 规则集扩充使 sch-pcb-mismatch 报告内容变化，prompt SHA 相应更新；其余 3 样例 SHA 与 RC1 一致。

## 归档字段约定（统一）

`provider`（openai-compatible / agy-cli）、`model`（快照 ID）、`api_base`、`requested_at`（ISO8601 UTC）、`request_body`（完整 messages/temperature）、`response_body`（OpenAI 通道为完整响应含 id/usage；agy 通道为 returncode+raw）、`error`（仅失败时）、`project_name`、`summary`（静态体检汇总，复现锚点）。**密钥绝不入档**（已用全文扫描断言）。

## 复现命令

```powershell
# 统一 runner（RC2 语义：static/ai 分离，独立临时目录，失败不覆盖正式归档）
python scripts/run_compat_matrix.py --vendors deepseek,google,zhipu,moonshot,minimax,qwen --freeze c287c768936e2ba87a3ec150c8842e5104a4fb48

# 单组手动（OpenAI 兼容通道，换 base/model/key）
$env:EPRJ3_AI_API_KEY = "<密钥，仅环境变量>"
$env:EPRJ3_AI_TEMPERATURE = "0"
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project --ai-report `
  --ai-model deepseek-v4.1-flash-1214 --ai-api-base https://uuapi.io/v1 `
  --ai-log docs/ai-runs/deepseek-v4.1-flash-1214-sch-pcb-mismatch.json --format markdown

# Google（本机 agy CLI，无需密钥）
$env:EPRJ3_AI_PROVIDER = "agy"
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project --ai-report --ai-model gemini-4-hydrogen-high --ai-timeout 240
```

零密钥本地回归（CI 同款，无外网）：`python -m unittest tests.test_ai_report tests.test_ai_providers tests.test_compat_runner -v`

## 降级与失败语义

- 产品 CLI：配置缺失（key/model）→ 退出码 2；调用失败（HTTP/网络/超时/CLI 缺失）→ stderr 警告 + `ai_analysis.error`，**静态结论与退出码不变**（设计保留）。
- 矩阵 runner（RC2）：独立判定 `ai_call_pass`，AI 失败/降级/空响应 → 兼容性 **FAIL**（不因静态退出码正确而假 PASS）；失败调用保留临时目录，不覆盖正式归档；本轮全部有效通过下游核验后才更新 manifest/checksums。
- 本轮 26 组均 AI 成功 + 事实校验 OK；首次密钥映射错误致 18 组 model_not_found 已如实记录并纠正重跑，DeepSeek-v4-pro/Qwen client-native 各重试 1 次成功（≤2 授权内）。
- runner 结果语义由 `tests/test_compat_runner.py`（18 项本地 mock：正常/认证失败/模型不存在/超时/降级/空响应/模型不匹配/agy 成败/旧日志隔离/假 PASS 回归）覆盖。

### 事实校验与模型身份

- `scripts/validate_ai_runs.py`：对全部归档输出做位号/网络越界检查；26 组本轮全过。
- agy 适配器 `--output-format json`：归档 conversation_id/status/usage/duration；CLI 返回不含模型 id，身份链 = requested `--model` + 本机 `agy models` 清单 + conversation_id + CLI 路径，见 [ai-runs/google-adapter-identity.txt](ai-runs/google-adapter-identity.txt)（模型身份限制已披露）。
