# 厂商覆盖表（正式实测前准备记录与 CC1 正式结果）

> 计分规则：同一作品版本 + 同一组样例，实际兼容并验证通过的不同厂商越多加分越多；**同一家厂商只计一次**。历史结果**不得计入最终版本**。最终目标 **≥6 家厂商**。

> **历史范围说明：** 下方“最终版本准备清单”保留正式实测前的框架状态（当时为 `NOT_RUN_FINAL_VERSION`、已验证厂商数 0），只用于审计准备过程，**不是 CC1 最终结果**。

## CC1 正式实测结果（当前口径）
| 厂商 | 渠道返回模型 ID | 结果 | 计入完整通过 |
|---|---|---|---:|
| DeepSeek | deepseek-v4.1-flash-1214 | 4/4 | 是 |
| 智谱 GLM | glm-5.3-flash | 4/4 | 是 |
| OpenAI | gpt-6.1-terra | 4/4 | 是 |
| Google | gemini-3.5-flash-lite | 4/4 | 是 |
| Anthropic | claude-haiku-4-5-20251001 | 4/4 | 是 |
| Moonshot AI | kimi-k3.1-pro | 4/4 | 是 |
| MiniMax | minimax-m3.1-flash | 3/4；M2 事实失败 | 否 |

**CC1 正式结果：7 家参测、6 家四任务完整通过、1 家部分通过。** 所有请求均经第三方中转，型号依据请求/响应中的 `model` 字段记录，未经上游厂商独立认证；输出上限因模型而异。正式输入、28 份回答、MiniMax M2 对象 ID 错误反例与离线复核脚本见 [CC1 多模型实测](../../cc1-matrix/README.md)。

## 历史基线（仅参考，不计入最终）
| 版本 | 冻结 commit | 厂商 | 模型 | 组数 | 计入最终 |
|---|---|---|---|---|---|
| RC2 | c287c768936e2ba87a3ec150c8842e5104a4fb48 | 6 | 7 | 26 | **否** |
| RC3 | 027030790f47238a6ea4ee0c93398bfb267fe8b6 | 3 | 3 | 12 | **否** |

RC2 6 家：DeepSeek、Google、智谱 GLM、Moonshot Kimi、MiniMax、Qwen。RC3 真实重跑 3 家：Qwen / Google Gemini / Moonshot Kimi（免钥反代 + 订阅 CLI）；DeepSeek/GLM/MiniMax 因 uuapi 密钥缺失未重跑。

## 正式实测前的内部准备清单（历史快照）
| 厂商（canonical） | 模型快照 | 渠道类型 | 密钥环境变量 | RC2 历史 | RC3 历史 | 最终状态 | 最终计入 |
|---|---|---|---|---|---|---|---|
| DeepSeek | deepseek-v4.1-flash-1214 / deepseek-v4-pro-0813 | 第三方 OpenAI 兼容代理(uuapi) | EPRJ3_KEY_DEEPSEEK | 6 组 | 0（密钥缺失） | **NOT_RUN** | 否 |
| Google | gemini-4-hydrogen-high | 本机 CLI 适配器(agy) | 无需密钥 | 4 组 | 4 组 | **NOT_RUN** | 否 |
| 智谱 GLM | glm-5.4 | 第三方 OpenAI 兼容代理(uuapi) | EPRJ3_KEY_ZHIPU | 4 组 | 0（密钥缺失） | **NOT_RUN** | 否 |
| Moonshot Kimi | kimi-k3.1-pro | 代理/本地反代 | EPRJ3_KEY_MOONSHOT | 4 组 | 4 组 | **NOT_RUN** | 否 |
| MiniMax | minimax-m4 | 第三方 OpenAI 兼容代理(uuapi) | EPRJ3_KEY_MINIMAX | 4 组 | 0（密钥缺失） | **NOT_RUN** | 否 |
| Qwen (Alibaba) | qwen4-max | 官方兼容/本地反代 | EPRJ3_KEY_QWEN | 4 组 | 4 组 | **NOT_RUN** | 否 |

**当时内部准备状态的最终已验证厂商数为 0**；这不是 CC1 交付结果。CC1 正式实测随后由独立公开矩阵完成，结果为 7 家参测、6 家完整通过，见本页顶部。

## 待确认扩展厂商（不虚构，等用户明确可用渠道）
| 厂商 | 候选模型前缀 | 预留密钥环境变量 | 状态 |
|---|---|---|---|
| OpenAI | gpt | EPRJ3_KEY_OPENAI | **待用户确认可用渠道/模型快照/预算** |
| Anthropic | claude | EPRJ3_KEY_ANTHROPIC | **待用户确认（OpenAI 兼容代理或官方）** |
| 百度文心 | ernie | EPRJ3_KEY_BAIDU | **待用户确认** |
| 字节豆包 | doubao | EPRJ3_KEY_DOUBAO | **待用户确认** |

> 扩展厂商在用户明确可用渠道前**一律不调度、不计入、不虚构**。渠道类型（官方直连/代理/本地反代）须如实披露；当前历史官方直连=0。

## 渠道类型披露口径
third_party_openai_compatible_proxy（uuapi）/ local_cli_adapter（agy）/ local_reverse_proxy（127.0.0.1 免钥）/ official_direct（厂商官方 API）。最终运行须按实际渠道如实记录，模型身份以 response model 字段 + 通道模型清单为证据链。
